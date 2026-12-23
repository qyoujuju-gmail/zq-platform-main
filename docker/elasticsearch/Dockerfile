FROM elasticsearch:8.15.0

USER root

# 安装中文 IK 分词插件
RUN bin/elasticsearch-plugin install --batch https://get.infini.cloud/elasticsearch/analysis-ik/8.15.0

# 健康检查备用（部分基础镜像未预装 curl）
RUN (command -v curl >/dev/null 2>&1) || \
    (microdnf install -y curl 2>/dev/null) || \
    (apt-get update && apt-get install -y --no-install-recommends curl && rm -rf /var/lib/apt/lists/*)

USER elasticsearch

# 固定节点名，避免容器 ID 作为 hostname 导致 Java getLocalHost() 解析失败
ENV node.name=elasticsearch
ENV discovery.type=single-node
ENV xpack.security.enabled=false
ENV ES_JAVA_OPTS="-Xms512m -Xmx512m"

EXPOSE 9200 9300
