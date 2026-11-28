# verified_on_host: NO — chỉ ĐỌC brand.json (fail-safe sang màu cứng); QSS
# render thật trên desktop CHƯA xác nhận trên build host.
"""Màu thương hiệu NaMiOS cho giao diện PySide6 của app Dọn dẹp (nClean).
Đọc trực tiếp ``usr/share/namios-branding/logo/brand.json`` (đã cài sẵn trong
ảnh qua hook branding) — KHÔNG sửa/ghi file đó, chỉ ĐỌC màu. Cùng khuôn
``namios_antoan.branding`` (tái dùng logic, KHÔNG tự chế cách đọc brand.json
thứ hai).

FAIL-SAFE: file thiếu/hỏng/đổi cấu trúc (vd chạy ngoài ảnh NaMiOS, môi trường
dev/test) -> dùng bộ màu dự phòng CỨNG — app KHÔNG BAO GIỜ crash vì thiếu file
thương hiệu."""

from __future__ import annotations

import json
from pathlib import Path

__all__ = ["BrandColors", "load_brand_colors", "build_stylesheet"]

_BRAND_JSON_PATH = Path("/usr/share/namios-branding/logo/brand.json")

#: Dự phòng CỨNG — bảng NaMiOS "Đông Sơn" (navy/gold/vermilion), giữ nguyên
#: TÊN KHOÁ của brand.json, khớp hằng số của ``namios_antoan.branding``.
_FALLBACK_COLORS: dict[str, str] = {
    "son": "#D64C3E",
    "canh_dark": "#D64C3E",
    "canh": "#D64C3E",
    "canh_light": "#D64C3E",
    "dai": "#D64C3E",
    "vang_tam": "#DEA93E",
    "vang_nuoc": "#DEA93E",
    "muc_dem": "#092D4F",
    "chu_muc": "#092D4F",
}

_REQUIRED_KEYS = frozenset(_FALLBACK_COLORS)

#: Màu trạng thái dọn dẹp (ngữ nghĩa riêng: xanh=đã sạch/không còn gì để dọn,
#: vàng=có dung lượng thu hồi được, xám=chưa quét/không dùng được). Cố định,
#: KHÔNG đọc từ brand.json vì đây là màu TRẠNG THÁI chức năng.
STATUS_OK = "#2E7D32"
STATUS_ATTENTION = "#B8860B"
STATUS_UNKNOWN = "#8A8A8A"


class BrandColors(dict[str, str]):
    """``dict[str, str]`` tên-màu -> mã hex, LUÔN có đủ ``_REQUIRED_KEYS``."""


def load_brand_colors(path: Path | None = None) -> BrandColors:
    brand_path = path if path is not None else _BRAND_JSON_PATH
    colors = dict(_FALLBACK_COLORS)
    try:
        raw = json.loads(brand_path.read_text(encoding="utf-8"))
        raw_colors = raw.get("colors") if isinstance(raw, dict) else None
        if isinstance(raw_colors, dict):
            for key, value in raw_colors.items():
                if isinstance(key, str) and isinstance(value, str) and value.startswith("#"):
                    colors[key] = value
    except (OSError, json.JSONDecodeError, AttributeError):
        pass  # noqa: S110 - fail-safe tuyệt đối, xem docstring module
    return BrandColors(colors)


def build_stylesheet(colors: BrandColors | None = None) -> str:
    """QSS brand-styled cho cửa sổ Dọn dẹp — cùng bố cục thẻ/card của
    ``namios_antoan.branding.build_stylesheet`` (chỉ đổi objectName gốc sang
    ``DondepRoot``), dùng chung bảng màu thương hiệu."""

    c = colors if colors is not None else load_brand_colors()
    return f"""
    QMainWindow, QWidget#DondepRoot {{
        background-color: #F4F4F4;
    }}
    QFrame#Header {{
        background-color: {c['canh']};
        border-bottom: 2px solid {c['dai']};
    }}
    QLabel#HeaderTitle {{
        color: #FFFFFF;
        font-size: 16pt;
        font-weight: 600;
    }}
    QLabel#HeaderSubtitle {{
        color: #FDEAEA;
        font-size: 9pt;
    }}
    QScrollArea#CardScroll {{
        background-color: transparent;
        border: none;
    }}
    QWidget#CardScrollContent {{
        background-color: transparent;
    }}
    QFrame#StatusCard {{
        background-color: #FFFFFF;
        border: 1px solid #DDDDDD;
        border-radius: 16px;
    }}
    QLabel#CardTitle {{
        color: {c['chu_muc']};
        font-size: 12pt;
        font-weight: 600;
    }}
    QLabel#CardHeadline {{
        color: {c['chu_muc']};
        font-size: 10pt;
        font-weight: 600;
    }}
    QLabel#CardDetail {{
        color: #444444;
        font-size: 9pt;
    }}
    QPushButton {{
        background-color: #FFFFFF;
        border: 2px solid {c['canh']};
        color: {c['canh']};
        border-radius: 12px;
        padding: 5px 12px;
    }}
    QPushButton:hover {{
        background-color: #FBEAEA;
    }}
    QPushButton:focus {{
        border: 2px solid #8B6518;
    }}
    QPushButton:disabled {{
        border: 2px solid #CCCCCC;
        color: #AAAAAA;
    }}
    QPushButton#PrimaryButton {{
        background-color: {c['canh']};
        color: #FFFFFF;
        border: 2px solid transparent;
        border-radius: 12px;
        font-weight: 600;
    }}
    QPushButton#PrimaryButton:hover {{
        background-color: {c['canh_dark']};
    }}
    QPushButton#PrimaryButton:focus {{
        border: 2px solid #8B6518;
    }}
    QPushButton#PrimaryButton:disabled {{
        background-color: #E6E6E6;
        color: #AAAAAA;
    }}
    QPushButton#RefreshAllButton {{
        background-color: {c['muc_dem']};
        color: {c['vang_tam']};
        border: 2px solid transparent;
        border-radius: 12px;
        padding: 5px 12px;
        font-weight: 600;
    }}
    QPushButton#RefreshAllButton:focus {{
        border: 2px solid {c['vang_tam']};
    }}
    QLabel#FooterDisclaimer {{
        color: #555555;
        font-size: 8pt;
    }}
    """
