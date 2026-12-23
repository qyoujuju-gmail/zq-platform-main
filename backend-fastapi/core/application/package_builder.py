#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""应用包 ZIP 构建与解析"""
from __future__ import annotations

import io
import json
import zipfile
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional, Tuple

from core.application.package_constants import (
    FORMAT_VERSION,
    RESOURCE_DIRS,
    RESOURCE_MENU,
)


def _json_dumps(data: Any) -> str:
    return json.dumps(data, ensure_ascii=False, indent=2)


def _json_loads(text: str) -> Any:
    return json.loads(text)


def build_package(
    application: dict,
    resources: Dict[str, Any],
    options: dict,
    dependencies: List[dict],
) -> bytes:
    """
    构建 .zqapp ZIP 包

    resources 结构:
      - "menus": list (单文件)
      - 其他类型: {code: payload}
    """
    resource_index: List[dict] = []
    stats: Dict[str, int] = {}

    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w", zipfile.ZIP_DEFLATED) as zf:
        for resource_type, items in resources.items():
            if resource_type == RESOURCE_MENU:
                if items:
                    zf.writestr("resources/menus.json", _json_dumps(items))
                    stats[resource_type] = len(items) if isinstance(items, list) else 1
                    resource_index.append({
                        "type": resource_type,
                        "code": "_all",
                        "file": "resources/menus.json",
                    })
                continue

            if not isinstance(items, dict):
                continue
            dir_name = RESOURCE_DIRS.get(resource_type, resource_type)
            stats[resource_type] = len(items)
            for code, payload in items.items():
                file_path = f"resources/{dir_name}/{code}.json"
                zf.writestr(file_path, _json_dumps(payload))
                resource_index.append({
                    "type": resource_type,
                    "code": code,
                    "file": file_path,
                })

        manifest = {
            "format_version": FORMAT_VERSION,
            "exported_at": datetime.now(timezone.utc).isoformat(),
            "source_application": {
                "code": application.get("code"),
                "name": application.get("name"),
                "version": application.get("version", 1),
            },
            "options": options,
            "stats": stats,
            "resource_index": resource_index,
            "dependencies": dependencies,
        }
        zf.writestr("manifest.json", _json_dumps(manifest))
        zf.writestr("application.json", _json_dumps(application))

    return buffer.getvalue()


class ParsedApplicationPackage:
    """解析后的应用包"""

    def __init__(
        self,
        manifest: dict,
        application: dict,
        resources: Dict[str, Any],
        raw_files: Dict[str, str],
    ):
        self.manifest = manifest
        self.application = application
        self.resources = resources
        self.raw_files = raw_files

    @property
    def format_version(self) -> str:
        return self.manifest.get("format_version") or ""

    @property
    def resource_index(self) -> List[dict]:
        return self.manifest.get("resource_index") or []

    @property
    def dependencies(self) -> List[dict]:
        return self.manifest.get("dependencies") or []

    @property
    def stats(self) -> dict:
        return self.manifest.get("stats") or {}


def parse_package(data: bytes) -> ParsedApplicationPackage:
    """解析 .zqapp ZIP 包"""
    raw_files: Dict[str, str] = {}
    resources: Dict[str, Any] = {}
    manifest: dict = {}
    application: dict = {}

    with zipfile.ZipFile(io.BytesIO(data), "r") as zf:
        for name in zf.namelist():
            if name.endswith("/"):
                continue
            with zf.open(name) as f:
                content = f.read().decode("utf-8")
            raw_files[name] = content

        if "manifest.json" not in raw_files:
            raise ValueError("Invalid package: missing manifest.json")
        if "application.json" not in raw_files:
            raise ValueError("Invalid package: missing application.json")

        manifest = _json_loads(raw_files["manifest.json"])
        application = _json_loads(raw_files["application.json"])

        for item in manifest.get("resource_index") or []:
            rtype = item.get("type") or ""
            code = item.get("code") or ""
            file_path = item.get("file") or ""
            if not rtype or not file_path:
                continue
            if rtype == RESOURCE_MENU:
                if file_path in raw_files:
                    resources[RESOURCE_MENU] = _json_loads(raw_files[file_path])
                continue
            if file_path not in raw_files:
                continue
            payload = _json_loads(raw_files[file_path])
            resources.setdefault(rtype, {})[code] = payload

    return ParsedApplicationPackage(
        manifest=manifest,
        application=application,
        resources=resources,
        raw_files=raw_files,
    )


def validate_package_format(pkg: ParsedApplicationPackage) -> Optional[str]:
    if pkg.format_version != FORMAT_VERSION:
        return f"Unsupported format version: {pkg.format_version}"
    if not pkg.application.get("code"):
        return "Missing application code in package"
    return None
