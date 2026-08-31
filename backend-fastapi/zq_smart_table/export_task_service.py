"""
异步导出任务服务
支持将多维表数据导出为 Excel + 附件分包 ZIP 的异步任务。
"""
import io
import os
import tempfile
import zipfile
import logging
from datetime import datetime, timedelta, timezone
from typing import Optional, List, Dict, Any, Tuple

from sqlalchemy import select, or_, and_
from sqlalchemy.ext.asyncio import AsyncSession

from app.base_service import BaseService
from app.base_model import generate_nanoid
from zq_smart_table.model import SmartExportTask, SmartRecord, SmartField
from zq_smart_table.schema import (
    ExportTaskResponse, ExportTaskFileItem,
)
from zq_smart_table.service import (
    SmartFieldService, SmartRecordService, SmartExportService,
    SmartViewService, SmartLinkService,
)

logger = logging.getLogger(__name__)

# 每个 ZIP 分片的最大字节数（200MB）
PER_ZIP_MAX_BYTES = 200 * 1024 * 1024
# 单次导出总大小上限（5GB）
TOTAL_MAX_BYTES = 5 * 1024 * 1024 * 1024
# 下载链接有效期（小时）
EXPIRE_HOURS = 24


class SmartExportTaskService(BaseService[SmartExportTask, None, None]):
    model = SmartExportTask
    RESOURCE_TYPE = "smart_export_task"

    @classmethod
    async def create_task(
        cls, db: AsyncSession, table_id: str, creator_id: str,
    ) -> SmartExportTask:
        """创建导出任务"""
        task = SmartExportTask(
            id=generate_nanoid(),
            table_id=table_id,
            creator_id=creator_id,
            status="pending",
            progress=0,
            total_size=0,
            file_list=[],
            expired_at=datetime.now(timezone.utc) + timedelta(hours=EXPIRE_HOURS),
        )
        db.add(task)
        await db.commit()
        return task

    @classmethod
    async def get_task(
        cls, db: AsyncSession, task_id: str,
    ) -> Optional[SmartExportTask]:
        result = await db.execute(
            select(SmartExportTask).where(
                SmartExportTask.id == task_id,
                SmartExportTask.is_deleted == False,  # noqa: E712
            )
        )
        return result.scalar_one_or_none()

    @classmethod
    async def run_export(
        cls, db: AsyncSession, task: SmartExportTask,
        session_factory=None, include_attachments: bool = True,
    ) -> None:
        """
        执行导出任务（在后台调用）。
        session_factory: 用于在独立事务中更新进度的回调。
                      若为 None，则使用同一个 db 会话。
        """
        from zq_smart_table.service import SmartRecordService
        from core.file_manager.storage_backends import get_storage_backend

        try:
            # 标记 running
            task.status = "running"
            await db.flush()

            table_id = task.table_id
            fields = await SmartFieldService.get_by_table(db, table_id)
            if not fields:
                raise ValueError("表没有字段")

            # 查询所有记录（不含逻辑删除）
            records, _, _ = await SmartRecordService.get_by_table_cursor_filtered(
                db, table_id, limit=50000, skip_count=True,
            )

            # 解析 link/lookup/rollup 值
            await SmartLinkService.resolve_link_values(db, fields, records)
            await SmartLinkService.resolve_lookup_values(db, fields, records)
            await SmartLinkService.resolve_rollup_values(db, fields, records)

            # 构建附件解析映射
            resolvers = await SmartExportService._build_type_resolvers(
                db, fields, records
            )
            attach_map = resolvers.get("attach_map", {})

            # 收集所有附件信息
            storage = get_storage_backend()
            file_entries: List[dict] = []
            for r in records:
                vals = r.values or {}
                for f in fields:
                    if f.type not in ("attachment", "image"):
                        continue
                    cell_val = vals.get(f.id)
                    if isinstance(cell_val, list):
                        for item in cell_val:
                            fid = item.get("id") if isinstance(item, dict) else str(item)
                            fid = str(fid) if fid else ""
                            info = attach_map.get(fid, {})
                            if info.get("storage_path"):
                                file_entries.append({
                                    "file_id": fid,
                                    "field_name": f.name,
                                    "record_id": r.id,
                                    "storage_path": info["storage_path"],
                                    "name": info.get("name", fid),
                                })
                    elif cell_val:
                        fid = str(cell_val)
                        info = attach_map.get(fid, {})
                        if info.get("storage_path"):
                            file_entries.append({
                                "file_id": fid,
                                "field_name": f.name,
                                "record_id": r.id,
                                "storage_path": info["storage_path"],
                                "name": info.get("name", fid),
                            })

            total_attach_size = 0
            for fe in file_entries:
                try:
                    total_attach_size += storage.get_size(fe["storage_path"])
                except (OSError, NotImplementedError):
                    pass

            # 验证总大小
            if total_attach_size > TOTAL_MAX_BYTES:
                raise ValueError(
                    f"附件总大小 {total_attach_size / 1024 / 1024:.1f}MB "
                    f"超过上限 {TOTAL_MAX_BYTES / 1024 / 1024:.0f}MB"
                )

            task.total_size = total_attach_size
            task.progress = 5
            await db.flush()

            # 生成 Excel（内存）
            xlsx_bytes = await SmartExportService.export_xlsx(
                db, table_id, fields, records,
            )
            task.progress = 20
            await db.flush()

            # ---- 分包打包 ZIP ----
            zip_dir = tempfile.mkdtemp(prefix="smart_export_")
            try:
                file_list_result: List[dict] = []
                xlsx_name = "数据导出.xlsx"

                if not file_entries or not include_attachments:
                    # 无附件或不包含附件，直接保存单个 xlsx 文件
                    xlsx_path = os.path.join(zip_dir, xlsx_name)
                    with open(xlsx_path, "wb") as f:
                        f.write(xlsx_bytes)
                    file_list_result.append({
                        "name": xlsx_name,
                        "size": len(xlsx_bytes),
                        "download_url": xlsx_path,
                    })
                else:
                    # 有附件 → 按 200MB 切分包
                    current_zip_path: Optional[str] = None
                    current_zip: Optional[zipfile.ZipFile] = None
                    current_size = 0
                    zip_index = 0

                    for fe in file_entries:
                        file_stream = storage.get_file_stream(fe["storage_path"])
                        if file_stream is None:
                            continue
                        file_data = file_stream.read()
                        file_stream.close()

                        file_size = len(file_data)
                        if file_size == 0:
                            continue

                        # 带 record_id 防重名
                        arcname = f"attachments/{fe['field_name']}/{fe['record_id']}_{fe['name']}"

                        # 检查是否需新建分片
                        if current_zip is None or (current_size + file_size > PER_ZIP_MAX_BYTES):
                            if current_zip is not None:
                                current_zip.close()
                            # 新建分片（先用占位名，最后统一重命名）
                            zip_index += 1
                            current_zip_path = os.path.join(
                                zip_dir, f"__part_{zip_index}.zip"
                            )
                            current_zip = zipfile.ZipFile(
                                current_zip_path, "w", zipfile.ZIP_DEFLATED
                            )
                            current_size = 0

                        current_zip.writestr(arcname, file_data)
                        current_size += file_size

                    # 关闭最后一个分片
                    if current_zip is not None:
                        current_zip.close()

                    # 把 xlsx 放入第一个 ZIP
                    xlsx_added_to_zip = False
                    if zip_index > 0:
                        # 将 xlsx 加入第一个 ZIP 分片
                        first_zip_path = os.path.join(zip_dir, "__part_1.zip")
                        if os.path.exists(first_zip_path):
                            temp_xlsx_path = os.path.join(zip_dir, xlsx_name)
                            with open(temp_xlsx_path, "wb") as f:
                                f.write(xlsx_bytes)
                            _add_file_to_zip(first_zip_path, temp_xlsx_path, xlsx_name)
                            os.remove(temp_xlsx_path)
                            xlsx_added_to_zip = True

                    # 构建 file_list，重命名分片
                    total = zip_index
                    for i in range(1, zip_index + 1):
                        part_path = os.path.join(zip_dir, f"__part_{i}.zip")
                        if not os.path.exists(part_path):
                            continue
                        part_name = f"附件_{i}of{total}.zip" if total > 1 else "附件.zip"
                        final_path = os.path.join(zip_dir, part_name)
                        os.rename(part_path, final_path)
                        file_list_result.append({
                            "name": part_name,
                            "size": os.path.getsize(final_path),
                            "download_url": final_path,
                        })

                    # 如果 xlsx 没放进 ZIP（只有一个分片时可能），单独保存
                    if not xlsx_added_to_zip:
                        xlsx_path = os.path.join(zip_dir, xlsx_name)
                        with open(xlsx_path, "wb") as f:
                            f.write(xlsx_bytes)
                        # 如果只有一个分片，xlsx 排在前面
                        if file_list_result:
                            file_list_result.insert(0, {
                                "name": xlsx_name,
                                "size": len(xlsx_bytes),
                                "download_url": xlsx_path,
                            })
                        else:
                            file_list_result.append({
                                "name": xlsx_name,
                                "size": len(xlsx_bytes),
                                "download_url": xlsx_path,
                            })

                # 更新 file_list
                task.file_list = file_list_result
                task.status = "done"
                task.progress = 100
                await db.flush()

            except Exception as zip_err:
                # 清理临时目录
                import shutil
                shutil.rmtree(zip_dir, ignore_errors=True)
                raise zip_err

        except Exception as e:
            logger.exception("[SmartExportTask] 导出失败")
            task.status = "fail"
            task.error = str(e)[:1000]
            await db.flush()


def _add_file_to_zip(zip_path: str, file_path: str, arcname: str):
    """向已有 ZIP 追加文件（重建）"""
    import tempfile as _tf
    tmp = _tf.NamedTemporaryFile(delete=False, suffix=".zip")
    tmp_name = tmp.name
    tmp.close()

    with zipfile.ZipFile(zip_path, "r") as zin:
        with zipfile.ZipFile(tmp_name, "w", zipfile.ZIP_DEFLATED) as zout:
            for item in zin.infolist():
                zout.writestr(item, zin.read(item.filename))
            zout.write(file_path, arcname)

    os.replace(tmp_name, zip_path)
