#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""PostgreSQL 元数据列表查询回归测试"""
import inspect
import unittest


class TestPostgreSQLMetadataQueries(unittest.TestCase):
    def test_get_databases_uses_oid_for_size(self):
        from core.database_manager.handlers.postgresql import PostgreSQLHandler

        source = inspect.getsource(PostgreSQLHandler.get_databases)
        self.assertIn("pg_database_size(d.oid)", source)
        self.assertNotIn("pg_database_size(d.datname)", source)

    def test_get_schemas_uses_pg_namespace_oid_count(self):
        from core.database_manager.handlers.postgresql import PostgreSQLHandler

        source = inspect.getsource(PostgreSQLHandler.get_schemas)
        self.assertIn("pg_catalog.pg_namespace", source)
        self.assertIn("c.relnamespace = n.oid", source)
        self.assertNotIn("information_schema.schemata", source)

    def test_get_schemas_uses_connect_target_database(self):
        from core.database_manager.handlers.postgresql import PostgreSQLHandler

        source = inspect.getsource(PostgreSQLHandler.get_schemas)
        self.assertIn("_connect_target_database", source)

    def test_get_tables_uses_pg_class_oid_not_regclass_concat(self):
        from core.database_manager.handlers.postgresql import PostgreSQLHandler

        source = inspect.getsource(PostgreSQLHandler.get_tables)
        self.assertIn("pg_catalog.pg_class", source)
        self.assertIn("pg_total_relation_size(c.oid)", source)
        self.assertNotIn("schemaname || '.' || tablename", source)

    def test_resolve_helpers_exist(self):
        from core.database_manager.handlers.postgresql import PostgreSQLHandler

        self.assertTrue(hasattr(PostgreSQLHandler, "_resolve_schema_name"))
        self.assertTrue(hasattr(PostgreSQLHandler, "_resolve_database_name"))
        self.assertTrue(hasattr(PostgreSQLHandler, "_connect_target_database"))


if __name__ == "__main__":
    unittest.main()
