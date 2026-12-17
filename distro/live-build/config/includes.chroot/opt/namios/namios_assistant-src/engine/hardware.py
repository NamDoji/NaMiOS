"""Phân tầng PHẦN CỨNG cho "bộ não AI nội bộ" — đọc ``/proc/meminfo`` (RAM)
và số nhân CPU để quyết định máy này có đủ sức chạy một model GGUF local hay
không, và nếu có thì tier nào (model nào nên tải).

Bất biến (quyết định đã chốt của chủ dự án):
  - **RAM ≥ 8 GB** mới bật AI nội bộ theo MẶC ĐỊNH; dưới 8 GB ⇒ **chỉ KB**
    (model thường trú 4–8 GB mâu thuẫn slogan "NaMi nhẹ hơn Windows" trên máy
    yếu — xem ``docs/roadmap/LEVEL-UP/01-AI-LOCAL.md`` §8).
  - Tier model theo RAM: **1.7B Q4_K_M cho 8–12 GB**, **4B Q4_K_M cho 16 GB+**.

Hàm KHÔNG BAO GIỜ raise: ``/proc/meminfo`` không đọc được (vd chạy trên nền
không-Linux khi test) ⇒ coi RAM = ``None`` ⇒ tier T0 (an toàn, chỉ KB) thay
vì đoán liều một con số. Đây là module THUẦN đọc-thông-tin, không mạng,
không thực thi gì."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Literal

__all__ = [
    "HardwareInfo",
    "HardwareTier",
    "detect_hardware",
    "local_ai_supported",
    "probe_cpu_count",
    "probe_total_ram_bytes",
    "tier_for_ram",
]

HardwareTier = Literal["T0", "T1", "T2"]

_MEMINFO_PATH = Path("/proc/meminfo")

#: Ngưỡng bật AI nội bộ. Máy quảng cáo "8 GB" thường báo ``MemTotal`` thấp hơn
#: 8 GiB một chút (RAM dành riêng cho firmware/iGPU), nên dùng 7.5 GiB làm
#: "ngưỡng lớp-8GB" để không loại nhầm một máy 8 GB thật — xem roadmap §4.5.
_MIN_LOCAL_RAM_BYTES = int(7.5 * 1024**3)

#: Ngưỡng lên model 4B ("lớp-16GB"): 15 GiB, cùng lý do dung sai như trên.
_TIER_4B_RAM_BYTES = int(15.0 * 1024**3)

#: Nhãn model mỗi tier — chuỗi HIỂN THỊ thuần (không phải id file tải); việc
#: ánh xạ nhãn -> spec tải (URL/sha256) nằm ở ``engine/brain_download.py``.
_TIER_MODEL_LABELS: dict[HardwareTier, str | None] = {
    "T0": None,
    "T1": "Qwen3-1.7B Q4_K_M",
    "T2": "Qwen3-4B Q4_K_M",
}


@dataclass(frozen=True)
class HardwareInfo:
    """Ảnh chụp phần cứng liên quan tới quyết định chạy AI nội bộ.

    ``total_ram_bytes`` ``None`` = không đọc được ``/proc/meminfo`` (coi như
    không đủ điều kiện — tier T0). ``recommended_model_label`` ``None`` ở T0
    (không model nào được khuyến nghị — chỉ KB)."""

    total_ram_bytes: int | None
    cpu_count: int
    tier: HardwareTier
    recommended_model_label: str | None

    @property
    def supports_local_ai(self) -> bool:
        return self.tier != "T0"


def probe_total_ram_bytes() -> int | None:
    """Đọc ``MemTotal`` (kB) từ ``/proc/meminfo`` -> byte. Trả ``None`` khi
    không đọc được/không đúng định dạng (KHÔNG raise, KHÔNG đoán)."""

    try:
        text = _MEMINFO_PATH.read_text(encoding="utf-8", errors="replace")
    except OSError:
        return None
    for line in text.splitlines():
        if not line.startswith("MemTotal:"):
            continue
        parts = line.split()
        # Dạng chuẩn: "MemTotal:   16318464 kB"
        if len(parts) >= 2:
            try:
                kib = int(parts[1])
            except ValueError:
                return None
            return kib * 1024
    return None


def probe_cpu_count() -> int:
    """Số nhân CPU khả dụng (tối thiểu 1). Dùng ``os.cpu_count`` qua
    ``os.sched_getaffinity`` nếu có (tôn trọng cpuset/cgroup giới hạn)."""

    import os

    try:
        return max(1, len(os.sched_getaffinity(0)))  # type: ignore[attr-defined]
    except (AttributeError, OSError):
        return max(1, os.cpu_count() or 1)


def tier_for_ram(total_ram_bytes: int | None) -> HardwareTier:
    """Ánh xạ RAM -> tier THUẦN (test được không cần máy thật):
    ``None``/<7.5 GiB -> T0; 7.5–<15 GiB -> T1 (1.7B); ≥15 GiB -> T2 (4B)."""

    if total_ram_bytes is None or total_ram_bytes < _MIN_LOCAL_RAM_BYTES:
        return "T0"
    if total_ram_bytes < _TIER_4B_RAM_BYTES:
        return "T1"
    return "T2"


def detect_hardware() -> HardwareInfo:
    """Ảnh chụp phần cứng hiện tại (RAM + CPU + tier + model khuyến nghị)."""

    ram = probe_total_ram_bytes()
    tier = tier_for_ram(ram)
    return HardwareInfo(
        total_ram_bytes=ram,
        cpu_count=probe_cpu_count(),
        tier=tier,
        recommended_model_label=_TIER_MODEL_LABELS[tier],
    )


def local_ai_supported(info: HardwareInfo | None = None) -> bool:
    """``True`` khi máy đủ RAM để bật AI nội bộ theo mặc định (tier ≠ T0).
    ``info=None`` -> tự dò phần cứng hiện tại."""

    resolved = info if info is not None else detect_hardware()
    return resolved.supports_local_ai
