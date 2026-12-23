#!/bin/sh
# Debian bookworm / trixie 兼容：python:3.12-slim 可能随时间切换基础版本
set -e
apt-get update
apt-get install -y --no-install-recommends \
  wget ca-certificates unzip libarchive-tools \
  libncurses6 libstdc++6
# trixie: libaio1t64 / libssl3t64；bookworm: libaio1 / libssl3
apt-get install -y --no-install-recommends libaio1t64 2>/dev/null \
  || apt-get install -y --no-install-recommends libaio1
apt-get install -y --no-install-recommends libssl3t64 2>/dev/null \
  || apt-get install -y --no-install-recommends libssl3
rm -rf /var/lib/apt/lists/*
