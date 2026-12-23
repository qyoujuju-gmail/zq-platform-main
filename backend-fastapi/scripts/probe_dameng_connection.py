#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""达梦连接探测与诊断（Docker entrypoint / 排障）。"""
from __future__ import annotations

import argparse
import asyncio
import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))


def _setup_ld_path() -> None:
    dm_home = Path(os.environ.get("DM_HOME", "/opt/dmdbms"))
    site = Path(
        os.environ.get(
            "PY_SITE",
            "/root/.local/lib/python3.12/site-packages",
        )
    )
    mode = os.environ.get("DAMENG_LD_MODE", "pypi")
    official: list[str] = []
    if (dm_home / "drivers" / "dpi" / "libdmdpi.so").is_file() or (
        dm_home / "bin" / "libdmdpi.so"
    ).is_file():
        official = [str(dm_home / "bin"), str(dm_home / "drivers" / "dpi")]
    pypi: list[str] = []
    if (site / "dmpython.libs").is_dir():
        pypi.append(str(site / "dmpython.libs"))
    if (site / "dmssl").is_dir():
        pypi.append(str(site / "dmssl"))
    if (dm_home / "bin").is_dir():
        pypi.append(str(dm_home / "bin"))

    if mode == "official":
        parts = official
    elif mode == "pypi":
        parts = pypi
    else:
        if official:
            parts = official + [p for p in pypi if p not in official]
        else:
            parts = pypi

    os.environ["LD_LIBRARY_PATH"] = ":".join(parts)


def _print_egress_ip() -> None:
    import urllib.request

    endpoints = (
        "https://api.ipify.org",
        "https://ifconfig.me/ip",
        "https://icanhazip.com",
    )
    for url in endpoints:
        try:
            ip = urllib.request.urlopen(url, timeout=5).read().decode().strip()
            if ip:
                print(f"容器出口 IP: {ip}")
                print("  → 若达梦启用 IP 白名单，请放行此 IP（TCP 5236 通 ≠ dmPython 握手成功）")
                return
        except Exception:
            continue
    print("无法检测容器出口 IP（外网可能被禁）")
    print("  → 请在 Docker 宿主机执行: curl -s https://api.ipify.org")
    print("  → 将达梦服务器白名单/安全组放行该公网 IP 的 5236 出站访问")


def _probe_tcp() -> None:
    import socket

    from app.config import settings

    with socket.create_connection((settings.DB_HOST, settings.DB_PORT), timeout=5):
        return


def _disql_login(user: str, password: str, host: str, port: int) -> str:
    """disql 登录串；密码含 @/: 等时必须用双引号包裹。"""
    escaped = password.replace("\\", "\\\\").replace('"', '\\"')
    return f'{user}/"{escaped}"@{host}:{port}'


async def _probe_dmasync() -> None:
    from app.config import settings
    from app.db_dialect import dameng_schema_name, ensure_dameng_driver_available
    from core.database_manager.handlers.pools import probe_dmasync_connection

    ensure_dameng_driver_available()
    await probe_dmasync_connection(
        settings.DB_HOST,
        settings.DB_PORT,
        settings.DB_USER,
        settings.DB_PASSWORD,
        dameng_schema_name(),
    )


def _probe_dmpython_dsn() -> None:
    import dmPython

    from app.config import settings

    dsn = f"{settings.DB_HOST}:{settings.DB_PORT}"
    conn = dmPython.connect(
        user=settings.DB_USER,
        password=settings.DB_PASSWORD,
        dsn=dsn,
        local_code=1,
        connection_timeout=30,
        login_timeout=30000,
    )
    try:
        cursor = conn.cursor()
        try:
            cursor.execute("SELECT 1 FROM DUAL")
        finally:
            cursor.close()
    finally:
        conn.close()


def _dameng_login_uri(user: str, password: str, host: str, port: int, schema: str = "") -> str:
    escaped = password.replace("\\", "\\\\").replace('"', '\\"')
    uri = f'{user}/"{escaped}"@{host}:{port}'
    if schema:
        uri = f"{uri}/{schema}"
    return uri


def _probe_dmpython_login_uri() -> None:
    import dmPython

    from app.config import settings
    from app.db_dialect import dameng_schema_name

    uri = _dameng_login_uri(
        settings.DB_USER,
        settings.DB_PASSWORD,
        settings.DB_HOST,
        settings.DB_PORT,
        dameng_schema_name(),
    )
    conn = dmPython.connect(uri)
    try:
        cursor = conn.cursor()
        try:
            cursor.execute("SELECT 1 FROM DUAL")
        finally:
            cursor.close()
    finally:
        conn.close()


def _probe_dmpython_server() -> None:
    import dmPython

    from app.config import settings

    conn = dmPython.connect(
        user=settings.DB_USER,
        password=settings.DB_PASSWORD,
        server=settings.DB_HOST,
        port=settings.DB_PORT,
        local_code=1,
        connection_timeout=30,
        login_timeout=30000,
    )
    try:
        cursor = conn.cursor()
        try:
            cursor.execute("SELECT 1 FROM DUAL")
        finally:
            cursor.close()
    finally:
        conn.close()


async def _probe_sqlalchemy() -> None:
    from sqlalchemy import text

    from app.db_dialect import apply_platform_session_schema_async, create_platform_async_engine

    engine = create_platform_async_engine()
    try:
        async with engine.connect() as conn:
            await apply_platform_session_schema_async(conn)
            await conn.execute(text("SELECT 1 FROM DUAL"))
    finally:
        await engine.dispose()


async def wait_ready(timeout: int, interval: float) -> None:
    from app.db_dialect import wait_dameng_connection

    await wait_dameng_connection(timeout=timeout, interval=interval)
    print("达梦 dmPython 连接就绪")


def _probe_disql() -> None:
    import subprocess

    from app.config import settings

    disql = Path(os.environ.get("DM_HOME", "/opt/dmdbms")) / "bin" / "disql"
    if not disql.is_file():
        raise FileNotFoundError(f"disql not found: {disql}")
    conn = _disql_login(
        settings.DB_USER,
        settings.DB_PASSWORD,
        settings.DB_HOST,
        settings.DB_PORT,
    )
    proc = subprocess.run(
        [str(disql), conn],
        input="exit\n",
        capture_output=True,
        text=True,
        timeout=20,
    )
    if proc.returncode != 0:
        detail = (proc.stderr or proc.stdout or "").strip()
        raise RuntimeError(detail or f"disql exit {proc.returncode}")


def diagnose() -> int:
    from app.config import settings
    from app.db_dialect import dameng_schema_name, ensure_dameng_driver_available, sanitize_database_url

    _setup_ld_path()
    ensure_dameng_driver_available()

    import dmAsync
    import dmPython

    print("=== 达梦连接诊断 ===")
    print(f"dmPython: {getattr(dmPython, '__version__', os.environ.get('DMPYTHON_VERSION', '?'))}")
    print(f"dmAsync: {getattr(dmAsync, '__version__', '?')}")
    print(f"DM_HOME: {os.environ.get('DM_HOME', '/opt/dmdbms')}")
    print(f"DMDRIVER_SOURCE: {os.environ.get('DMDRIVER_SOURCE', '(unknown)')}")
    print(f"dmPython module: {getattr(dmPython, '__file__', '?')}")
    dm_home = Path(os.environ.get("DM_HOME", "/opt/dmdbms"))
    dpi_ok = (dm_home / "drivers" / "dpi" / "libdmdpi.so").is_file() or (
        dm_home / "bin" / "libdmdpi.so"
    ).is_file()
    print(f"DM8 client DPI: {'OK' if dpi_ok else 'MISSING (镜像需 INSTALL_DAMENG=1 且 --build)'}")
    print(f"LD_LIBRARY_PATH: {os.environ.get('LD_LIBRARY_PATH', '(未设置)')}")
    print(f"DAMENG_LD_MODE: {os.environ.get('DAMENG_LD_MODE', 'pypi')}")
    print(f"目标: {settings.DB_HOST}:{settings.DB_PORT} schema={dameng_schema_name() or '(default)'}")
    print(f"DATABASE_URL: {sanitize_database_url(settings.DATABASE_URL)}")
    _print_egress_ip()
    print()

    checks = [
        ("TCP (socket)", lambda: _probe_tcp()),
        ("disql (官方客户端)", lambda: _probe_disql()),
        ("dmAsync + ALTER SESSION", _probe_dmasync),
        ("dmPython (dsn)", lambda: _probe_dmpython_dsn()),
        ("dmPython (server/port)", lambda: _probe_dmpython_server()),
        ("SQLAlchemy dm+dmAsync", _probe_sqlalchemy),
    ]
    optional = [
        ("dmPython (login uri, 密码含@时常失败)", lambda: _probe_dmpython_login_uri()),
    ]
    failed = 0
    for label, fn in checks:
        try:
            if asyncio.iscoroutinefunction(fn):
                asyncio.run(fn())
            else:
                fn()
            print(f"  OK  {label}")
        except Exception as exc:
            failed += 1
            print(f"  FAIL {label}: {exc}")

    for label, fn in optional:
        try:
            fn()
            print(f"  OK  {label} (optional)")
        except Exception as exc:
            print(f"  SKIP {label}: {exc}")

    if failed:
        print()
        print("排查建议:")
        print("  1. dmAsync 失败：确认镜像已 rebuild（INSTALL_DAMENG=1）且 LD=pypi 模式")
        print("  2. docker compose ... build backend && up -d --force-recreate backend")
        print("  3. LD 须为 pypi: dmpython.libs + dmssl + /opt/dmdbms/bin，勿 patch libdmdpi")
        return 1
    return 0


def main() -> None:
    parser = argparse.ArgumentParser(description="达梦连接探测")
    parser.add_argument("--wait", type=int, default=0, help="等待连接就绪（秒）")
    parser.add_argument("--interval", type=float, default=2.0, help="重试间隔（秒）")
    parser.add_argument("--diagnose", action="store_true", help="输出完整诊断")
    args = parser.parse_args()

    _setup_ld_path()

    if args.diagnose:
        raise SystemExit(diagnose())

    if args.wait > 0:
        asyncio.run(wait_ready(args.wait, args.interval))
        return

    asyncio.run(_probe_dmasync())
    print("达梦连接 OK")


if __name__ == "__main__":
    main()
