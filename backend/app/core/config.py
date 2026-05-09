from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    app_name: str = "新能源挤压机裸铝扁线视觉检测系统"
    api_prefix: str = "/api/v1"
    database_url: str = "postgresql+psycopg2://postgres:postgres@db:5432/visiondb"
    image_root: str = "/app/data/images"
    defect_area_threshold: int = 80
    mm_per_pixel_default: float = 0.1
    width_min_mm: float = 3.0
    width_max_mm: float = 20.0
    height_min_mm: float = 0.5
    height_max_mm: float = 5.0

    model_config = SettingsConfigDict(env_file=".env", extra="ignore")


settings = Settings()
