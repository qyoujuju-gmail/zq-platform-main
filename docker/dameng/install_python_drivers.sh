#!/bin/sh
# Python 3.12 无法编译 DM8 安装包内旧版 dmPython 源码（C API 不兼容）。
# 正确组合：DM8 客户端 DPI（libdmdpi.so）+ PyPI 预编译 dmpython 2.5.32 wheel。
set -e

DMPYTHON_VERSION="${DMPYTHON_VERSION:-2.5.32}"
DM_HOME="${DM_HOME:-/opt/dmdbms}"
PY_SITE="${PY_SITE:-/root/.local/lib/python3.12/site-packages}"
export DM_HOME

pip config set global.index-url https://mirrors.aliyun.com/pypi/simple/
pip install --no-cache-dir --user setuptools wheel
pip install --no-cache-dir --user "dmpython==${DMPYTHON_VERSION}" dmAsync
pip install --no-cache-dir --user "dmsqlalchemy>=2.0.12" async_timeout

# 校验 import（勿 patch wheel libdmdpi，与 disql 官方库不兼容）
export LD_LIBRARY_PATH="${PY_SITE}/dmpython.libs:${PY_SITE}/dmssl:${DM_HOME}/bin"

python -c "
import dmPython
import dmAsync
from dmSQLAlchemy import dmasync
print('dameng pypi+dpi OK', dmPython.__file__)
"
