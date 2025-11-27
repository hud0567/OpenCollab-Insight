# 部署指南 Deployment Guide

## 快速部署清单

### 1. 克隆项目

```bash
git clone https://github.com/your-username/OpenCollab-Insight.git
cd OpenCollab-Insight
```

### 2. 配置环境变量

```bash
# 复制模板
cp .env.example .env

# 编辑 .env，填入你的 API 密钥
nano .env
```

必需配置：
```env
GEMINI_API_KEY=your_actual_api_key_here
GEMINI_BASE_URL=https://api.bltcy.ai/v1
GEMINI_MODEL=gemini-pro
```

### 3. 安装依赖

```bash
cd backend
pip install -r requirements.txt
```

### 4. 启动服务

```bash
python main.py
```

服务将运行在：http://localhost:8000

### 5. 验证部署

访问以下URL确认服务正常：
- 前端页面：http://localhost:8000
- API文档：http://localhost:8000/docs
- 健康检查：http://localhost:8000/api/v1/health

## 生产环境部署

### 使用 Docker（推荐）

```bash
# 构建镜像
docker build -t opencollab-insight .

# 运行容器
docker run -d \
  --name opencollab-insight \
  -p 8000:8000 \
  --env-file .env \
  opencollab-insight
```

### 使用 Gunicorn

```bash
# 安装 Gunicorn
pip install gunicorn

# 启动（4个worker）
cd backend
gunicorn main:app \
  --workers 4 \
  --worker-class uvicorn.workers.UvicornWorker \
  --bind 0.0.0.0:8000
```

### 使用 Nginx 反向代理

```nginx
server {
    listen 80;
    server_name your-domain.com;

    location / {
        proxy_pass http://127.0.0.1:8000;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
    }
}
```

## 环境变量说明

| 变量 | 说明 | 默认值 | 必需 |
|------|------|--------|------|
| `GEMINI_API_KEY` | Gemini LLM API密钥 | - | ✅ |
| `GEMINI_BASE_URL` | API基础URL | https://api.bltcy.ai/v1 | ❌ |
| `GEMINI_MODEL` | 模型名称 | gemini-pro | ❌ |
| `HOST` | 服务器地址 | 0.0.0.0 | ❌ |
| `PORT` | 服务器端口 | 8000 | ❌ |

## 常见问题

### Q: API密钥在哪里获取？
A: 请访问 https://api.bltcy.ai 注册并获取密钥

### Q: 如何更改端口？
A: 在 `.env` 文件中设置 `PORT=your_port`

### Q: 部署后前端页面404
A: 确保 `index.html` 在项目根目录，且 `backend/main.py` 中的路径配置正确

### Q: AI功能不可用
A: 检查 `GEMINI_API_KEY` 是否正确设置，并确保API服务可访问

## 监控与日志

### 查看日志

```bash
# 查看uvicorn日志
tail -f logs/app.log

# Docker容器日志
docker logs -f opencollab-insight
```

### 性能监控

建议使用以下工具：
- Prometheus + Grafana
- ELK Stack (Elasticsearch + Logstash + Kibana)
- Sentry (错误追踪)

## 安全建议

1. **生产环境必须使用HTTPS**
2. **定期更新依赖包**
3. **配置防火墙规则**
4. **定期备份数据**
5. **启用API访问限流**

## 更新部署

```bash
# 拉取最新代码
git pull origin main

# 更新依赖
pip install -r backend/requirements.txt --upgrade

# 重启服务
# Docker
docker restart opencollab-insight

# 或 systemd
sudo systemctl restart opencollab-insight
```

## 回滚版本

```bash
# 查看版本历史
git log --oneline

# 回滚到特定版本
git checkout <commit-hash>

# 重启服务
```

---

**需要帮助？** 请提交 Issue 或查看 [FAQ](docs/FAQ.md)
