from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from app.config import settings
from app.database import engine, Base
from app.routers import (
    auth, member, dues, achievements,
    room, notification
)

Base.metadata.create_all(bind=engine)

app = FastAPI(
    title=settings.APP_NAME,
    version=settings.APP_VERSION,
    description="党务管理系统 - 支持党员全流程管理、党费管控、党建成果审核、活动室预约等功能"
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth.router, prefix="/api/auth", tags=["认证管理"])
app.include_router(member.router, prefix="/api/members", tags=["党员管理"])
app.include_router(dues.router, prefix="/api/dues", tags=["党费管理"])
app.include_router(achievements.router, prefix="/api/achievements", tags=["党建成果"])
app.include_router(room.router, prefix="/api/rooms", tags=["活动室管理"])
app.include_router(notification.router, prefix="/api/notifications", tags=["消息通知"])


@app.get("/")
def root():
    return {"message": "党务管理系统", "version": settings.APP_VERSION}
