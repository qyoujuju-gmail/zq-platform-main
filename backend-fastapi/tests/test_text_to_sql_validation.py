import unittest

from ai_platform.nodes.builtin.text_to_sql_node import validate_generated_sql


class TestTextToSqlValidation(unittest.TestCase):
    def test_query_mode_allows_select(self):
        self.assertTrue(
            validate_generated_sql(
                'SELECT id, name FROM users WHERE status = :status',
                'query',
            )
        )

    def test_query_mode_rejects_update(self):
        self.assertFalse(
            validate_generated_sql(
                'UPDATE users SET status = :status WHERE id = :id',
                'query',
            )
        )

    def test_execute_mode_allows_update_with_where(self):
        self.assertTrue(
            validate_generated_sql(
                'UPDATE users SET status = :status WHERE id = :id',
                'execute',
            )
        )

    def test_execute_mode_rejects_update_without_where(self):
        self.assertFalse(
            validate_generated_sql(
                'UPDATE users SET status = :status',
                'execute',
            )
        )

    def test_execute_mode_allows_delete_with_where(self):
        self.assertTrue(
            validate_generated_sql(
                'DELETE FROM orders WHERE id = :order_id',
                'execute',
            )
        )

    def test_execute_mode_allows_insert(self):
        self.assertTrue(
            validate_generated_sql(
                'INSERT INTO logs (action, user_id) VALUES (:action, :user_id)',
                'execute',
            )
        )

    def test_execute_mode_rejects_drop(self):
        self.assertFalse(
            validate_generated_sql(
                'DROP TABLE users',
                'execute',
            )
        )

    def test_execute_mode_rejects_with_delete_without_where(self):
        self.assertFalse(
            validate_generated_sql(
                'WITH cte AS (SELECT id FROM orders) DELETE FROM orders',
                'execute',
            )
        )

    def test_execute_mode_allows_on_conflict_do_update(self):
        self.assertTrue(
            validate_generated_sql(
                'INSERT INTO users (id, name) VALUES (:id, :name) '
                'ON CONFLICT (id) DO UPDATE SET name = EXCLUDED.name',
                'execute',
            )
        )

    def test_execute_mode_allows_with_delete_with_where(self):
        self.assertTrue(
            validate_generated_sql(
                'WITH cte AS (SELECT id FROM orders WHERE status = :status) '
                'DELETE FROM orders WHERE id IN (SELECT id FROM cte)',
                'execute',
            )
        )

    def test_invalid_sql_type_falls_back_to_query(self):
        from ai_platform.nodes.builtin.text_to_sql_node import resolve_sql_type

        self.assertEqual(resolve_sql_type('execute'), 'execute')
        self.assertEqual(resolve_sql_type('EXECUTE'), 'execute')
        self.assertEqual(resolve_sql_type('invalid'), 'query')

    def test_validate_normalizes_sql_type(self):
        self.assertTrue(
            validate_generated_sql(
                'UPDATE users SET status = :status WHERE id = :id',
                'EXECUTE',
            )
        )

    def test_execute_mode_rejects_multi_statement(self):
        self.assertFalse(
            validate_generated_sql(
                'UPDATE users SET status = 1 WHERE id = 1; DELETE FROM logs',
                'execute',
            )
        )

    def test_query_mode_allows_leading_line_comment(self):
        self.assertTrue(
            validate_generated_sql(
                '-- 查询用户\nSELECT id, name FROM users WHERE status = :status',
                'query',
            )
        )

    def test_query_mode_allows_leading_block_comment(self):
        self.assertTrue(
            validate_generated_sql(
                '/* 查询用户 */ SELECT id FROM users',
                'query',
            )
        )

    def test_query_mode_allows_semicolon_in_line_comment(self):
        self.assertTrue(
            validate_generated_sql(
                '-- 查询用户；包含部门名称\nSELECT id, name FROM users',
                'query',
            )
        )

    def test_query_mode_allows_trailing_semicolon(self):
        self.assertTrue(
            validate_generated_sql(
                'SELECT id FROM users WHERE status = :status;',
                'query',
            )
        )

    def test_query_mode_allows_semicolon_in_string_literal(self):
        self.assertTrue(
            validate_generated_sql(
                "SELECT id FROM users WHERE note = 'a;b'",
                'query',
            )
        )

    def test_query_mode_allows_semicolon_in_block_comment(self):
        self.assertTrue(
            validate_generated_sql(
                '/* 说明；含分号 */ SELECT id FROM users',
                'query',
            )
        )

    def test_query_mode_rejects_multi_statement(self):
        self.assertFalse(
            validate_generated_sql(
                'SELECT id FROM users; DELETE FROM users',
                'query',
            )
        )


if __name__ == '__main__':
    unittest.main()
