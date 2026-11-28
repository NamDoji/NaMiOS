"""Giờ Hoàng đạo + Ngày Hoàng đạo/Hắc đạo theo lịch Can-Chi truyền thống —
lõi tính toán THUẦN PYTHON, KHÔNG phụ thuộc PySide6/GUI (test được không cần
desktop — xem ``tests/unit/lich/test_hoang_dao.py``).

**TRUNG THỰC — ĐỌC TRƯỚC KHI DÙNG:** đây là nội dung VĂN HOÁ theo *quan niệm
dân gian / tử vi phương Đông*, **KHÔNG phải khoa học**. Module chỉ TRA BẢNG cổ
một cách tất định (không bói toán, không ngẫu nhiên) để người dùng tham khảo —
NaMiOS không khẳng định giờ/ngày hoàng đạo có hiệu lực thực tế. Chuỗi hằng số
``HOANG_DAO_DISCLAIMER`` phải được HIỂN THỊ kèm mọi kết quả (UI đã làm vậy).

**Nguồn bảng tra (BẮT BUỘC ghi rõ — chuẩn chính xác là tiêu chí nghiệm thu):**
hệ 12 sao "Thanh Long" (青龍) của *Ngọc Hạp Thông Thư* — bộ lịch pháp dân gian
cổ được dùng rộng rãi nhất trong lịch vạn niên Việt Nam. 12 sao xếp theo vòng
cố định, 6 sao TỐT (hoàng đạo) + 6 sao XẤU (hắc đạo):

    vị trí  tên sao        tốt?
    0       Thanh Long     ✔ hoàng đạo
    1       Minh Đường     ✔ hoàng đạo
    2       Thiên Hình     ✗ hắc đạo
    3       Chu Tước       ✗ hắc đạo
    4       Kim Quỹ        ✔ hoàng đạo
    5       Bảo Quang      ✔ hoàng đạo
    6       Bạch Hổ        ✗ hắc đạo
    7       Ngọc Đường     ✔ hoàng đạo
    8       Thiên Lao      ✗ hắc đạo
    9       Huyền Vũ       ✗ hắc đạo
    10      Tư Mệnh        ✔ hoàng đạo
    11      Câu Trần       ✗ hắc đạo

6 sao tốt = {Thanh Long, Minh Đường, Kim Quỹ, Bảo Quang, Ngọc Đường, Tư Mệnh}
— KHỚP đúng danh sách sao tốt mà bảng cổ nêu.

**Giờ Hoàng đạo (trong một ngày):** 12 giờ âm (mỗi giờ = 2 giờ dương, giờ Tý
= 23h–1h) được gán 12 sao theo vòng trên; sao Thanh Long bắt đầu ở một giờ tuỳ
CHI của NGÀY, theo CẶP chi (Tý-Ngọ, Sửu-Mùi, Dần-Thân, Mão-Dậu, Thìn-Tuất,
Tỵ-Hợi) — xem ``_HOUR_THANH_LONG_START``. 6 giờ rơi vào sao tốt là *giờ hoàng
đạo*. Ví dụ KHOÁ (đối chiếu lịch vạn niên phổ biến): ngày chi **Tý hoặc Ngọ** →
giờ hoàng đạo = {Tý, Sửu, Mão, Ngọ, Thân, Dậu}.

**Ngày Hoàng đạo/Hắc đạo (trong một tháng âm):** cùng vòng 12 sao, nhưng sao
Thanh Long bắt đầu ở một CHI-ngày tuỳ THÁNG ÂM lịch (tháng 1&7→Tý, 2&8→Dần,
3&9→Thìn, 4&10→Ngọ, 5&11→Thân, 6&12→Tuất — xem ``_DAY_THANH_LONG_START``);
ngày có sao tốt là *ngày hoàng đạo*. Ví dụ KHOÁ: tháng Giêng (âm) → ngày hoàng
đạo gồm các ngày chi {Tý, Sửu, Thìn, Tỵ, Mùi, Tuất}.

**Đã tự kiểm chứng (chạy thật, KHÔNG suy đoán — xem test):** cả 6 cặp chi của
bảng giờ + bảng ngày tháng Giêng khớp 100% với bảng tra lịch vạn niên công bố
rộng rãi; CHI của ngày lấy lại từ :func:`namios_lich.lunar.day_can_chi` (tái
dùng, KHÔNG viết lại thuật toán Can-Chi).

Fail-safe: mọi hàm chỉ TRA BẢNG số học thuần, không I/O, không raise với đầu
vào ngày hợp lệ.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date

from namios_lich.lunar import CHI, convert_solar_to_lunar, jd_from_date

#: Nhãn trung thực — PHẢI hiển thị kèm mọi kết quả giờ/ngày hoàng đạo.
HOANG_DAO_DISCLAIMER = (
    "Theo quan niệm dân gian / tử vi phương Đông — chỉ để tham khảo, "
    "KHÔNG phải khoa học."
)


@dataclass(frozen=True)
class Sao:
    """Một trong 12 sao của vòng "Thanh Long" (Ngọc Hạp Thông Thư)."""

    name_vi: str
    tot: bool  # True = sao tốt (hoàng đạo); False = sao xấu (hắc đạo)


#: Vòng 12 sao theo thứ tự cố định — index = số bước kể từ sao Thanh Long.
#: 6 sao tốt (vị trí 0,1,4,5,7,10) = {Thanh Long, Minh Đường, Kim Quỹ, Bảo
#: Quang, Ngọc Đường, Tư Mệnh}; 6 sao còn lại là hắc đạo. (Nguồn: docstring.)
TWELVE_STARS: tuple[Sao, ...] = (
    Sao("Thanh Long", True),
    Sao("Minh Đường", True),
    Sao("Thiên Hình", False),
    Sao("Chu Tước", False),
    Sao("Kim Quỹ", True),
    Sao("Bảo Quang", True),
    Sao("Bạch Hổ", False),
    Sao("Ngọc Đường", True),
    Sao("Thiên Lao", False),
    Sao("Huyền Vũ", False),
    Sao("Tư Mệnh", True),
    Sao("Câu Trần", False),
)

#: Giờ dương BẮT ĐẦU của mỗi giờ âm (index 0=Tý..11=Hợi). Mỗi giờ âm dài 2 giờ
#: dương; giờ Tý vắt qua nửa đêm (23h–1h) nên bắt đầu lúc 23.
HOUR_START: tuple[int, ...] = (23, 1, 3, 5, 7, 9, 11, 13, 15, 17, 19, 21)

#: Chỉ số GIỜ (0=Tý..11=Hợi) nơi đặt sao Thanh Long, theo CHI của NGÀY. Bảng cổ
#: dùng CẶP chi (chi và chi+6 dùng chung): Dần/Thân→Tý(0), Mão/Dậu→Dần(2),
#: Thìn/Tuất→Thìn(4), Tỵ/Hợi→Ngọ(6), Tý/Ngọ→Thân(8), Sửu/Mùi→Tuất(10).
#: (Dạng công thức tương đương: ``(2 * ((chi - 2) % 6)) % 12`` — bảng tường
#: minh để dễ soát đối chiếu lịch vạn niên.)
_HOUR_THANH_LONG_START: tuple[int, ...] = (
    8,  # 0  Tý   -> Thân
    10,  # 1  Sửu  -> Tuất
    0,  # 2  Dần  -> Tý
    2,  # 3  Mão  -> Dần
    4,  # 4  Thìn -> Thìn
    6,  # 5  Tỵ   -> Ngọ
    8,  # 6  Ngọ  -> Thân
    10,  # 7  Mùi  -> Tuất
    0,  # 8  Thân -> Tý
    2,  # 9  Dậu  -> Dần
    4,  # 10 Tuất -> Thìn
    6,  # 11 Hợi  -> Ngọ
)

#: Chỉ số CHI-NGÀY (0=Tý..11=Hợi) nơi đặt sao Thanh Long, theo THÁNG ÂM lịch
#: (1..12). Tháng 1&7→Tý(0), 2&8→Dần(2), 3&9→Thìn(4), 4&10→Ngọ(6), 5&11→Thân(8),
#: 6&12→Tuất(10). (Công thức tương đương: ``(2 * ((m - 1) % 6)) % 12``.)
_DAY_THANH_LONG_START: tuple[int, ...] = (
    0,  # tháng 1  -> Tý
    2,  # tháng 2  -> Dần
    4,  # tháng 3  -> Thìn
    6,  # tháng 4  -> Ngọ
    8,  # tháng 5  -> Thân
    10,  # tháng 6  -> Tuất
    0,  # tháng 7  -> Tý
    2,  # tháng 8  -> Dần
    4,  # tháng 9  -> Thìn
    6,  # tháng 10 -> Ngọ
    8,  # tháng 11 -> Thân
    10,  # tháng 12 -> Tuất
)


def day_chi_index(dd: int, mm: int, yy: int) -> int:
    """Chỉ số CHI (0=Tý..11=Hợi) của một NGÀY dương lịch.

    Dùng đúng công thức Can-Chi ngày của :mod:`namios_lich.lunar`
    (``(jd + 1) % 12``) — KHÔNG viết lại, chỉ lấy lại phần CHI để tra sao."""

    return (jd_from_date(dd, mm, yy) + 1) % 12


def _hour_star(day_chi: int, hour_index: int) -> Sao:
    """Sao rơi vào một GIỜ (``hour_index`` 0..11) của ngày có CHI ``day_chi``."""

    start = _HOUR_THANH_LONG_START[day_chi % 12]
    return TWELVE_STARS[(hour_index - start) % 12]


@dataclass(frozen=True)
class GioHoangDao:
    """Một giờ hoàng đạo (giờ tốt) trong ngày — kèm sao tốt + khung giờ dương."""

    chi: str  # tên chi giờ, ví dụ "Tý"
    sao: str  # tên sao tốt (Thanh Long/Minh Đường/...)
    gio_bat_dau: int  # giờ dương bắt đầu (0..23), ví dụ 23 cho giờ Tý
    gio_ket_thuc: int  # giờ dương kết thúc (0..23), ví dụ 1 cho giờ Tý

    @property
    def khung_gio(self) -> str:
        return f"{self.gio_bat_dau:02d}h–{self.gio_ket_thuc:02d}h"

    def format_vi(self) -> str:
        return f"{self.chi} ({self.khung_gio}) · {self.sao}"


def hoang_dao_hours(dd: int, mm: int, yy: int) -> list[GioHoangDao]:
    """6 giờ HOÀNG ĐẠO của một ngày dương lịch ``(dd, mm, yy)``.

    Trả danh sách đúng 6 phần tử theo THỨ TỰ giờ trong ngày (giờ Tý trước).
    Mỗi ngày luôn có đúng 6 giờ tốt (6/12 sao là sao tốt)."""

    ci = day_chi_index(dd, mm, yy)
    out: list[GioHoangDao] = []
    for h in range(12):
        sao = _hour_star(ci, h)
        if sao.tot:
            start = HOUR_START[h]
            out.append(
                GioHoangDao(
                    chi=CHI[h],
                    sao=sao.name_vi,
                    gio_bat_dau=start,
                    gio_ket_thuc=(start + 2) % 24,
                )
            )
    return out


def hoang_dao_hours_for_date(d: date) -> list[GioHoangDao]:
    """Tiện ích: 6 giờ hoàng đạo cho một ``datetime.date``."""

    return hoang_dao_hours(d.day, d.month, d.year)


@dataclass(frozen=True)
class NgayHoangDao:
    """Đánh giá một NGÀY là hoàng đạo (tốt) hay hắc đạo (xấu) theo sao trực ngày."""

    is_hoang_dao: bool
    sao: str  # tên sao trực ngày (một trong 12 sao)
    lunar_month: int  # tháng âm dùng để tra (1..12)
    day_chi: str  # tên chi của ngày

    @property
    def nhan_dinh(self) -> str:
        return "Ngày Hoàng đạo (tốt)" if self.is_hoang_dao else "Ngày Hắc đạo (xấu)"


def day_quality(dd: int, mm: int, yy: int, lunar_month: int) -> NgayHoangDao:
    """Ngày ``(dd, mm, yy)`` là hoàng đạo/hắc đạo, xét theo ``lunar_month`` (tháng
    ÂM lịch 1..12 mà ngày đó thuộc về) + CHI của ngày.

    ``lunar_month`` truyền tường minh (caller tự lấy từ
    :func:`namios_lich.lunar.convert_solar_to_lunar`) để hàm thuần số học, dễ
    test độc lập — xem :func:`day_quality_for_date` cho biến thể tự tính."""

    ci = day_chi_index(dd, mm, yy)
    start = _DAY_THANH_LONG_START[(lunar_month - 1) % 12]
    sao = TWELVE_STARS[(ci - start) % 12]
    return NgayHoangDao(
        is_hoang_dao=sao.tot,
        sao=sao.name_vi,
        lunar_month=lunar_month,
        day_chi=CHI[ci],
    )


def day_quality_for_date(d: date) -> NgayHoangDao:
    """Tiện ích: tự lấy tháng âm của ``d`` rồi đánh giá hoàng đạo/hắc đạo."""

    _, lunar_month, _, _ = convert_solar_to_lunar(d.day, d.month, d.year)
    return day_quality(d.day, d.month, d.year, lunar_month)
