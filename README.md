# 智能分配系统 - 完整部署指南

## 📋 系统要求

### 软件依赖
- **Python**: 3.10 或更高
- **Node.js**: 18.0 或更高
- **PostgreSQL**: 14 或更高
- **Git**: 版本控制

### 硬件建议
- **CPU**: 2核心或更多
- **内存**: 4GB 或更多
- **磁盘**: 10GB 可用空间

---

## 🗄️ 第一步：数据库环境配置

### 1.1 安装 PostgreSQL

**Windows (推荐使用安装器):**
```powershell
# 下载并安装 PostgreSQL 14+
# https://www.postgresql.org/download/windows/

# 或使用 Chocolatey
choco install postgresql
```

**macOS:**
```bash
brew install postgresql@14
brew services start postgresql@14
```

**Linux (Ubuntu):**
```bash
sudo apt update
sudo apt install postgresql-14 postgresql-contrib
sudo systemctl start postgresql
```

### 1.2 创建数据库

```bash
# 连接到 PostgreSQL
psql -U postgres

# 创建数据库和用户
CREATE DATABASE allocation_system;
CREATE USER alloc_user WITH PASSWORD 'your_secure_password';
GRANT ALL PRIVILEGES ON DATABASE allocation_system TO alloc_user;

# 退出
\q
```

### 1.3 安装 pgvector 扩展

```bash
# 克隆 pgvector 仓库
git clone https://github.com/pgvector/pgvector.git
cd pgvector

# 编译安装
make
sudo make install

# 进入数据库启用扩展
psql -U postgres -d allocation_system
CREATE EXTENSION vector;
\q
```

### 1.4 执行数据库初始化脚本

```bash
cd 智能分配系统
psql -U alloc_user -d allocation_system -f database/schema.sql
```

---

## 🐍 第二步：后端环境配置

### 2.1 创建 Python 虚拟环境

```bash
cd backend

# 创建虚拟环境
python -m venv venv

# 激活虚拟环境
# Windows
venv\Scripts\activate
# macOS/Linux
source venv/bin/activate
```

### 2.2 安装依赖

```bash
pip install -r requirements.txt
```

### 2.3 配置环境变量

```bash
# 复制环境变量模板
cp .env.example .env

# 编辑 .env 文件，填写以下关键配置
```

**`.env` 配置示例:**
```env
# 数据库配置
DATABASE_URL=postgresql+asyncpg://alloc_user:your_secure_password@localhost:5432/allocation_system
DATABASE_SYNC_URL=postgresql://alloc_user:your_secure_password@localhost:5432/allocation_system

# 智谱 AI 配置（必填）
ZHIPU_API_KEY=your_zhipu_api_key_here
ZHIPU_MODEL=glm-4

# OpenAI 配置（用于 Embedding，必填）
OPENAI_API_KEY=your_openai_api_key_here
OPENAI_EMBEDDING_MODEL=text-embedding-3-small
OPENAI_BASE_URL=https://api.openai.com/v1

# JWT 认证（生产环境务必修改）
SECRET_KEY=your-random-secret-key-change-this
ACCESS_TOKEN_EXPIRE_MINUTES=1440

# 应用配置
DEBUG=True
CORS_ORIGINS=["http://localhost:3000"]

# 推荐算法权重
WEIGHT_SKILL_MATCH=0.6
WEIGHT_HISTORY_PERFORMANCE=0.3
WEIGHT_WORKLOAD_FACTOR=0.1
```

### 2.4 获取 API Key

#### 智谱 GLM-4 API Key
1. 访问 [智谱AI开放平台](https://open.bigmodel.cn/)
2. 注册并登录
3. 前往"API Keys"页面创建密钥
4. 复制密钥到 `.env` 文件的 `ZHIPU_API_KEY`

#### OpenAI API Key
1. 访问 [OpenAI Platform](https://platform.openai.com/)
2. 登录并前往 API Keys 页面
3. 创建新的 API Key
4. 复制到 `.env` 文件的 `OPENAI_API_KEY`

**注意**: 如果无法访问 OpenAI，可以使用国内代理服务，修改 `OPENAI_BASE_URL`

### 2.5 启动后端服务

```bash
# 开发模式（自动重载）
python -m uvicorn app.main:app --reload --host 0.0.0.0 --port 8000

# 或直接运行
cd app
python main.py
```

访问 http://localhost:8000/api/docs 查看 API 文档

---

## ⚛️ 第三步：前端环境配置

### 3.1 安装依赖

```bash
cd ../frontend

# 使用 npm
npm install

# 或使用 pnpm (更快)
npm install -g pnpm
pnpm install
```

### 3.2 启动开发服务器

```bash
npm run dev
```

访问 http://localhost:3000

---

## 🚀 第四步：初始化数据

### 4.1 准备初始化脚本

创建 `backend/scripts/init_data.py`:

```python
"""
初始化示例数据
"""
import asyncio
from sqlalchemy import select
from app.core.database import AsyncSessionLocal
from app.models import Member, Skill, MemberSkill
from app.services.vector_service import vector_search_service

async def init_skills():
    """初始化技能库"""
    skills_data = [
        {"name": "Python", "category": "技术", "description": "后端开发语言"},
        {"name": "FastAPI", "category": "技术", "description": "Python Web框架"},
        {"name": "React", "category": "技术", "description": "前端框架"},
        {"name": "需求分析", "category": "业务", "description": "业务需求理解"},
        {"name": "项目管理", "category": "管理", "description": "项目规划执行"},
    ]
    
    async with AsyncSessionLocal() as db:
        for skill_data in skills_data:
            # 检查是否已存在
            result = await db.execute(
                select(Skill).where(Skill.name == skill_data["name"])
            )
            if not result.scalar_one_or_none():
                skill = Skill(**skill_data)
                db.add(skill)
                await db.flush()
                
                # 生成向量
                await vector_search_service.update_skill_embedding(
                    db, skill.id, skill.name, skill.description
                )
        
        await db.commit()
    
    print("✅ 技能库初始化完成")

async def init_members():
    """初始化示例成员"""
    members_data = [
        {
            "name": "张三",
            "email": "zhangsan@example.com",
            "department": "研发部",
            "position": "高级工程师",
            "max_workload_hours": 40
        },
    ]
    
    async with AsyncSessionLocal() as db:
        for member_data in members_data:
            result = await db.execute(
                select(Member).where(Member.email == member_data["email"])
            )
            if not result.scalar_one_or_none():
                member = Member(**member_data)
                db.add(member)
        
        await db.commit()
    
    print("✅ 示例成员初始化完成")

async def main():
    print("开始初始化数据...")
    await init_skills()
    await init_members()
    print("🎉 数据初始化完成！")

if __name__ == "__main__":
    asyncio.run(main())
```

### 4.2 运行初始化脚本

```bash
cd backend
python scripts/init_data.py
```

---

## ✅ 第五步：验证部署

### 5.1 检查后端健康状态

```bash
curl http://localhost:8000/health
```

预期响应：
```json
{
  "status": "healthy",
  "app_name": "智能分配系统",
  "version": "0.1.0"
}
```

### 5.2 测试 API 接口

访问 Swagger 文档：http://localhost:8000/api/docs

测试几个关键接口：
- `GET /api/v1/members` - 获取成员列表
- `GET /api/v1/members/skills` - 获取技能列表
- `POST /api/v1/projects` - 创建项目
- `POST /api/v1/projects/recommend-leader` - 推荐主导人

### 5.3 测试前端功能

1. 访问 http://localhost:3000
2. 浏览成员管理页面
3. 创建测试项目
4. 触发主导人推荐

---

## 🐛 常见问题排查

### 问题 1: pgvector 扩展安装失败

**解决方案:**
```bash
# 确保安装了编译工具
sudo apt install build-essential postgresql-server-dev-14

# 或使用预编译包（部分系统支持）
sudo apt install postgresql-14-pgvector
```

### 问题 2: 数据库连接失败

**检查清单:**
1. PostgreSQL 服务是否启动
2. 用户名和密码是否正确
3. 数据库名称是否存在
4. `pg_hba.conf` 是否允许本地连接

### 问题 3: OpenAI API 请求超时

**解决方案:**
1. 检查网络连接
2. 使用国内代理服务
3. 调整 `timeout` 配置

### 问题 4: 前端无法连接后端

**检查清单:**
1. 后端服务是否启动（端口 8000）
2. CORS 配置是否正确
3. Vite 代理配置是否正确

---

## 🔒 生产环境部署建议

### 1. 安全加固
- 修改 `SECRET_KEY` 为随机强密码
- 使用 HTTPS
- 配置防火墙规则
- 定期更新依赖包

### 2. 性能优化
- 使用 Gunicorn + Uvicorn Workers
- 配置 Nginx 反向代理
- 启用 Redis 缓存
- 数据库连接池优化

### 3. 监控与日志
- 配置日志轮转
- 集成 Prometheus 监控
- 设置告警规则

### 4. 备份策略
- 定期备份数据库
- 备份向量数据
- 版本控制配置文件

---

## 📞 技术支持

遇到问题？
1. 查看日志文件：`backend/logs/app.log`
2. 检查数据库日志：`/var/log/postgresql/`
3. 查阅 API 文档：http://localhost:8000/api/docs

---

## 🎉 部署完成！

现在你可以：
1. 登录系统添加团队成员
2. 为成员配置技能标签
3. 创建项目并获取 AI 推荐的主导人
4. 分配任务并跟踪进度

祝使用愉快！ 🚀
