import logging
import os

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse

from app.api.routes import router
from app.core.config import settings
from app.core.logging_config import configure_logging
from app.db.base import Base
from app.db.session import SessionLocal, engine
from app.services.seed import run_seed

configure_logging()
logger = logging.getLogger(__name__)

app = FastAPI(title=settings.app_name)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(router, prefix=settings.api_prefix, tags=["检测系统"])


@app.on_event("startup")
def startup_event():
    os.makedirs(settings.image_root, exist_ok=True)
    Base.metadata.create_all(bind=engine)
    db = SessionLocal()
    try:
        run_seed(db)
    finally:
        db.close()
    logger.info("服务启动完成，数据库初始化与种子数据检查已完成")


@app.get("/health")
def health():
    return {"status": "ok", "message": "服务运行正常"}


@app.get("/api/v1/images/{image_path:path}")
def get_image(image_path: str):
    full_path = os.path.normpath(os.path.join(settings.image_root, image_path))
    if not full_path.startswith(os.path.normpath(settings.image_root)):
        raise HTTPException(status_code=400, detail="路径非法")
    if not os.path.exists(full_path):
        raise HTTPException(status_code=404, detail="图片不存在")
    return FileResponse(full_path)
