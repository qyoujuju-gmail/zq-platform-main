#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""数据源系统变量注入单元测试"""
import unittest
from unittest.mock import AsyncMock, MagicMock, patch

from core.data_source.system_params import (
    SYSTEM_PARAM_KEYS,
    build_system_params_from_context,
    collect_referenced_system_param_keys,
    collect_system_param_keys_for_source,
    merge_with_system_params,
)


class DataSourceSystemParamsTestCase(unittest.TestCase):
    def test_build_system_params_from_context(self):
        with patch(
            "utils.context.get_current_user_info_from_context",
            return_value={
                "user_id": "u-1",
                "username": "Alice",
                "dept_id": "d-9",
            },
        ):
            params = build_system_params_from_context()

        self.assertEqual(params["currentUserId"], "u-1")
        self.assertEqual(params["currentUserName"], "Alice")
        self.assertEqual(params["currentDeptId"], "d-9")
        self.assertTrue(params["currentDate"])
        self.assertTrue(params["currentTime"])
        for key in SYSTEM_PARAM_KEYS:
            self.assertIn(key, params)

    def test_collect_referenced_keys_sql_and_api(self):
        keys = collect_referenced_system_param_keys(
            "SELECT * FROM t WHERE u = :currentUserId AND d = :currentDeptId",
            "/api/x?uid={currentUserId}&t={currentTime}",
        )
        self.assertEqual(
            keys,
            {"currentUserId", "currentDeptId", "currentTime"},
        )

    def test_merge_only_referenced_keys(self):
        system = {
            "currentDate": "2026-01-01",
            "currentTime": "12:00:00",
            "currentUserId": "u-sys",
            "currentUserName": "Sys",
            "currentDeptId": "d-sys",
        }
        merged = merge_with_system_params(
            {"keyword": "abc"},
            system_params=system,
            referenced_keys={"currentUserId"},
        )
        self.assertEqual(merged["currentUserId"], "u-sys")
        self.assertNotIn("currentTime", merged)
        self.assertNotIn("currentDate", merged)
        self.assertEqual(merged["keyword"], "abc")

    def test_merge_request_overrides_non_empty(self):
        system = {
            "currentDate": "2026-01-01",
            "currentTime": "12:00:00",
            "currentUserId": "u-sys",
            "currentUserName": "Sys",
            "currentDeptId": "d-sys",
        }
        merged = merge_with_system_params(
            {
                "currentUserId": "u-req",
                "currentDeptId": "",
                "keyword": "abc",
            },
            system_params=system,
            referenced_keys={"currentUserId", "currentDeptId"},
        )
        self.assertEqual(merged["currentUserId"], "u-req")
        # 空字符串不覆盖系统变量
        self.assertEqual(merged["currentDeptId"], "d-sys")
        self.assertEqual(merged["keyword"], "abc")

    def test_collect_from_default_filter_sql_request(self):
        keys = collect_system_param_keys_for_source(
            source_type="sql",
            sql_content="SELECT 1",
            request_params={"defaultFilterSql": "x = :currentUserId"},
        )
        self.assertEqual(keys, {"currentUserId"})

    def test_execute_source_injects_only_referenced(self):
        from types import SimpleNamespace

        from core.data_source.service import DataSourceService

        source = SimpleNamespace(
            code="ds1",
            status=True,
            source_type="sql",
            result_type="list",
            params=[],
            page_config={},
            list_config={},
            field_mapping=None,
            cache_enabled=False,
            cache_ttl=0,
            sql_content="SELECT :currentUserId AS uid, :keyword AS kw",
            db_connection="default",
            db_database="",
            db_schema="",
            static_data=None,
            tree_config={},
            chart_config={},
            api_url="",
            api_headers=None,
            api_query_params=None,
            api_body=None,
            api_auth_config=None,
        )

        async def run():
            with (
                patch("core.data_source.service.apply_data_source_json_fields"),
                patch(
                    "utils.context.get_current_user_info_from_context",
                    return_value={
                        "user_id": "u-42",
                        "username": "Bob",
                        "dept_id": "d-1",
                    },
                ),
                patch.object(
                    DataSourceService,
                    "_execute_sql",
                    new_callable=AsyncMock,
                    return_value=[{"ok": 1}],
                ) as mock_sql,
                patch.object(
                    DataSourceService,
                    "_transform_result",
                    side_effect=lambda result, _src: result,
                ),
            ):
                await DataSourceService.execute_source(
                    MagicMock(),
                    source,
                    {"keyword": "hello"},
                )

            args = mock_sql.await_args.args
            params = args[-1] if isinstance(args[-1], dict) else args[2]
            self.assertEqual(params["currentUserId"], "u-42")
            self.assertEqual(params["keyword"], "hello")
            # 未引用的系统变量不应注入（避免污染缓存键）
            self.assertNotIn("currentTime", params)
            self.assertNotIn("currentDeptId", params)

        import asyncio

        asyncio.run(run())

    def test_api_query_excludes_system_params(self):
        from core.data_source.service import DataSourceService

        async def run():
            with patch("httpx.AsyncClient") as mock_client_cls:
                mock_client = MagicMock()
                mock_client_cls.return_value.__aenter__ = AsyncMock(
                    return_value=mock_client
                )
                mock_client_cls.return_value.__aexit__ = AsyncMock(return_value=None)

                mock_resp = MagicMock()
                mock_resp.status_code = 200
                mock_resp.json.return_value = [{"id": 1}]
                mock_client.get = AsyncMock(return_value=mock_resp)

                await DataSourceService._execute_api_internal(
                    url="https://example.com/api/{currentUserId}",
                    method="GET",
                    headers={},
                    query_params=[
                        {
                            "key": "uid",
                            "value": "{currentUserId}",
                            "enabled": True,
                        }
                    ],
                    body_type="none",
                    body={},
                    content_type="",
                    timeout=5,
                    data_path="",
                    auth_type="none",
                    auth_config={},
                    retry_count=0,
                    retry_interval=1,
                    success_condition={},
                    proxy="",
                    follow_redirects=True,
                    verify_ssl=True,
                    params={
                        "currentUserId": "u-9",
                        "currentTime": "2026-01-01 00:00:00",
                        "keyword": "x",
                    },
                )

                called_params = mock_client.get.await_args.kwargs["params"]
                self.assertEqual(called_params.get("uid"), "u-9")
                self.assertEqual(called_params.get("keyword"), "x")
                self.assertNotIn("currentUserId", called_params)
                self.assertNotIn("currentTime", called_params)
                self.assertIn(
                    "u-9",
                    mock_client.get.await_args.args[0],
                )

        import asyncio

        asyncio.run(run())


if __name__ == "__main__":
    unittest.main()
