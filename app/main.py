from fastapi import FastAPI, Request, HTTPException, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from fastapi.responses import HTMLResponse
from contextlib import asynccontextmanager
from app.config import settings
from app.database import engine, Base
from app.routers import (
    auth, member, dues, achievements,
    room, notification
)
from app.core.scheduler import start_scheduler, shutdown_scheduler
import os


@asynccontextmanager
async def lifespan(app: FastAPI):
    Base.metadata.create_all(bind=engine)
    start_scheduler()
    yield
    shutdown_scheduler()


app = FastAPI(
    title=settings.APP_NAME,
    version=settings.APP_VERSION,
    description="党务管理系统 - 支持党员全流程管理、党费管控、党建成果审核、活动室预约等功能",
    lifespan=lifespan
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

static_dir = os.path.join(os.path.dirname(__file__), "static")
templates_dir = os.path.join(os.path.dirname(__file__), "templates")

if os.path.exists(static_dir):
    app.mount("/static", StaticFiles(directory=static_dir), name="static")

templates = Jinja2Templates(directory=templates_dir) if os.path.exists(templates_dir) else None

app.include_router(auth.router, prefix="/api/auth", tags=["认证管理"])
app.include_router(member.router, prefix="/api/members", tags=["党员管理"])
app.include_router(dues.router, prefix="/api/dues", tags=["党费管理"])
app.include_router(achievements.router, prefix="/api/achievements", tags=["党建成果"])
app.include_router(room.router, prefix="/api/rooms", tags=["活动室管理"])
app.include_router(notification.router, prefix="/api/notifications", tags=["消息通知"])


@app.get("/", response_class=HTMLResponse)
async def index(request: Request):
    if templates:
        return templates.TemplateResponse(
            request=request,
            name="login.html"
        )
    return HTMLResponse("<h1>党务管理系统</h1><p>请启动完整服务</p>")


@app.get("/login", response_class=HTMLResponse)
async def login_page(request: Request):
    if templates:
        return templates.TemplateResponse(
            request=request,
            name="login.html"
        )
    raise HTTPException(status_code=404, detail="Template not found")


@app.get("/dashboard", response_class=HTMLResponse)
async def dashboard_page(request: Request):
    if templates:
        return templates.TemplateResponse(
            request=request,
            name="dashboard.html"
        )
    raise HTTPException(status_code=404, detail="Template not found")


@app.get("/dues", response_class=HTMLResponse)
async def dues_page(request: Request):
    if templates:
        return templates.TemplateResponse(
            request=request,
            name="dues.html"
        )
    raise HTTPException(status_code=404, detail="Template not found")


@app.get("/rooms", response_class=HTMLResponse)
async def rooms_page(request: Request):
    if templates:
        return templates.TemplateResponse(
            request=request,
            name="rooms.html"
        )
    raise HTTPException(status_code=404, detail="Template not found")


@app.get("/achievements", response_class=HTMLResponse)
async def achievements_page(request: Request):
    if templates:
        return templates.TemplateResponse(
            request=request,
            name="achievements.html"
        )
    raise HTTPException(status_code=404, detail="Template not found")


@app.get("/notifications", response_class=HTMLResponse)
async def notifications_page(request: Request):
    if templates:
        return templates.TemplateResponse(
            request=request,
            name="notifications.html"
        )
    raise HTTPException(status_code=404, detail="Template not found")


@app.get("/profile", response_class=HTMLResponse)
async def profile_page(request: Request):
    if templates:
        return templates.TemplateResponse(
            request=request,
            name="profile.html"
        )
    raise HTTPException(status_code=404, detail="Template not found")


@app.get("/health")
def health_check():
    return {"status": "healthy", "timestamp": __import__("datetime").datetime.now().isoformat()}


@app.get("/scheduler/status")
def scheduler_status():
    from app.core.scheduler import scheduler
    jobs = []
    for job in scheduler.get_jobs():
        jobs.append({
            "id": job.id,
            "name": job.name,
            "next_run_time": str(job.next_run_time) if job.next_run_time else None
        })
    return {"running": scheduler.running, "jobs": jobs}
