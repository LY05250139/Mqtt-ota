FROM python:3.11-slim

LABEL maintainer="ota-controller"

# 设置工作目录
WORKDIR /app

# 安装依赖
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# 复制项目代码
COPY . .

# 创建持久化目录
RUN mkdir -p /app/data /app/logs

# 创建非root用户运行（安全最佳实践）
RUN useradd -m -u 1000 otauser && chown -R otauser:otauser /app
USER otauser

# 设置时区环境变量
ENV TZ=Asia/Shanghai

# 启动双指令控制器
CMD ["python", "dual_controller.py"]
