"""Tests for operation log middleware request body reading."""
import asyncio
import json
import unittest

from starlette.requests import Request

from utils.operation_log_middleware import _read_request_body


class ReadRequestBodyTestCase(unittest.TestCase):
    def test_body_cached_for_downstream_and_receive_unchanged(self):
        async def run():
            scope = {
                "type": "http",
                "method": "POST",
                "path": "/api/test",
                "headers": [(b"content-type", b"application/json")],
            }

            body = b'{"foo": "bar"}'
            call_count = 0

            async def asgi_receive():
                nonlocal call_count
                call_count += 1
                if call_count == 1:
                    return {"type": "http.request", "body": body, "more_body": False}
                return {"type": "http.disconnect"}

            request = Request(scope, asgi_receive)
            original_receive = request._receive

            parsed = await _read_request_body(request, max_body_size=4096)
            self.assertEqual(parsed, {"foo": "bar"})
            self.assertIs(request._receive, original_receive)

            downstream = json.loads((await request.body()).decode())
            self.assertEqual(downstream, {"foo": "bar"})
            self.assertEqual(call_count, 1)

            disconnect = await request._receive()
            self.assertEqual(disconnect["type"], "http.disconnect")
            self.assertEqual(call_count, 2)

        asyncio.run(run())


if __name__ == "__main__":
    unittest.main()
