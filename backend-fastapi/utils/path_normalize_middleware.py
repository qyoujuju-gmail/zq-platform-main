#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""Normalize request paths when redirect_slashes=False on the app."""
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.requests import Request


class StripTrailingSlashMiddleware(BaseHTTPMiddleware):
    """Strip trailing slash from paths (except root) so both /path and /path/ match."""

    async def dispatch(self, request: Request, call_next):
        path = request.scope.get("path", "")
        if len(path) > 1 and path.endswith("/"):
            request.scope["path"] = path.rstrip("/")
        return await call_next(request)
