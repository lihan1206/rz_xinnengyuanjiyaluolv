from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field


class InspectionRecordOut(BaseModel):
    id: int
    source: str
    image_url: str
    annotated_image_url: str
    defect_type: str
    defect_level: str
    defect_count: int
    width_mm: float
    height_mm: float
    is_pass: bool
    alarm_message: str
    notes: str
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


class InspectionListOut(BaseModel):
    total: int
    page: int
    page_size: int
    items: list[InspectionRecordOut]


class InspectionStatsOut(BaseModel):
    total_count: int
    pass_count: int
    fail_count: int
    defect_rate: float


class UploadInspectIn(BaseModel):
    mm_per_pixel: float = Field(default=0.1, gt=0)


class LoginIn(BaseModel):
    username: str = Field(min_length=3, max_length=64)
    password: str = Field(min_length=6, max_length=128)


class LoginOut(BaseModel):
    token: str
    username: str
    display_name: str


class UserOut(BaseModel):
    id: int
    username: str
    display_name: str
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


class UserCreateIn(BaseModel):
    username: str = Field(min_length=3, max_length=64)
    password: str = Field(min_length=6, max_length=128)
    display_name: str = Field(min_length=2, max_length=128)


class UserUpdateIn(BaseModel):
    display_name: str = Field(min_length=2, max_length=128)
    password: str | None = Field(default=None, min_length=6, max_length=128)


class AlarmOut(BaseModel):
    id: int
    defect_type: str
    defect_level: str
    alarm_message: str
    created_at: datetime


class DailyReportItemOut(BaseModel):
    day: str
    total_count: int
    pass_count: int
    fail_count: int
    defect_rate: float


class SystemConfigOut(BaseModel):
    width_min_mm: float
    width_max_mm: float
    height_min_mm: float
    height_max_mm: float
    defect_area_threshold: int
    mm_per_pixel_default: float
