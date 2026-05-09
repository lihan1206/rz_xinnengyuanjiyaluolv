import os
import uuid
from dataclasses import dataclass
from datetime import datetime

import cv2
import numpy as np

from app.core.config import settings


@dataclass
class ProcessResult:
    original_path: str
    annotated_path: str
    defect_type: str
    defect_level: str
    defect_count: int
    width_mm: float
    height_mm: float
    is_pass: bool
    alarm_message: str
    notes: str


def _ensure_day_folder() -> str:
    day_dir = datetime.now().strftime("%Y%m%d")
    target = os.path.join(settings.image_root, day_dir)
    os.makedirs(target, exist_ok=True)
    return target


def _save_image(image: np.ndarray, suffix: str) -> str:
    folder = _ensure_day_folder()
    filename = f"{uuid.uuid4().hex}_{suffix}.jpg"
    filepath = os.path.join(folder, filename)
    success = cv2.imwrite(filepath, image)
    if not success:
        raise ValueError("图像写入失败")
    return filepath


def _read_image_bytes(raw_bytes: bytes) -> np.ndarray:
    array = np.frombuffer(raw_bytes, np.uint8)
    image = cv2.imdecode(array, cv2.IMREAD_COLOR)
    if image is None:
        raise ValueError("无法解析图像，请确认文件格式正确")
    return image


def _classify_defect(contour: np.ndarray) -> str:
    x, y, w, h = cv2.boundingRect(contour)
    ratio = max(w, h) / max(1, min(w, h))
    area = cv2.contourArea(contour)
    perimeter = cv2.arcLength(contour, True)
    circularity = 0.0 if perimeter == 0 else (4 * np.pi * area / (perimeter * perimeter))

    if ratio >= 4:
        return "划痕"
    if circularity >= 0.65:
        return "凹坑"
    return "裂纹"


def _find_wire_size_mm(gray: np.ndarray, mm_per_pixel: float) -> tuple[float, float]:
    _, binary = cv2.threshold(gray, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)
    contours, _ = cv2.findContours(binary, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    if not contours:
        return 0.0, 0.0

    largest = max(contours, key=cv2.contourArea)
    rect = cv2.minAreaRect(largest)
    w_px, h_px = rect[1]
    width_mm = max(w_px, h_px) * mm_per_pixel
    height_mm = min(w_px, h_px) * mm_per_pixel
    return round(width_mm, 3), round(height_mm, 3)


def process_image(raw_bytes: bytes, mm_per_pixel: float) -> ProcessResult:
    image = _read_image_bytes(raw_bytes)
    gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
    blur = cv2.GaussianBlur(gray, (5, 5), 0)
    normalized = cv2.equalizeHist(blur)

    _, defect_mask = cv2.threshold(normalized, 60, 255, cv2.THRESH_BINARY_INV)
    kernel = np.ones((3, 3), np.uint8)
    clean_mask = cv2.morphologyEx(defect_mask, cv2.MORPH_OPEN, kernel, iterations=1)

    contours, _ = cv2.findContours(clean_mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    valid_contours = [c for c in contours if cv2.contourArea(c) >= settings.defect_area_threshold]

    annotated = image.copy()
    defect_types: list[str] = []
    for contour in valid_contours:
        defect_name = _classify_defect(contour)
        defect_types.append(defect_name)
        x, y, w, h = cv2.boundingRect(contour)
        cv2.rectangle(annotated, (x, y), (x + w, y + h), (0, 0, 255), 2)
        cv2.putText(
            annotated,
            defect_name,
            (x, max(y - 8, 0)),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.6,
            (0, 165, 255),
            2,
            cv2.LINE_AA,
        )

    width_mm, height_mm = _find_wire_size_mm(normalized, mm_per_pixel)

    defect_count = len(valid_contours)
    defect_type = "、".join(sorted(set(defect_types))) if defect_types else "无缺陷"
    defect_level = "正常" if defect_count == 0 else ("严重" if defect_count >= 3 else "轻微")

    dimension_ok = (
        settings.width_min_mm <= width_mm <= settings.width_max_mm
        and settings.height_min_mm <= height_mm <= settings.height_max_mm
    )
    is_pass = defect_count == 0 and dimension_ok and width_mm > 0 and height_mm > 0

    if width_mm == 0 or height_mm == 0:
        alarm = "未识别到扁线主体，请检查光照或拍摄角度"
    elif is_pass:
        alarm = "检测通过"
    elif defect_count > 0:
        alarm = f"发现{defect_count}处缺陷，请复检"
    else:
        alarm = "尺寸超限，请调整挤压参数"

    notes = f"宽度 {width_mm} mm，高度 {height_mm} mm，缺陷数 {defect_count}"
    original_path = _save_image(image, "original")
    annotated_path = _save_image(annotated, "annotated")

    return ProcessResult(
        original_path=original_path,
        annotated_path=annotated_path,
        defect_type=defect_type,
        defect_level=defect_level,
        defect_count=defect_count,
        width_mm=width_mm,
        height_mm=height_mm,
        is_pass=is_pass,
        alarm_message=alarm,
        notes=notes,
    )
