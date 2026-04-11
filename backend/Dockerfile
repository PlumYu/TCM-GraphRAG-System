FROM python:3.11-slim

WORKDIR /app

# 国内 apt 镜像源（加速 Debian 包下载）
RUN sed -i 's|deb.debian.org|mirrors.aliyun.com|g' /etc/apt/sources.list.d/debian.sources

# 系统依赖
RUN apt-get update && apt-get install -y --no-install-recommends \
    gcc default-libmysqlclient-dev curl ffmpeg && \
    rm -rf /var/lib/apt/lists/*

# 先装依赖（利用 Docker 缓存）+ 国内 pip 镜像
COPY requirements.txt .
RUN pip install --no-cache-dir -i https://mirrors.aliyun.com/pypi/simple/ \
    -r requirements.txt python-multipart

# 拷贝项目代码
COPY . .

# 入口脚本 + 清理 Windows CRLF 换行符（防止 Git autocrlf 导致容器内解析出错）
RUN find /app -name '*.py' -exec sed -i 's/\r$//' {} + && \
    sed -i 's/\r$//' /app/docker-entrypoint.sh && chmod +x /app/docker-entrypoint.sh

EXPOSE 8000

ENTRYPOINT ["/app/docker-entrypoint.sh"]
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
