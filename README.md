# 党务管理系统

一个完整的党务全流程管理系统，使用Python FastAPI框架开发。

## 功能特性

### 1. 党员全流程管理
- 党员入党申请、培养、转正全流程线上流转
- 支持入党申请 → 党支部审查 → 党委审批 → 积极分子 → 预备党员 → 正式党员
- 思想汇报提交与审核
- 组织关系转接（内部/外部）

### 2. 党费预算管控
- 按工资基数自动计算每月党费额度
- 党费缴纳比例：
  - ≤3000元：0.5%
  - 3001-5000元：1%
  - 5001-10000元：1.5%
  - >10000元：2%
- 欠缴禁止参加组织活动
- 党费缴纳记录查询

### 3. 党建成果认领与审核
- 党员提交党建论文或荣誉
- 系统自动查重（文本相似度检测）
- 支部书记审核入库

### 4. 党员活动室预约
- 按支部分级预约活动室
- 使用前扫码签到
- 自动记录活动时长

### 5. 消息通知与待办提醒
- 站内信通知
- 待办事项管理
- 思想汇报提交提醒
- 组织生活提醒
- 党费缴纳待办提醒

## 技术栈

- **后端框架**: FastAPI
- **数据库**: SQLite (开发) / PostgreSQL (生产)
- **ORM**: SQLAlchemy 2.0
- **认证**: JWT (python-jose)
- **密码加密**: passlib (bcrypt)
- **二维码生成**: qrcode

## 项目结构

```
party_building/
├── app/
│   ├── core/              # 核心模块
│   │   ├── __init__.py
│   │   └── security.py    # 安全认证
│   ├── models/            # 数据模型
│   │   ├── __init__.py
│   │   └── models.py
│   ├── routers/           # API路由
│   │   ├── __init__.py
│   │   ├── auth.py        # 认证
│   │   ├── member.py      # 党员管理
│   │   ├── dues.py        # 党费管理
│   │   ├── achievements.py # 党建成果
│   │   ├── room.py        # 活动室预约
│   │   └── notification.py # 消息通知
│   ├── schemas/           # Pydantic模型
│   │   ├── __init__.py
│   │   └── schemas.py
│   ├── services/          # 业务逻辑
│   │   ├── __init__.py
│   │   ├── member_service.py
│   │   ├── dues_service.py
│   │   ├── achievement_service.py
│   │   ├── room_service.py
│   │   └── notification_service.py
│   ├── __init__.py
│   ├── config.py          # 配置文件
│   ├── database.py        # 数据库连接
│   └── main.py            # 应用入口
├── scripts/               # 脚本
│   ├── __init__.py
│   └── init_test_data.py  # 测试数据初始化
├── requirements.txt
├── .env.example
└── README.md
```

## 安装与运行

### 1. 安装依赖

```bash
pip install -r requirements.txt
```

### 2. 配置环境变量（可选）

```bash
cp .env.example .env
```

编辑 `.env` 文件，根据需要修改配置。

### 3. 初始化测试数据

```bash
python scripts/init_test_data.py
```

### 4. 启动服务

```bash
uvicorn app.main:app --reload
```

### 5. 访问API文档

- Swagger UI: http://127.0.0.1:8000/docs
- ReDoc: http://127.0.0.1:8000/redoc

## 测试账户

初始化测试数据后，可以使用以下账户登录：

| 角色 | 用户名 | 密码 | 说明 |
|------|--------|------|------|
| 管理员 | admin | admin123 | 系统管理员，拥有全部权限 |
| 支部书记 | secretary | secretary123 | 第一党支部书记 |
| 普通党员 | member | member123 | 第一党支部党员 |
| 入党申请人 | applicant | applicant123 | 待入党申请 |

## API端点说明

### 认证管理 (`/api/auth`)
- `POST /login` - 用户登录
- `POST /register` - 用户注册
- `GET /me` - 获取当前用户信息
- `PUT /me` - 更新当前用户信息

### 党员管理 (`/api/members`)
- 党支部管理
- 入党申请流程
- 思想汇报管理
- 组织关系转接

### 党费管理 (`/api/dues`)
- 党费预算查询
- 党费缴纳
- 欠费查询
- 工资基数更新

### 党建成果 (`/api/achievements`)
- 成果提交
- 查重检测
- 审核管理

### 活动室管理 (`/api/rooms`)
- 活动室管理
- 预约申请
- 签到签退

### 消息通知 (`/api/notifications`)
- 通知查询
- 待办管理

## 角色权限

| 权限 | 管理员 | 支部书记 | 普通党员 | 入党申请人 |
|------|--------|----------|----------|------------|
| 用户管理 | ✅ | ❌ | ❌ | ❌ |
| 党支部管理 | ✅ | ❌ | ❌ | ❌ |
| 入党审批 | ✅ | ✅(支部审查) | ❌ | ❌ |
| 党费收缴 | ✅ | ✅ | ❌ | ❌ |
| 成果审核 | ✅ | ✅ | ❌ | ❌ |
| 预约审批 | ✅ | ✅ | ❌ | ❌ |
| 提交申请 | ✅ | ✅ | ✅ | ✅ |
| 缴纳党费 | ✅ | ✅ | ✅ | ❌ |
| 预约活动室 | ✅ | ✅ | ✅(无欠费) | ❌ |

## 注意事项

1. **生产环境**请务必修改 `SECRET_KEY`
2. 建议使用 PostgreSQL 替代 SQLite
3. 可配置 SMTP 服务发送邮件通知
4. 欠缴党费的党员无法预约活动室

## License

MIT License
