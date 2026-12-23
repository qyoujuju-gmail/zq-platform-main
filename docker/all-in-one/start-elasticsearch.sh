#!/bin/bash
set -euo pipefail

ES_HOME="${ES_HOME:-/opt/elasticsearch}"
export ES_HOME
export ES_JAVA_HOME="${ES_JAVA_HOME:-${ES_HOME}/jdk}"
export ES_PATH_CONF="${ES_PATH_CONF:-${ES_HOME}/config}"
export ES_JAVA_OPTS="${ES_JAVA_OPTS:--Xms256m -Xmx512m}"

exec "${ES_HOME}/bin/elasticsearch"
