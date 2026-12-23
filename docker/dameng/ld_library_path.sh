#!/bin/sh
# 输出达梦 LD_LIBRARY_PATH
# DAMENG_LD_MODE:
#   pypi     - PyPI dmpython wheel 自带 libdmdpi（默认，与 disql 官方客户端可并存）
#   official - 仅 $DM_HOME DPI（须从 $DM_HOME 源码编译 dmPython，勿与 PyPI wheel 同用）
#   hybrid   - 已废弃：官方 libdmdpi 优先会导致 PyPI dmPython -70028
DM_HOME="${DM_HOME:-/opt/dmdbms}"
PY_SITE="${PY_SITE:-/root/.local/lib/python3.12/site-packages}"
MODE="${DAMENG_LD_MODE:-pypi}"

official=""
if [ -f "${DM_HOME}/drivers/dpi/libdmdpi.so" ] || [ -f "${DM_HOME}/bin/libdmdpi.so" ]; then
  official="${DM_HOME}/bin:${DM_HOME}/drivers/dpi"
fi

pypi=""
if [ -d "${PY_SITE}/dmpython.libs" ]; then
  pypi="${PY_SITE}/dmpython.libs"
  if [ -d "${PY_SITE}/dmssl" ]; then
    pypi="${pypi}:${PY_SITE}/dmssl"
  fi
  # 覆盖后的 libdmdpi 可能依赖 DM 客户端其它 .so（disql 同目录）
  if [ -d "${DM_HOME}/bin" ]; then
    pypi="${pypi}:${DM_HOME}/bin"
  fi
fi

case "${MODE}" in
  official)
    printf '%s' "${official}"
    ;;
  pypi)
    printf '%s' "${pypi}"
    ;;
  hybrid|*)
    # PyPI wheel 内置 libdmdpi，不可与官方 libdmdpi 混用（disql 仍走 DM_HOME 不受影响）
    if [ -n "${pypi}" ]; then
      printf '%s' "${pypi}"
    else
      printf '%s' "${official}"
    fi
    ;;
esac
