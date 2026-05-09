# 新能源挤压机裸铝扁线视觉检测系统

## 🛠 技术栈
- Frontend: Vue 3 + Element Plus + Vite
- Backend: FastAPI + SQLAlchemy + OpenCV
- Database: PostgreSQL

## 🚀 启动指南 (How to Run)
1. 确保 Docker Desktop 已启动。
2. 在根目录执行：`docker compose up --build`
3. 等待容器启动完成。

## 🔗 服务地址 (Services)
- Frontend: http://localhost:3207
- Backend Swagger: http://localhost:8207/docs
- Database: localhost:54329 (user: postgres / pass: postgres)

## 🧪 测试账号
- Admin: admin / 123456

---

## 🐳 Docker 镜像源配置 (Docker Registry Configuration)

### 推荐配置（基于实际项目验证）

#### 1. Docker 镜像源
使用官方 Docker Hub 镜像：
- `postgres:15-alpine`
- `python:3.11-slim`
- `node:20-alpine`
- `nginx:alpine`

#### 2. npm 依赖源
前端 Dockerfile 已配置淘宝镜像：
```dockerfile
RUN npm config set registry https://registry.npmmirror.com
```

#### 3. 前端构建加速规范 (Fast Build with npm ci)
1. 本地先执行一次 `npm install` 生成并更新 `package-lock.json`
2. 锁文件已提交到仓库
3. 容器内安装使用 `npm ci`，确保构建稳定且速度更快
