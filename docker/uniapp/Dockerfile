# ZQ Platform 移动端（uni-app H5）镜像
# 构建上下文：E:/ZQ（仓库根目录）
# 用法： docker compose -f D:/zq-platform/docker-compose.d.yml build uniapp

FROM node:20-alpine AS builder
WORKDIR /app

RUN npm install -g pnpm@10 --registry=https://registry.npmmirror.com

# 先装依赖（利用层缓存）
COPY uniapp-zq/package.json uniapp-zq/pnpm-lock.yaml ./
RUN pnpm install --no-frozen-lockfile --prefer-offline --registry=https://registry.npmmirror.com

COPY uniapp-zq/ ./
RUN pnpm run build:h5

FROM nginx:alpine
RUN apk add --no-cache curl
COPY docker/uniapp/conf.d/ /etc/nginx/conf.d/
COPY --from=builder /app/dist/build/h5 /usr/share/nginx/html
RUN chmod -R 755 /usr/share/nginx/html
EXPOSE 80
HEALTHCHECK --interval=30s --timeout=3s --start-period=10s --retries=3 \
    CMD curl -f http://localhost/ || exit 1
CMD ["nginx", "-g", "daemon off;"]
