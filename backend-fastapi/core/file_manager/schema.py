#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
文件管理Schema
"""
from datetime import datetime
from typing import Optional, List, Any

from pydantic import BaseModel, ConfigDict, Field, field_validator

from app.base_schema import CSTDatetime


# ==================== 文件管理 Schema ====================

class FileManagerBase(BaseModel):
    """文件管理基础Schema"""
    name: str = Field(..., description="文件/文件夹名称")
    type: str = Field(default='file', description="类型: file/folder")
    parent_id: Optional[str] = Field(None, description="父文件夹ID")
    is_public: bool = Field(default=False, description="是否公开")


class FileManagerCreate(FileManagerBase):
    """创建文件记录Schema（内部使用）"""
    path: str = Field(default='', description="文件路径")
    size: int = Field(default=0, description="文件大小")
    file_ext: Optional[str] = Field(None, description="文件扩展名")
    mime_type: Optional[str] = Field(None, description="MIME类型")
    storage_type: str = Field(default='local', description="存储类型")
    storage_path: str = Field(default='', description="存储路径")
    url: Optional[str] = Field(None, description="访问URL")
    md5: Optional[str] = Field(None, description="文件MD5")


class FileManagerUpdate(BaseModel):
    """更新文件记录Schema"""
    name: Optional[str] = None
    is_public: Optional[bool] = None


class FileManagerResponse(BaseModel):
    """文件管理响应Schema"""
    id: str
    name: str
    type: str = Field(alias="file_type")
    parent_id: Optional[str] = None
    parent_name: Optional[str] = None
    path: str
    size: int = Field(alias="file_size")
    file_ext: Optional[str] = None
    mime_type: Optional[str] = None
    storage_type: str
    storage_path: str
    url: Optional[str] = None
    thumbnail_url: Optional[str] = None
    md5: Optional[str] = None
    is_public: bool
    download_count: int
    is_system: bool = False
    source: Optional[str] = None
    sys_creator_id: Optional[str] = None
    sys_modifier_id: Optional[str] = None
    creator_name: Optional[str] = None
    modifier_name: Optional[str] = None
    has_children: bool = False
    my_permission: Optional[str] = Field(
        None, alias="myPermission", description="当前用户有效权限: view/edit/manage/owner"
    )
    updated_time: Optional[str] = None
    deleted_at: Optional[CSTDatetime] = None
    original_parent_id: Optional[str] = None
    sys_create_datetime: Optional[CSTDatetime] = None
    sys_update_datetime: Optional[CSTDatetime] = None

    model_config = ConfigDict(from_attributes=True, populate_by_name=True)


class FileManagerSimpleResponse(BaseModel):
    """文件管理简单响应Schema"""
    id: str
    name: str
    type: str
    size: int
    parent_id: Optional[str] = None
    sys_create_datetime: Optional[CSTDatetime] = None
    mime_type: Optional[str] = None
    md5: Optional[str] = None
    file_ext: Optional[str] = None

    model_config = ConfigDict(from_attributes=True)


# ==================== 文件夹操作 Schema ====================

class CreateFolderIn(BaseModel):
    """创建文件夹输入Schema"""
    name: str = Field(..., description="文件夹名称")
    parent_id: Optional[str] = Field(None, alias="parentId", description="父文件夹ID")
    exist_ok: bool = Field(
        False,
        alias="existOk",
        description="同名文件夹已存在时是否直接返回已有项（用于保留目录结构的文件夹上传）",
    )

    model_config = ConfigDict(populate_by_name=True)


class MoveItemsIn(BaseModel):
    """移动文件/文件夹输入Schema"""
    ids: List[str] = Field(..., description="要移动的文件/文件夹ID列表")
    target_folder_id: Optional[str] = Field(None, alias="targetFolderId", description="目标文件夹ID")

    model_config = ConfigDict(populate_by_name=True)


class RenameItemIn(BaseModel):
    """重命名输入Schema"""
    name: str = Field(..., description="新名称")


class BatchDeleteIn(BaseModel):
    """批量删除输入Schema"""
    ids: List[str] = Field(..., description="要删除的文件/文件夹ID列表")
    hard: bool = Field(default=False, description="是否物理删除，默认软删除")


class TrashActionIn(BaseModel):
    """回收站批量操作输入Schema"""
    ids: List[str] = Field(..., description="文件/文件夹ID列表")


# ==================== 存储配置 Schema ====================

class FileStorageConfigResponse(BaseModel):
    """文件存储配置响应Schema"""
    storage_type: str = Field(default='local', alias="storageType", description="存储类型")
    local_base_path: Optional[str] = Field(None, alias="localBasePath", description="本地存储路径")
    oss_endpoint: Optional[str] = Field(None, alias="ossEndpoint", description="OSS端点")
    oss_access_key_id: Optional[str] = Field(None, alias="ossAccessKeyId", description="OSS访问密钥ID")
    oss_bucket_name: Optional[str] = Field(None, alias="ossBucketName", description="OSS存储桶名称")
    minio_endpoint: Optional[str] = Field(None, alias="minioEndpoint", description="Minio端点")
    minio_bucket_name: Optional[str] = Field(None, alias="minioBucketName", description="Minio存储桶名称")
    azure_account_name: Optional[str] = Field(None, alias="azureAccountName", description="Azure存储账户名称")
    azure_container_name: Optional[str] = Field(None, alias="azureContainerName", description="Azure容器名称")

    model_config = ConfigDict(populate_by_name=True)


class FileStorageConfigUpdate(BaseModel):
    """更新存储配置Schema"""
    storage_type: str = Field(default='local', alias="storageType", description="存储类型")
    local_base_path: Optional[str] = Field(None, alias="localBasePath")
    oss_endpoint: Optional[str] = Field(None, alias="ossEndpoint")
    oss_access_key_id: Optional[str] = Field(None, alias="ossAccessKeyId")
    oss_access_key_secret: Optional[str] = Field(None, alias="ossAccessKeySecret")
    oss_bucket_name: Optional[str] = Field(None, alias="ossBucketName")
    minio_endpoint: Optional[str] = Field(None, alias="minioEndpoint")
    minio_access_key: Optional[str] = Field(None, alias="minioAccessKey")
    minio_secret_key: Optional[str] = Field(None, alias="minioSecretKey")
    minio_bucket_name: Optional[str] = Field(None, alias="minioBucketName")
    azure_account_name: Optional[str] = Field(None, alias="azureAccountName")
    azure_account_key: Optional[str] = Field(None, alias="azureAccountKey")
    azure_container_name: Optional[str] = Field(None, alias="azureContainerName")

    model_config = ConfigDict(populate_by_name=True)


# ==================== 分块上传 Schema ====================

class InitChunkUploadIn(BaseModel):
    """初始化分块上传输入Schema"""
    filename: str = Field(..., description="文件名")
    total_size: int = Field(..., alias="totalSize", description="文件总大小（字节）")
    chunk_size: int = Field(default=5 * 1024 * 1024, alias="chunkSize", description="分块大小（字节），默认5MB")
    parent_id: Optional[str] = Field(None, alias="parentId", description="父文件夹ID")
    is_public: bool = Field(default=False, alias="isPublic", description="是否公开")
    file_hash: Optional[str] = Field(None, alias="fileHash", description="文件MD5哈希，用于秒传")
    replace_file_id: Optional[str] = Field(
        None, alias="replaceFileId", description="覆盖上传目标文件ID"
    )
    name_conflict_policy: Optional[str] = Field(
        None,
        alias="nameConflictPolicy",
        description="同名策略: rename/replace/reject",
    )

    model_config = ConfigDict(populate_by_name=True)


class CheckFileNameOut(BaseModel):
    """文件名冲突预检"""
    conflict: bool = Field(..., description="是否冲突")
    existing_file_id: Optional[str] = Field(None, alias="existingFileId")
    existing_name: Optional[str] = Field(None, alias="existingName")

    model_config = ConfigDict(populate_by_name=True, ser_json_by_alias=True)


class InitChunkUploadOut(BaseModel):
    """初始化分块上传输出Schema"""
    upload_id: str = Field(..., alias="uploadId", description="上传ID")
    chunk_size: int = Field(..., alias="chunkSize", description="分块大小")
    total_chunks: int = Field(..., alias="totalChunks", description="总分块数")
    uploaded_chunks: List[int] = Field(default=[], alias="uploadedChunks", description="已上传的分块索引列表")
    file_exists: bool = Field(default=False, alias="fileExists", description="文件是否已存在（秒传）")
    file_id: Optional[str] = Field(None, alias="fileId", description="如果文件已存在，返回文件ID")

    model_config = ConfigDict(populate_by_name=True, ser_json_by_alias=True)


class UploadChunkOut(BaseModel):
    """上传分块输出Schema"""
    chunk_index: int = Field(..., alias="chunkIndex", description="分块索引")
    uploaded: bool = Field(..., description="是否上传成功")

    model_config = ConfigDict(populate_by_name=True)


class MergeChunksIn(BaseModel):
    """合并分块输入Schema"""
    upload_id: str = Field(..., alias="uploadId", description="上传ID")

    model_config = ConfigDict(populate_by_name=True)


class ChunkUploadStatusOut(BaseModel):
    """分块上传状态输出Schema"""
    upload_id: str = Field(..., alias="uploadId", description="上传ID")
    filename: str = Field(..., description="文件名")
    total_size: int = Field(..., alias="totalSize", description="文件总大小")
    total_chunks: int = Field(..., alias="totalChunks", description="总分块数")
    uploaded_chunks: List[int] = Field(..., alias="uploadedChunks", description="已上传的分块索引")
    completed: bool = Field(..., description="是否完成上传")

    model_config = ConfigDict(populate_by_name=True)


# ==================== 文件URL Schema ====================

class FileUrlResponse(BaseModel):
    """文件URL响应Schema"""
    url: str = Field(..., description="文件访问URL")


class BatchFileUrlsResponse(BaseModel):
    """批量文件URL响应Schema"""
    urls: dict = Field(..., description="文件ID到URL的映射")


# ==================== 临时访问令牌 Schema ====================

class CreateAccessTokenIn(BaseModel):
    """创建临时访问令牌输入Schema"""
    file_id: str = Field(..., alias="fileId", description="文件ID")
    expires_in: int = Field(default=3600, alias="expiresIn", description="过期时间（秒），默认1小时")

    model_config = ConfigDict(populate_by_name=True)


class AccessTokenResponse(BaseModel):
    """临时访问令牌响应Schema"""
    token: str = Field(..., description="临时访问令牌")
    expires_at: CSTDatetime = Field(..., alias="expiresAt", description="过期时间")
    file_id: str = Field(..., alias="fileId", description="文件ID")

    model_config = ConfigDict(populate_by_name=True)


class AccessTokenUrlResponse(BaseModel):
    """带令牌的文件URL响应Schema"""
    url: str = Field(..., description="带临时令牌的文件访问URL")
    token: str = Field(..., description="临时访问令牌")
    expires_at: CSTDatetime = Field(..., alias="expiresAt", description="过期时间")

    model_config = ConfigDict(populate_by_name=True)


# ==================== OnlyOffice Schema ====================

class OnlyOfficeStatusResponse(BaseModel):
    """OnlyOffice 状态"""
    enabled: bool
    ds_public_url: str = Field(..., alias="dsPublicUrl")

    model_config = ConfigDict(populate_by_name=True)


class OnlyOfficeConfigResponse(BaseModel):
    """OnlyOffice 编辑器配置"""
    config: dict
    mode: str
    ds_public_url: str = Field(..., alias="dsPublicUrl")
    document_type: Optional[str] = Field(None, alias="documentType")
    can_edit: bool = Field(..., alias="canEdit")
    can_manage_collaborators: bool = Field(..., alias="canManageCollaborators")

    model_config = ConfigDict(populate_by_name=True)


class FileCollaboratorCreate(BaseModel):
    """添加协作者（用户或部门）"""
    subject_type: str = Field(default='user', alias="subjectType", description="user/dept")
    subject_id: Optional[str] = Field(None, alias="subjectId", description="主体ID")
    # 兼容旧字段：仅 user 时可用 userId
    user_id: Optional[str] = Field(None, alias="userId")
    permission: str = Field(default='edit', description="view/edit/manage")

    model_config = ConfigDict(populate_by_name=True)

    @field_validator('subject_type')
    @classmethod
    def validate_subject_type(cls, value: str) -> str:
        if value not in ('user', 'dept'):
            raise ValueError('subject_type must be user or dept')
        return value

    @field_validator('permission')
    @classmethod
    def validate_permission(cls, value: str) -> str:
        if value not in ('view', 'edit', 'manage'):
            raise ValueError('permission must be view, edit or manage')
        return value

    def resolved_subject(self) -> tuple[str, str]:
        if self.subject_type == 'dept':
            if not self.subject_id:
                raise ValueError('subject_id is required for dept')
            return self.subject_type, self.subject_id
        sid = self.subject_id or self.user_id
        if not sid:
            raise ValueError('subject_id is required')
        return 'user', sid


class FileCollaboratorUpdate(BaseModel):
    """更新协作者权限"""
    permission: str = Field(..., description="view/edit/manage")

    @field_validator('permission')
    @classmethod
    def validate_permission(cls, value: str) -> str:
        if value not in ('view', 'edit', 'manage'):
            raise ValueError('permission must be view, edit or manage')
        return value


class FileCollaboratorResponse(BaseModel):
    """协作者响应"""
    id: str
    file_id: str = Field(..., alias="fileId")
    subject_type: str = Field(..., alias="subjectType")
    subject_id: str = Field(..., alias="subjectId")
    user_id: Optional[str] = Field(None, alias="userId", description="兼容：subjectType=user 时等于 subjectId")
    permission: str
    username: Optional[str] = None
    name: Optional[str] = None

    model_config = ConfigDict(populate_by_name=True)


class MyOfficePermissionResponse(BaseModel):
    """当前用户对文件的 Office 权限"""
    can_view: bool = Field(..., alias="canView")
    can_edit: bool = Field(..., alias="canEdit")
    can_manage_collaborators: bool = Field(..., alias="canManageCollaborators")
    permission: Optional[str] = None

    model_config = ConfigDict(populate_by_name=True)


# ==================== AI OCR 识别 Schema ====================

class OcrFieldMapping(BaseModel):
    """OCR字段映射配置"""
    source: str = Field(..., description="Function返回的字段名")
    target: str = Field(..., description="表单字段名")
    transform: Optional[str] = Field(None, description="转换规则")


class OcrSchemaField(BaseModel):
    """OCR结构化输出字段定义（与LLM节点SchemaField一致）"""
    name: str = Field(..., description="字段名")
    type: str = Field(default="string", description="字段类型: string/number/integer/boolean/array/object")
    description: str = Field(default="", description="字段描述")
    required: bool = Field(default=False, description="是否必填")
    items: Optional['OcrSchemaField'] = Field(None, description="array类型的元素定义")
    properties: Optional[List['OcrSchemaField']] = Field(None, description="object类型的子属性")
    enum: Optional[List[str]] = Field(None, description="枚举值（仅string类型）")
    default: Optional[Any] = Field(None, description="默认值")


class OcrRecognizeRequest(BaseModel):
    """OCR智能识别请求Schema"""
    file_id: str = Field(..., alias="fileId", description="文件ID")
    output_schema: Optional[List[OcrSchemaField]] = Field(None, alias="outputSchema", description="结构化输出字段定义")
    prompt: Optional[str] = Field(None, description="自定义提示词")

    model_config = ConfigDict(populate_by_name=True)


class OcrRecognizeResponse(BaseModel):
    """OCR智能识别响应Schema"""
    success: bool = Field(..., description="是否成功")
    raw_text: Optional[str] = Field(None, alias="rawText", description="原始识别文字")
    extracted_data: Optional[dict] = Field(None, alias="extractedData", description="提取的结构化数据")
    error: Optional[str] = Field(None, description="错误信息")

    model_config = ConfigDict(populate_by_name=True, ser_json_by_alias=True)


# ==================== 代码文件内容写回 Schema ====================

class SaveFileContentIn(BaseModel):
    """代码/文本文件内容保存"""
    content: str = Field(..., description="文件文本内容")
    expected_md5: Optional[str] = Field(
        None, alias="expectedMd5", description="期望的当前 MD5（乐观锁）"
    )

    model_config = ConfigDict(populate_by_name=True)


class FileAccessResponse(BaseModel):
    """文件/文件夹访问权限（与 AccessService 对齐）"""
    can_view: bool = Field(..., alias="canView")
    can_edit: bool = Field(..., alias="canEdit")
    can_manage_collaborators: bool = Field(
        False, alias="canManageCollaborators"
    )
    permission: Optional[str] = Field(
        None, description="view/edit/manage/owner"
    )

    model_config = ConfigDict(populate_by_name=True, ser_json_by_alias=True)


# ==================== 版本历史 / 活动日志 Schema ====================

class FileVersionResponse(BaseModel):
    """文件版本响应"""
    id: str
    file_id: str = Field(..., alias="fileId")
    version: int
    name: str
    size: int
    md5: Optional[str] = None
    mime_type: Optional[str] = Field(None, alias="mimeType")
    file_ext: Optional[str] = Field(None, alias="fileExt")
    source: str
    change_summary: Optional[str] = Field(None, alias="changeSummary")
    operator_id: Optional[str] = Field(None, alias="operatorId")
    operator_name: Optional[str] = Field(None, alias="operatorName")
    sys_create_datetime: Optional[CSTDatetime] = Field(None, alias="createdAt")

    model_config = ConfigDict(
        from_attributes=True, populate_by_name=True, ser_json_by_alias=True
    )


class FileActivityResponse(BaseModel):
    """文件活动响应"""
    id: str
    file_id: str = Field(..., alias="fileId")
    action: str
    operator_id: Optional[str] = Field(None, alias="operatorId")
    operator_name: Optional[str] = Field(None, alias="operatorName")
    comment: str = ""
    extra_data: dict = Field(default_factory=dict, alias="extraData")
    ip_address: str = Field(default="", alias="ipAddress")
    sys_create_datetime: Optional[CSTDatetime] = Field(None, alias="createdAt")

    model_config = ConfigDict(
        from_attributes=True, populate_by_name=True, ser_json_by_alias=True
    )


# ==================== 全局搜索 Schema ====================

class PathBreadcrumbItem(BaseModel):
    """搜索结果路径面包屑项"""
    id: str
    name: str


class FileSearchResultItem(FileManagerResponse):
    """全局搜索结果项（在文件响应上扩展路径面包屑）"""
    path_breadcrumb: List[PathBreadcrumbItem] = Field(
        default_factory=list,
        alias="pathBreadcrumb",
        description="从根到父目录的路径面包屑",
    )
    layout_hint: Optional[str] = Field(
        default="mine",
        alias="layoutHint",
        description="定位视图提示: mine/shared",
    )

    model_config = ConfigDict(
        from_attributes=True,
        populate_by_name=True,
        ser_json_by_alias=True,
    )


class FileRecentOpenedItem(FileSearchResultItem):
    """最近打开列表项"""
    last_accessed_at: Optional[CSTDatetime] = Field(
        None, alias="lastAccessedAt", description="最后访问时间"
    )
    access_count: int = Field(1, alias="accessCount", description="访问次数")

    model_config = ConfigDict(
        from_attributes=True,
        populate_by_name=True,
        ser_json_by_alias=True,
    )


class MarkPdfExportSettingsIn(BaseModel):
    """对齐 zq-mark / zq-md PDF 导出设置（边距单位：英寸）"""
    paperSize: str = Field(default="A4", description="A3/A4/A5/Letter/Legal")
    orientation: str = Field(default="portrait", description="portrait/landscape")
    margins: Optional[str] = Field(default="normal", description="边距预设（仅透传）")
    marginTop: float = Field(default=0.75, ge=0, le=2)
    marginBottom: float = Field(default=0.75, ge=0, le=2)
    marginLeft: float = Field(default=0.75, ge=0, le=2)
    marginRight: float = Field(default=0.75, ge=0, le=2)
    tableSplitAcrossPages: bool = Field(default=True, description="表格允许跨页拆分")
    tableRepeatHeader: bool = Field(default=True, description="表格跨页时续页重复表头")
    fontFamily: Optional[str] = Field(
        default="",
        max_length=500,
        description="CSS font-family 栈（空为默认；字体已写入 HTML）",
    )


class MarkPdfExportIn(BaseModel):
    """Markdown 编辑器导出 PDF"""
    html: str = Field(..., min_length=1, max_length=15_000_000, description="完整 HTML（已含导出样式）")
    title: Optional[str] = Field(default="document", max_length=200, description="文件名（不含扩展名）")
    settings: Optional[MarkPdfExportSettingsIn] = Field(
        default=None, description="纸张与页边距设置"
    )
