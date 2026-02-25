# 使用官方的 Buildozer 镜像
FROM kivy/buildozer:latest

# 设置工作目录
WORKDIR /app

# 复制项目文件到容器中
COPY . .

# 安装项目依赖
RUN pip install --upgrade pip
RUN pip install cython==0.29.36 kivy==2.1.0

# 开始打包
CMD ["buildozer", "android", "debug"]