"""Test Giờ Hoàng đạo + Ngày Hoàng đạo/Hắc đạo (``namios_lich.hoang_dao``) —
thuần Python, không cần GUI.

Khoá các MỐC tra bảng cổ (Ngọc Hạp Thông Thư) đối chiếu lịch vạn niên công bố
rộng rãi: cả 6 cặp chi của bảng GIỜ + bảng NGÀY tháng Giêng. Đây là nội dung
văn hoá (quan niệm dân gian), chuẩn chính xác = khớp bảng tra cổ, nên test khoá
cứng từng ô để một thay đổi vô ý làm lệch bảng sẽ bị bắt ngay."""

from __future__ import annotations

import datetime
from datetime import date, timedelta

import pytest
from namios_lich.hoang_dao import (
    HOANG_DAO_DISCLAIMER,
    TWELVE_STARS,
    day_chi_index,
    day_quality,
    day_quality_for_date,
    hoang_dao_hours,
    hoang_dao_hours_for_date,
)

# 6 sao TỐT theo bảng cổ — phải đúng đủ 6, không thừa không thiếu.
SIX_GOOD_STARS = {"Thanh Long", "Minh Đường", "Kim Quỹ", "Bảo Quang", "Ngọc Đường", "Tư Mệnh"}

# Giờ hoàng đạo kỳ vọng theo CHI của NGÀY (bảng tra lịch vạn niên phổ biến).
# Mỗi CẶP chi (chi và chi+6) dùng CHUNG một bộ giờ.
EXPECTED_HOURS_BY_CHI = {
    "Tý": {"Tý", "Sửu", "Mão", "Ngọ", "Thân", "Dậu"},
    "Ngọ": {"Tý", "Sửu", "Mão", "Ngọ", "Thân", "Dậu"},
    "Sửu": {"Dần", "Mão", "Tỵ", "Thân", "Tuất", "Hợi"},
    "Mùi": {"Dần", "Mão", "Tỵ", "Thân", "Tuất", "Hợi"},
    "Dần": {"Tý", "Sửu", "Thìn", "Tỵ", "Mùi", "Tuất"},
    "Thân": {"Tý", "Sửu", "Thìn", "Tỵ", "Mùi", "Tuất"},
    "Mão": {"Tý", "Dần", "Mão", "Ngọ", "Mùi", "Dậu"},
    "Dậu": {"Tý", "Dần", "Mão", "Ngọ", "Mùi", "Dậu"},
    "Thìn": {"Dần", "Thìn", "Tỵ", "Thân", "Dậu", "Hợi"},
    "Tuất": {"Dần", "Thìn", "Tỵ", "Thân", "Dậu", "Hợi"},
    "Tỵ": {"Sửu", "Thìn", "Ngọ", "Mùi", "Tuất", "Hợi"},
    "Hợi": {"Sửu", "Thìn", "Ngọ", "Mùi", "Tuất", "Hợi"},
}

CHI_ORDER = ["Tý", "Sửu", "Dần", "Mão", "Thìn", "Tỵ", "Ngọ", "Mùi", "Thân", "Dậu", "Tuất", "Hợi"]


def _first_date_with_chi(chi_name: str, start: date = date(2026, 1, 1)) -> date:
    """Ngày dương đầu tiên (kể từ ``start``) có CHI-ngày = ``chi_name`` — chu kỳ
    Can-Chi ngày là 12 nên chắc chắn tìm thấy trong 12 ngày."""

    target = CHI_ORDER.index(chi_name)
    d = start
    for _ in range(12):
        if day_chi_index(d.day, d.month, d.year) == target:
            return d
        d += timedelta(days=1)
    raise AssertionError(f"Khong tim thay ngay chi {chi_name}")


def test_twelve_stars_six_good_six_bad() -> None:
    """Vòng 12 sao: đúng 6 tốt + 6 xấu, và 6 sao tốt khớp danh sách bảng cổ."""

    good = {s.name_vi for s in TWELVE_STARS if s.tot}
    bad = {s.name_vi for s in TWELVE_STARS if not s.tot}
    assert len(TWELVE_STARS) == 12
    assert good == SIX_GOOD_STARS
    assert len(bad) == 6
    # Vị trí 0,1,4,5,7,10 là sao tốt (thứ tự vòng cố định).
    assert [i for i, s in enumerate(TWELVE_STARS) if s.tot] == [0, 1, 4, 5, 7, 10]


@pytest.mark.parametrize("chi_name", CHI_ORDER)
def test_hoang_dao_hours_match_classic_table(chi_name: str) -> None:
    """Giờ hoàng đạo của mỗi CHI-ngày khớp đúng bảng tra cổ, đúng 6 giờ, và chỉ
    gồm các sao tốt."""

    d = _first_date_with_chi(chi_name)
    hours = hoang_dao_hours(d.day, d.month, d.year)

    assert len(hours) == 6
    assert {h.chi for h in hours} == EXPECTED_HOURS_BY_CHI[chi_name]
    assert all(h.sao in SIX_GOOD_STARS for h in hours)
    # Trả theo thứ tự giờ trong ngày (Tý trước Hợi).
    order = [CHI_ORDER.index(h.chi) for h in hours]
    assert order == sorted(order)


def test_hoang_dao_hour_time_ranges() -> None:
    """Khung giờ dương: giờ Tý vắt nửa đêm (23h–1h), giờ Ngọ = 11h–13h."""

    d = _first_date_with_chi("Tý")  # ngày chi Tý có giờ hoàng đạo Tý + Ngọ
    hours = {h.chi: h for h in hoang_dao_hours(d.day, d.month, d.year)}
    assert (hours["Tý"].gio_bat_dau, hours["Tý"].gio_ket_thuc) == (23, 1)
    assert hours["Tý"].khung_gio == "23h–01h"
    assert (hours["Ngọ"].gio_bat_dau, hours["Ngọ"].gio_ket_thuc) == (11, 13)


def test_hoang_dao_hours_locked_real_date() -> None:
    """MỐC KHOÁ: 02/01/2026 là ngày Bính Tý (chi Tý) → giờ hoàng đạo đúng bộ
    {Tý, Sửu, Mão, Ngọ, Thân, Dậu} (ví dụ nêu trong yêu cầu)."""

    hours = hoang_dao_hours_for_date(date(2026, 1, 2))
    assert {h.chi for h in hours} == {"Tý", "Sửu", "Mão", "Ngọ", "Thân", "Dậu"}


@pytest.mark.parametrize(
    "chi_name,expect_hoang_dao",
    [
        ("Tý", True),
        ("Sửu", True),
        ("Dần", False),
        ("Mão", False),
        ("Thìn", True),
        ("Tỵ", True),
        ("Ngọ", False),
        ("Mùi", True),
        ("Thân", False),
        ("Dậu", False),
        ("Tuất", True),
        ("Hợi", False),
    ],
)
def test_ngay_hoang_dao_thang_gieng(chi_name: str, expect_hoang_dao: bool) -> None:
    """Bảng NGÀY hoàng đạo tháng Giêng (âm): ngày hoàng đạo = các ngày chi
    {Tý, Sửu, Thìn, Tỵ, Mùi, Tuất}; còn lại là hắc đạo. (Lịch vạn niên.)"""

    d = _first_date_with_chi(chi_name)
    result = day_quality(d.day, d.month, d.year, lunar_month=1)
    assert result.is_hoang_dao is expect_hoang_dao
    assert result.day_chi == chi_name


def test_day_quality_locked_real_dates() -> None:
    """MỐC KHOÁ (tháng 11 âm): 02/01/2026 (Bính Tý) là Hoàng đạo (sao Kim Quỹ);
    04/01/2026 (Mậu Dần) là Hắc đạo (sao Bạch Hổ)."""

    good = day_quality_for_date(date(2026, 1, 2))
    assert good.is_hoang_dao is True
    assert good.sao == "Kim Quỹ"
    assert good.nhan_dinh == "Ngày Hoàng đạo (tốt)"

    bad = day_quality_for_date(date(2026, 1, 4))
    assert bad.is_hoang_dao is False
    assert bad.sao == "Bạch Hổ"
    assert bad.nhan_dinh == "Ngày Hắc đạo (xấu)"


def test_day_quality_leap_month_safe() -> None:
    """Tháng nhuận dùng cùng số tháng (1..12) → tra bảng không lỗi; tháng ngoài
    biên vẫn an toàn nhờ modulo."""

    d = date(2024, 6, 15)
    for m in (1, 12, 13, 0):
        res = day_quality(d.day, d.month, d.year, lunar_month=m)
        assert res.sao in {s.name_vi for s in TWELVE_STARS}


def test_disclaimer_is_honest() -> None:
    """Nhãn trung thực phải nêu rõ 'dân gian' và 'KHÔNG phải khoa học'."""

    assert "dân gian" in HOANG_DAO_DISCLAIMER
    assert "KHÔNG phải khoa học" in HOANG_DAO_DISCLAIMER


def test_every_day_has_exactly_six_good_hours() -> None:
    """Bất biến: MỌI ngày đều có đúng 6 giờ hoàng đạo (6/12 sao là sao tốt)."""

    d = date(2026, 1, 1)
    for _ in range(40):
        assert len(hoang_dao_hours(d.day, d.month, d.year)) == 6
        d += datetime.timedelta(days=1)
