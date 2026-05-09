import logging
import os
import secrets
from datetime import datetime

import cv2
from fastapi import APIRouter, Depends, File, HTTPException, Query, UploadFile
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.config import settings
from app.db.models import InspectionRecord, SystemUser
from app.db.session import get_db
from app.schemas import (
    AlarmOut,
    DailyReportItemOut,
    InspectionListOut,
    InspectionRecordOut,
    InspectionStatsOut,
    LoginIn,
    LoginOut,
    SystemConfigOut,
    UserCreateIn,
    UserOut,
    UserUpdateIn,
)
from app.services.image_processing import process_image

router = APIRouter()
logger = logging.getLogger(__name__)


def _to_url(path: str) -> str:
    if not path:
        return ""
    relative = os.path.relpath(path, settings.image_root).replace("\\", "/")
    return f"/api/v1/images/{relative}"


def _map_record(record: InspectionRecord) -> InspectionRecordOut:
    return InspectionRecordOut(
        id=record.id,
        source=record.source,
        image_url=_to_url(record.image_path),
        annotated_image_url=_to_url(record.annotated_image_path),
        defect_type=record.defect_type,
        defect_level=record.defect_level,
        defect_count=record.defect_count,
        width_mm=record.width_mm,
        height_mm=record.height_mm,
        is_pass=record.is_pass,
        alarm_message=record.alarm_message,
        notes=record.notes,
        created_at=record.created_at,
    )


@router.post("/auth/login", response_model=LoginOut)
def login(payload: LoginIn, db: Session = Depends(get_db)):
    user = db.scalar(select(SystemUser).where(SystemUser.username == payload.username))
    if user is None or user.password != payload.password:
        raise HTTPException(status_code=401, detail="用户名或密码错误")
    token = secrets.token_hex(24)
    return LoginOut(token=token, username=user.username, display_name=user.display_name)


@router.post("/inspect/upload", response_model=InspectionRecordOut)
async def inspect_upload(
    file: UploadFile = File(...),
    mm_per_pixel: float = Query(default=settings.mm_per_pixel_default, gt=0),
    db: Session = Depends(get_db),
):
    if not file.content_type or not file.content_type.startswith("image/"):
        raise HTTPException(status_code=400, detail="仅支持图像文件")

    raw_bytes = await file.read()
    if len(raw_bytes) == 0:
        raise HTTPException(status_code=400, detail="上传文件为空")

    try:
        result = process_image(raw_bytes, mm_per_pixel=mm_per_pixel)
    except ValueError as exc:
        logger.warning("图像处理失败: %s", exc)
        raise HTTPException(status_code=400, detail=str(exc)) from exc

    record = InspectionRecord(
        source="上传",
        image_path=result.original_path,
        annotated_image_path=result.annotated_path,
        defect_type=result.defect_type,
        defect_level=result.defect_level,
        defect_count=result.defect_count,
        width_mm=result.width_mm,
        height_mm=result.height_mm,
        is_pass=result.is_pass,
        alarm_message=result.alarm_message,
        notes=result.notes,
    )
    db.add(record)
    db.commit()
    db.refresh(record)
    logger.info("上传检测完成: record_id=%s defect_count=%s", record.id, record.defect_count)
    return _map_record(record)


@router.post("/inspect/camera", response_model=InspectionRecordOut)
def inspect_camera(
    camera_index: int = Query(default=0, ge=0),
    mm_per_pixel: float = Query(default=settings.mm_per_pixel_default, gt=0),
    db: Session = Depends(get_db),
):
    cap = cv2.VideoCapture(camera_index)
    if not cap.isOpened():
        raise HTTPException(status_code=400, detail="无法打开相机，请检查设备连接")

    ok, frame = cap.read()
    cap.release()

    if not ok or frame is None:
        raise HTTPException(status_code=400, detail="相机采集失败，请重试")

    encode_ok, encoded = cv2.imencode(".jpg", frame)
    if not encode_ok:
        raise HTTPException(status_code=500, detail="相机图像编码失败")

    try:
        result = process_image(encoded.tobytes(), mm_per_pixel=mm_per_pixel)
    except ValueError as exc:
        logger.warning("相机检测失败: %s", exc)
        raise HTTPException(status_code=400, detail=str(exc)) from exc

    record = InspectionRecord(
        source="相机",
        image_path=result.original_path,
        annotated_image_path=result.annotated_path,
        defect_type=result.defect_type,
        defect_level=result.defect_level,
        defect_count=result.defect_count,
        width_mm=result.width_mm,
        height_mm=result.height_mm,
        is_pass=result.is_pass,
        alarm_message=result.alarm_message,
        notes=result.notes,
    )
    db.add(record)
    db.commit()
    db.refresh(record)
    logger.info("相机检测完成: record_id=%s defect_count=%s", record.id, record.defect_count)
    return _map_record(record)


@router.get("/inspections", response_model=InspectionListOut)
def list_inspections(
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=10, ge=1, le=100),
    start_time: datetime | None = Query(default=None),
    end_time: datetime | None = Query(default=None),
    db: Session = Depends(get_db),
):
    query = select(InspectionRecord)
    count_query = select(func.count(InspectionRecord.id))
    if start_time:
        query = query.where(InspectionRecord.created_at >= start_time)
        count_query = count_query.where(InspectionRecord.created_at >= start_time)
    if end_time:
        query = query.where(InspectionRecord.created_at <= end_time)
        count_query = count_query.where(InspectionRecord.created_at <= end_time)

    total = db.scalar(count_query) or 0
    rows = db.scalars(
        query.order_by(InspectionRecord.created_at.desc())
        .offset((page - 1) * page_size)
        .limit(page_size)
    ).all()

    return InspectionListOut(
        total=total,
        page=page,
        page_size=page_size,
        items=[_map_record(row) for row in rows],
    )


@router.get("/stats", response_model=InspectionStatsOut)
def get_stats(db: Session = Depends(get_db)):
    total = db.scalar(select(func.count(InspectionRecord.id))) or 0
    pass_count = db.scalar(select(func.count(InspectionRecord.id)).where(InspectionRecord.is_pass.is_(True))) or 0
    fail_count = total - pass_count
    defect_rate = round((fail_count / total) * 100, 2) if total > 0 else 0.0
    return InspectionStatsOut(
        total_count=total,
        pass_count=pass_count,
        fail_count=fail_count,
        defect_rate=defect_rate,
    )


@router.delete("/inspections/{record_id}")
def delete_inspection(record_id: int, db: Session = Depends(get_db)):
    record = db.get(InspectionRecord, record_id)
    if record is None:
        raise HTTPException(status_code=404, detail="记录不存在")

    for path in [record.image_path, record.annotated_image_path]:
        if path and os.path.exists(path):
            try:
                os.remove(path)
            except OSError:
                logger.warning("删除图片失败: %s", path)

    db.delete(record)
    db.commit()
    logger.info("检测记录删除成功: record_id=%s", record_id)
    return {"message": "删除成功"}


@router.get("/alarms/recent", response_model=list[AlarmOut])
def get_recent_alarms(limit: int = Query(default=20, ge=1, le=100), db: Session = Depends(get_db)):
    rows = db.scalars(
        select(InspectionRecord)
        .where(InspectionRecord.is_pass.is_(False))
        .order_by(InspectionRecord.created_at.desc())
        .limit(limit)
    ).all()
    return [
        AlarmOut(
            id=row.id,
            defect_type=row.defect_type,
            defect_level=row.defect_level,
            alarm_message=row.alarm_message,
            created_at=row.created_at,
        )
        for row in rows
    ]


@router.get("/reports/daily", response_model=list[DailyReportItemOut])
def get_daily_reports(days: int = Query(default=7, ge=1, le=30), db: Session = Depends(get_db)):
    day_expr = func.date(InspectionRecord.created_at)
    rows = db.execute(
        select(
            day_expr.label("day"),
            func.count(InspectionRecord.id).label("total_count"),
            func.count().filter(InspectionRecord.is_pass.is_(True)).label("pass_count"),
        )
        .group_by(day_expr)
        .order_by(day_expr.desc())
        .limit(days)
    ).all()

    report_items: list[DailyReportItemOut] = []
    for row in rows:
        total_count = int(row.total_count or 0)
        pass_count = int(row.pass_count or 0)
        fail_count = total_count - pass_count
        defect_rate = round((fail_count / total_count) * 100, 2) if total_count > 0 else 0.0
        report_items.append(
            DailyReportItemOut(
                day=str(row.day),
                total_count=total_count,
                pass_count=pass_count,
                fail_count=fail_count,
                defect_rate=defect_rate,
            )
        )

    return report_items


@router.get("/users", response_model=list[UserOut])
def list_users(db: Session = Depends(get_db)):
    users = db.scalars(select(SystemUser).order_by(SystemUser.created_at.asc())).all()
    return [UserOut.model_validate(user) for user in users]


@router.post("/users", response_model=UserOut)
def create_user(payload: UserCreateIn, db: Session = Depends(get_db)):
    exists = db.scalar(select(SystemUser).where(SystemUser.username == payload.username))
    if exists is not None:
        raise HTTPException(status_code=400, detail="用户名已存在，请更换")

    user = SystemUser(
        username=payload.username,
        password=payload.password,
        display_name=payload.display_name,
    )
    db.add(user)
    db.commit()
    db.refresh(user)
    logger.info("账号创建成功: user_id=%s username=%s", user.id, user.username)
    return UserOut.model_validate(user)


@router.put("/users/{user_id}", response_model=UserOut)
def update_user(user_id: int, payload: UserUpdateIn, db: Session = Depends(get_db)):
    user = db.get(SystemUser, user_id)
    if user is None:
        raise HTTPException(status_code=404, detail="用户不存在")

    user.display_name = payload.display_name
    if payload.password:
        user.password = payload.password

    db.commit()
    db.refresh(user)
    logger.info("账号更新成功: user_id=%s", user.id)
    return UserOut.model_validate(user)


@router.delete("/users/{user_id}")
def delete_user(user_id: int, db: Session = Depends(get_db)):
    user = db.get(SystemUser, user_id)
    if user is None:
        raise HTTPException(status_code=404, detail="用户不存在")

    total = db.scalar(select(func.count(SystemUser.id))) or 0
    if total <= 1:
        raise HTTPException(status_code=400, detail="系统至少需要保留一个账号")

    db.delete(user)
    db.commit()
    logger.info("账号删除成功: user_id=%s username=%s", user_id, user.username)
    return {"message": "删除成功"}


@router.get("/system/config", response_model=SystemConfigOut)
def get_system_config():
    return SystemConfigOut(
        width_min_mm=settings.width_min_mm,
        width_max_mm=settings.width_max_mm,
        height_min_mm=settings.height_min_mm,
        height_max_mm=settings.height_max_mm,
        defect_area_threshold=settings.defect_area_threshold,
        mm_per_pixel_default=settings.mm_per_pixel_default,
    )
