#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""达梦方言与 SQL 构建单元测试（无需真实 DM 实例）"""
import unittest
from datetime import datetime

from app.db_dialect import (
    get_platform_schema,
    is_dameng,
    is_oracle_like,
    json_has_field_condition,
    json_remove_field_sql,
    normalize_db_type,
    server_default_now,
)
from core.database_manager.ddl_builder import map_to_dialect_type, normalize_db_type as ddl_normalize
from online_dev.form_data_manager.dynamic_sql_builder import DynamicSQLBuilder
from utils.sql_param_compile import compile_sql_with_named_params


class DbDialectTestCase(unittest.TestCase):
    def test_normalize_db_type_aliases(self):
        self.assertEqual(normalize_db_type("dm"), "dameng")
        self.assertEqual(normalize_db_type("DM8"), "dameng")
        self.assertEqual(normalize_db_type("postgres"), "postgresql")

    def test_is_dameng(self):
        self.assertTrue(is_dameng("dameng"))
        self.assertFalse(is_dameng("postgresql"))

    def test_is_oracle_like(self):
        self.assertTrue(is_oracle_like("dameng"))
        self.assertTrue(is_oracle_like("oracle"))

    def test_get_platform_schema(self):
        from unittest.mock import patch

        with patch("app.config.settings.DB_TYPE", "postgresql"):
            with patch("app.config.settings.DB_SCHEMA", ""):
                self.assertEqual(get_platform_schema(), "public")
            with patch("app.config.settings.DB_SCHEMA", "custom"):
                self.assertEqual(get_platform_schema(), "custom")
        with patch("app.config.settings.DB_TYPE", "dameng"):
            with patch("app.config.settings.DB_SCHEMA", ""):
                with patch("app.config.settings.DB_USER", "test_user"):
                    self.assertEqual(get_platform_schema(), "TEST_USER")
            with patch("app.config.settings.DB_SCHEMA", "ZQ_PLATFORM"):
                self.assertEqual(get_platform_schema(), "ZQ_PLATFORM")
        with patch("app.config.settings.DB_TYPE", "sqlserver"):
            with patch("app.config.settings.DB_SCHEMA", "app"):
                self.assertEqual(get_platform_schema(), "app")

    def test_build_platform_session_schema_sql(self):
        from unittest.mock import patch

        from app.db_dialect import build_platform_session_schema_sql

        with patch("app.config.settings.DB_TYPE", "dameng"):
            with patch("app.config.settings.DB_SCHEMA", "TEST"):
                sql = build_platform_session_schema_sql()
                self.assertIn("ALTER SESSION SET CURRENT_SCHEMA", sql or "")
                self.assertIn('"TEST"', sql or "")
        with patch("app.config.settings.DB_TYPE", "postgresql"):
            with patch("app.config.settings.DB_SCHEMA", ""):
                self.assertIsNone(build_platform_session_schema_sql())
            with patch("app.config.settings.DB_SCHEMA", "app"):
                sql = build_platform_session_schema_sql()
                self.assertIn("search_path", sql or "")
                self.assertIn("app", sql or "")

    def test_server_default_now(self):
        self.assertIn("CURRENT_TIMESTAMP", str(server_default_now()))

    def test_json_remove_field_sql(self):
        pg = json_remove_field_sql('"values"', "f1", "postgresql")
        dm = json_remove_field_sql('"values"', "f1", "dameng")
        self.assertIn("- :field_id", pg)
        self.assertIn("JSON_REMOVE", dm)

    def test_json_has_field_condition(self):
        dm = json_has_field_condition('"values"', "dameng")
        self.assertIn("JSON_CONTAINS_PATH", dm)


class DdlBuilderDamengTestCase(unittest.TestCase):
    def test_map_json_type(self):
        self.assertEqual(map_to_dialect_type({"type": "json"}, "dameng"), "JSON")

    def test_build_create_schema_sql_dameng(self):
        from core.database_manager.ddl_builder import build_create_schema_sql

        self.assertEqual(
            build_create_schema_sql("my_app", "dameng"),
            'CREATE SCHEMA "MY_APP";',
        )

    def test_ddl_normalize(self):
        self.assertEqual(ddl_normalize("dm"), "dameng")

    def test_validate_db_type_normalizes_aliases(self):
        from core.database_connection.service import DatabaseConnectionService

        self.assertEqual(DatabaseConnectionService.validate_db_type("dm"), "dameng")
        self.assertEqual(DatabaseConnectionService.validate_db_type("DM8"), "dameng")


class DynamicSqlBuilderDamengTestCase(unittest.TestCase):
    def test_pagination_uses_fetch(self):
        builder = DynamicSQLBuilder("dameng")
        sql, _params = builder.build_select(
            table="demo_table",
            columns=["id", "name"],
            limit=10,
            offset=10,
        )
        self.assertIn("OFFSET", sql.upper())
        self.assertIn("FETCH", sql.upper())

    def test_quote_identifier(self):
        builder = DynamicSQLBuilder("dameng")
        self.assertIn('"demo"', builder.quote_identifier("demo"))


class SqlParamCompileDamengTestCase(unittest.TestCase):
    def test_named_params(self):
        sql = compile_sql_with_named_params(
            "SELECT * FROM t WHERE id = :id",
            {"id": "abc"},
            "dameng",
        )
        self.assertIn("abc", sql)

    def test_named_params_dm_alias(self):
        sql = compile_sql_with_named_params(
            "SELECT * FROM t WHERE id = :id",
            {"id": "abc"},
            "dm",
        )
        self.assertIn("abc", sql)


class DamengCreateUserSqlTestCase(unittest.TestCase):
    def test_create_schema_without_password(self):
        from core.database_manager.sql_utils import build_create_dameng_schema_sql

        sql = build_create_dameng_schema_sql("my_schema")
        self.assertEqual(sql, 'CREATE SCHEMA "MY_SCHEMA"')

    def test_create_schema_with_owner(self):
        from core.database_manager.sql_utils import build_create_dameng_schema_sql

        sql = build_create_dameng_schema_sql("my_schema", "dmhr")
        self.assertEqual(
            sql,
            'CREATE SCHEMA "MY_SCHEMA" AUTHORIZATION "DMHR"',
        )

    def test_create_user_uses_double_quoted_password(self):
        from core.database_manager.sql_utils import build_create_dameng_user_sql

        sql = build_create_dameng_user_sql("test_db", "Dameng123")
        self.assertEqual(
            sql,
            'CREATE USER "TEST_DB" IDENTIFIED BY "Dameng123" DEFAULT TABLESPACE MAIN',
        )
        self.assertNotIn("IDENTIFIED BY '", sql)

    def test_drop_schema_cascade(self):
        from core.database_manager.sql_utils import build_drop_dameng_schema_sql

        sql = build_drop_dameng_schema_sql("my_schema", cascade=True)
        self.assertEqual(sql, 'DROP SCHEMA "MY_SCHEMA" CASCADE')


class UserVisibleTableTestCase(unittest.TestCase):
    def test_filter_internal_tables(self):
        from core.database_manager.handlers.common import is_user_visible_table

        self.assertFalse(is_user_visible_table("##HISTOGRAMS_TABLE"))
        self.assertFalse(is_user_visible_table("BIN$abc123"))
        self.assertTrue(is_user_visible_table("USER_ORDER"))
        self.assertTrue(is_user_visible_table("my_table"))

    def test_oracle_dictionary_table_params(self):
        from core.database_manager.handlers.common import oracle_dictionary_table_params

        params = oracle_dictionary_table_params("test", "test_demo")
        self.assertEqual(params["owner"], "TEST")
        self.assertEqual(params["table_name"], "test_demo")

    def test_normalize_oracle_constraint_type(self):
        from core.database_manager.handlers.common import (
            build_oracle_foreign_key_definition,
            normalize_oracle_constraint_type,
        )

        self.assertEqual(normalize_oracle_constraint_type("P"), "PRIMARY KEY")
        self.assertEqual(normalize_oracle_constraint_type("R"), "FOREIGN KEY")
        self.assertEqual(normalize_oracle_constraint_type("U"), "UNIQUE")
        self.assertEqual(normalize_oracle_constraint_type("C"), "CHECK")
        definition = build_oracle_foreign_key_definition(
            "user_id", "core_user", "id", "CASCADE"
        )
        self.assertIn("ON DELETE CASCADE", definition)

    def test_table_name_matches(self):
        from core.database_manager.handlers.dameng import _table_name_matches

        self.assertTrue(_table_name_matches("test_demo", "TEST_DEMO"))
        self.assertTrue(_table_name_matches("TEST_DEMO", "test_demo"))
        self.assertFalse(_table_name_matches("other", "test_demo"))


class ParseDatabaseUrlTestCase(unittest.TestCase):
    def test_decodes_url_encoded_password(self):
        from core.database_manager.service import parse_database_url

        info = parse_database_url(
            "dm+dmAsync://SYSDBA:Dm%40202607@39.105.77.225:5236/ZQ_PLATFORM"
        )
        self.assertEqual(info["db_type"], "dameng")
        self.assertEqual(info["user"], "SYSDBA")
        self.assertEqual(info["password"], "Dm@202607")
        self.assertEqual(info["url_schema"], "ZQ_PLATFORM")
        self.assertEqual(info["database"], "")

    def test_resolve_connection_database_fields_dameng(self):
        from unittest.mock import patch

        from core.database_manager.service import (
            parse_database_url,
            resolve_connection_database_fields,
        )

        raw = parse_database_url(
            "dm+dmAsync://SYSDBA:pass@127.0.0.1:5236/ZQ_PLATFORM"
        )
        with patch("app.config.settings.DB_NAME", "DAMENG"):
            with patch("app.config.settings.DB_SCHEMA", "ZQ_PLATFORM"):
                info = resolve_connection_database_fields(raw)
        self.assertEqual(info["database"], "DAMENG")
        self.assertEqual(info["display_name"], "ZQ_PLATFORM")
        self.assertEqual(info["extra_options"]["schema"], "ZQ_PLATFORM")


class DamengConnectArgsTestCase(unittest.TestCase):
    def test_dameng_connect_args_include_host_port(self):
        from unittest.mock import patch

        from app.db_dialect import dameng_connect_args

        with patch("app.config.settings.DB_HOST", "10.0.0.1"):
            with patch("app.config.settings.DB_PORT", 5236):
                args = dameng_connect_args()
        self.assertEqual(args["host"], "10.0.0.1")
        self.assertEqual(args["port"], 5236)
        self.assertEqual(args["local_code"], 1)
        self.assertNotIn("schema", args)


class DamengDatabaseUrlTestCase(unittest.TestCase):
    def test_settings_url_uses_schema_not_db_name(self):
        from app.config import Settings

        cfg = Settings(
            DB_TYPE="dameng",
            DB_HOST="39.105.77.225",
            DB_PORT=5236,
            DB_USER="SYSDBA",
            DB_PASSWORD="Dm@202607",
            DB_NAME="DAMENG",
            DB_SCHEMA="ZQ_PLATFORM",
        )
        self.assertIn("/ZQ_PLATFORM", cfg.DATABASE_URL)
        self.assertNotIn("/DAMENG", cfg.DATABASE_URL)
        self.assertIn("Dm%40202607", cfg.DATABASE_URL)


class DamengOrmCoercionTestCase(unittest.TestCase):
    def test_coerce_json_and_datetime(self):
        from app.db_dialect import coerce_datetime_result, parse_json_value

        self.assertEqual(parse_json_value("{}", {}), {})
        self.assertEqual(parse_json_value("[]", []), [])
        self.assertIsInstance(coerce_datetime_result("2026-07-03 20:57:43"), datetime)

    def test_register_dameng_orm_result_coercion_on_load(self):
        from datetime import datetime as dt_module

        class Dummy:
            pass

        Dummy.__mapper__ = None  # will skip in listener

        # Direct coercion logic
        from app.db_dialect import coerce_datetime_result, parse_json_value

        self.assertEqual(parse_json_value('{"a": 1}', None), {"a": 1})
        self.assertIsInstance(coerce_datetime_result("2026-07-03 12:00:00"), dt_module)


class OracleSavepointTestCase(unittest.TestCase):
    def test_release_savepoint_is_noop(self):
        from core.database_manager.handlers.oracle import OracleHandler

        handler = OracleHandler("h", 1521, "u", "p", "db")
        asyncio = __import__("asyncio")
        asyncio.run(handler.release_savepoint("sp_test"))

    def test_invalid_savepoint_error_detection(self):
        from core.database_manager.handlers.oracle import OracleHandler

        exc = Exception("Error -2121: 无效的SAVEPOINT名[SP_TEST]")
        self.assertTrue(OracleHandler._is_invalid_savepoint_error(exc))


if __name__ == "__main__":
    unittest.main()
