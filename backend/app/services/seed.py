from datetime import datetime, timedelta

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db.models import InspectionRecord, SystemUser


def run_seed(db: Session) -> None:
    user_exists = db.scalar(select(SystemUser).limit(1))
    if user_exists is None:
        db.add(
            SystemUser(
                username="admin",
                password="123456",
                display_name="系统管理员",
            )
        )

    record_exists = db.scalar(select(InspectionRecord).limit(1))
    if record_exists is None:
        db.add_all(
            [
                InspectionRecord(
                    source="系统初始化",
                    image_path="",
                    annotated_image_path="",
                    defect_type="无缺陷",
                    defect_level="正常",
                    defect_count=0,
                    width_mm=10.2,
                    height_mm=1.8,
                    is_pass=True,
                    alarm_message="检测通过",
                    notes="系统初始化演示数据",
                    created_at=datetime.utcnow() - timedelta(hours=3),
                ),
                InspectionRecord(
                    source="系统初始化",
                    image_path="",
                    annotated_image_path="",
                    defect_type="划痕",
                    defect_level="轻微",
                    defect_count=1,
                    width_mm=10.1,
                    height_mm=1.9,
                    is_pass=False,
                    alarm_message="发现1处缺陷，请复检",
                    notes="系统初始化演示数据",
                    created_at=datetime.utcnow() - timedelta(hours=1),
                ),
            ]
        )
    db.commit()
