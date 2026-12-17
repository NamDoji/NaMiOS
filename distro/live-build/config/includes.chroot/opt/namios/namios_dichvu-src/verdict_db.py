"""Compat Verdict DB — NGUỒN SỰ THẬT DUY NHẤT máy-đọc-được cho tương thích
app Windows trên NaMiOS (docs/roadmap/LEVEL-UP/03-WINE-ACCOUNTING.md §5, P0).

Ba "mặt tiền" — nRun (chạy app), nServices (Cổng Dịch vụ + Ký số), nAssistant
(hỏi-đáp) — PHẢI nói CÙNG một sự thật về từng app. Hôm nay mỗi mặt tiền có từ
vựng trạng thái riêng (support-label 6 nhãn / route 7 tuyến / verdict 3 mức /
realistic_status 4 mức, xem §5.1). Module này hợp nhất bằng:

1. Một bảng DẪN-XUẤT MỘT CHIỀU (``derive()`` theo §5.3): từ ``route`` +
   ``verdict`` (hai trường gốc do người khảo sát nhập) suy ra ``support_label``
   (cho tài liệu/nRun) và ``realistic_status`` (cho nServices). KHÔNG mặt tiền
   nào được tự nhập hai nhãn dẫn-xuất này lệch với bảng → không thể nói lệch.
2. Một bộ KIỂM TRUNG THỰC (``validate_entry()`` theo §5.4): ``ready`` chỉ hợp lệ
   khi ``verified_on_host == "real-hardware"`` + có ``qa_independent`` thật; mọi
   thứ khác tụt về ``partial``/``blocked``. Hôm nay mọi entry ``verified_on_host
   == "NO"`` → KHÔNG entry nào được phép ``ready`` (fail-safe chống bịa).

Module THUẦN Python (không PySide6, không mạng, không exec) — test được không
cần GUI, cùng quy ước ``namios_dichvu.catalog``/``namios_dichvu.envcheck``.

VỊ TRÍ DB: ``<repo>/catalog/compat/verdicts/*.json`` + ``index.json`` (một thư
mục con dưới ``catalog/compat`` — KHÔNG đặt thẳng trong ``catalog/compat/`` như
bản nháp §5.2 ghi, vì thư mục đó đã thuộc loader COMP-050
(``src/namios_cli/compat_catalog_loader.py``) + test ``tests/unit/compat/
test_schema.py``, cả hai ``glob("*.json")`` KHÔNG đệ quy và TỪ CHỐI mọi file
không theo schema "workflow" của chúng; đặt file verdict thẳng vào đó sẽ phá
build+test của owner khác. Thư mục con ``verdicts/`` nằm NGOÀI glob không-đệ-quy
đó → an toàn, vẫn trong phạm vi ``catalog/compat/*``. Xem docs/wine/VERDICT-DB.md).

FAIL-SAFE: DB vắng/hỏng → trả DB RỖNG kèm ``load_error_vi`` (app không crash),
cùng nguyên tắc ``catalog.load_catalog``."""

from __future__ import annotations

import json
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

__all__ = [
    "ROUTES",
    "VERDICTS",
    "SUPPORT_LABELS",
    "REALISTIC_STATUSES",
    "VERIFIED_ON_HOST_VALUES",
    "WINE_ROUTES",
    "DerivationError",
    "derive",
    "VerdictEntry",
    "VerdictDb",
    "validate_entry",
    "load_verdict_db",
    "default_verdicts_dir",
]

#: 7 tuyến (COMPAT-ROUTING.md + compat-assessor; LEVEL-UP §5.1).
ROUTES: tuple[str, ...] = (
    "native",
    "web",
    "dotnet-native",
    "mono",
    "wine",
    "wine+dotnet-framework",
    "blocked",
)

#: Tuyến đi qua lớp Wine/Mono — ``verdict`` mới có ý nghĩa phân mức ở đây.
WINE_ROUTES: frozenset[str] = frozenset({"mono", "wine", "wine+dotnet-framework"})

#: verdict gốc. ``n/a`` dành cho tuyến ``native``/``web`` (không có "câu hỏi
#: Wine" nào để trả lời) — KHÁC ``blocked``. ``ready`` chỉ hợp lệ khi đủ bằng
#: chứng (§5.4); hôm nay không entry nào đạt.
VERDICTS: tuple[str, ...] = ("ready", "partial", "blocked", "n/a")

#: 6 support-label (WINE-COMPAT-MATRIX.md §1.1) — DẪN-XUẤT, không nhập tay.
SUPPORT_LABELS: tuple[str, ...] = (
    "works-native",
    "wine-good",
    "wine-partial",
    "wine-broken",
    "web-route",
    "blocked",
)

#: 4 realistic_status (nServices catalog.py ép ``blocked`` nếu lạ) — DẪN-XUẤT.
REALISTIC_STATUSES: tuple[str, ...] = (
    "works-web",
    "works-native",
    "wine-candidate",
    "blocked",
)

VERIFIED_ON_HOST_VALUES: tuple[str, ...] = ("NO", "QEMU-only", "real-hardware")


class DerivationError(ValueError):
    """Cặp (route, verdict) không hợp lệ theo bảng dẫn-xuất §5.3."""


def derive(route: str, verdict: str) -> tuple[str, str]:
    """Bảng DẪN-XUẤT MỘT CHIỀU (§5.3): ``(route, verdict)`` →
    ``(support_label, realistic_status)``. Đây là HÀM THUẦN, deterministic —
    nguồn duy nhất sinh hai nhãn mặt tiền. Cặp không nằm trong bảng → raise
    (KHÔNG đoán một nhãn "tốt" cho tổ hợp lạ).

    | route                                   | verdict         | support_label | realistic_status |
    | native                                  | n/a             | works-native  | works-native     |
    | web                                     | n/a             | web-route     | works-web        |
    | dotnet-native                           | partial/ready   | works-native  | works-native     |
    | mono/wine/wine+dotnet-framework         | partial         | wine-partial  | wine-candidate   |
    | mono/wine/wine+dotnet-framework         | ready           | wine-good     | wine-candidate   |
    | mono/wine/wine+dotnet-framework         | blocked         | wine-broken   | blocked          |
    | blocked                                 | blocked         | blocked       | blocked          |
    """

    if route == "native":
        if verdict != "n/a":
            raise DerivationError("route=native yêu cầu verdict='n/a'")
        return ("works-native", "works-native")
    if route == "web":
        if verdict != "n/a":
            raise DerivationError("route=web yêu cầu verdict='n/a'")
        return ("web-route", "works-web")
    if route == "dotnet-native":
        if verdict not in ("partial", "ready"):
            raise DerivationError("route=dotnet-native yêu cầu verdict partial/ready")
        return ("works-native", "works-native")
    if route in WINE_ROUTES:
        if verdict == "partial":
            return ("wine-partial", "wine-candidate")
        if verdict == "ready":
            return ("wine-good", "wine-candidate")
        if verdict == "blocked":
            return ("wine-broken", "blocked")
        raise DerivationError(f"route={route} yêu cầu verdict partial/ready/blocked")
    if route == "blocked":
        if verdict != "blocked":
            raise DerivationError("route=blocked yêu cầu verdict='blocked'")
        return ("blocked", "blocked")
    raise DerivationError(f"route không hợp lệ: {route!r}")


def _ready_is_honest(verified_on_host: str, qa_independent: str | None) -> bool:
    """§5.4(a)+(d): ``ready`` chỉ khi đã verify trên phần cứng thật VÀ có QA
    độc lập ký. Thiếu một trong hai → KHÔNG được ``ready``."""

    qa = (qa_independent or "").strip().upper()
    return verified_on_host == "real-hardware" and qa not in ("", "NO")


@dataclass(frozen=True)
class VerdictEntry:
    app_id: str
    app: str
    category: str
    route: str
    verdict: str
    support_label: str
    realistic_status: str
    verified_on_host: str
    qa_independent: str
    blockers: tuple[str, ...]
    notes_vi: str
    version: str | None = None
    recipe_ref: str | None = None
    raw: dict[str, Any] = field(default_factory=dict, repr=False, compare=False)


@dataclass(frozen=True)
class VerdictDb:
    schema_version: str
    generated_at: str | None
    entries: tuple[VerdictEntry, ...]
    load_error_vi: str | None = None

    def by_app_id(self, app_id: str) -> VerdictEntry | None:
        for e in self.entries:
            if e.app_id == app_id:
                return e
        return None

    def realistic_status_for(self, app_id: str) -> str | None:
        """Giá trị nServices NÊN hiển thị cho ``app_id`` (nếu có trong DB) —
        LUÔN là trường dẫn-xuất, không bao giờ do nServices tự đoán → chống
        nói-lệch (§5.5)."""

        entry = self.by_app_id(app_id)
        return entry.realistic_status if entry is not None else None


def validate_entry(raw: dict[str, Any], *, require_schema_version: bool = True) -> list[str]:
    """Kiểm một entry verdict THÔ → danh sách lỗi (rỗng = hợp lệ). Thực thi
    enum + bảng dẫn-xuất §5.3 + quy tắc trung thực §5.4. KHÔNG raise (caller
    gom lỗi để báo một lượt).

    ``require_schema_version``: file verdict lẻ PHẢI có ``schema_version`` cấp
    file; các entry rollup trong ``index.json`` KHÔNG mang trường đó (nó nằm ở
    cấp index) → gọi với ``False`` khi kiểm rollup."""

    errors: list[str] = []

    def require_str(key: str) -> str:
        value = raw.get(key)
        if not isinstance(value, str) or not value.strip():
            errors.append(f"thiếu/không phải chuỗi: {key}")
            return ""
        return value

    app_id = require_str("app_id")
    require_str("app")
    require_str("category")
    route = require_str("route")
    verdict = raw.get("verdict")
    verified = raw.get("verified_on_host")

    if require_schema_version and raw.get("schema_version") != "1.0":
        errors.append("schema_version phải '1.0'")
    if route and route not in ROUTES:
        errors.append(f"route lạ: {route!r}")
    if verdict not in VERDICTS:
        errors.append(f"verdict lạ: {verdict!r}")
    if verified not in VERIFIED_ON_HOST_VALUES:
        errors.append(f"verified_on_host lạ: {verified!r}")

    qa_independent = raw.get("qa_independent")
    if not isinstance(qa_independent, str) or not qa_independent.strip():
        errors.append("thiếu qa_independent")
        qa_independent = "NO"

    # Trung thực §5.4: 'ready' chỉ khi đủ bằng chứng real-hardware + QA độc lập.
    if verdict == "ready" and isinstance(verified, str) and not _ready_is_honest(verified, qa_independent):
        errors.append(
            "verdict='ready' nhưng chưa đủ bằng chứng (cần verified_on_host="
            "'real-hardware' + qa_independent thật) — §5.4"
        )

    # Bảng dẫn-xuất §5.3: support_label + realistic_status phải KHỚP derive().
    if route in ROUTES and verdict in VERDICTS:
        try:
            exp_support, exp_real = derive(route, str(verdict))
        except DerivationError as exc:
            errors.append(f"cặp (route={route}, verdict={verdict}) không hợp lệ: {exc}")
        else:
            if raw.get("support_label") != exp_support:
                errors.append(
                    f"support_label={raw.get('support_label')!r} ≠ dẫn-xuất {exp_support!r}"
                )
            if raw.get("realistic_status") != exp_real:
                errors.append(
                    f"realistic_status={raw.get('realistic_status')!r} ≠ dẫn-xuất {exp_real!r}"
                )
            if raw.get("realistic_status") not in REALISTIC_STATUSES:
                errors.append("realistic_status ngoài enum 4 giá trị nServices")

    if app_id and not isinstance(raw.get("blockers"), list):
        errors.append("blockers phải là mảng")

    return errors


def _coerce_entry(raw: dict[str, Any]) -> VerdictEntry:
    return VerdictEntry(
        app_id=str(raw.get("app_id", "")),
        app=str(raw.get("app", "")),
        category=str(raw.get("category", "")),
        route=str(raw.get("route", "")),
        verdict=str(raw.get("verdict", "")),
        support_label=str(raw.get("support_label", "")),
        realistic_status=str(raw.get("realistic_status", "")),
        verified_on_host=str(raw.get("verified_on_host", "")),
        qa_independent=str(raw.get("qa_independent", "")),
        blockers=tuple(b for b in raw.get("blockers", []) if isinstance(b, str)),
        notes_vi=str(raw.get("notes_vi", "")),
        version=raw.get("version") if isinstance(raw.get("version"), str) else None,
        recipe_ref=raw.get("recipe_ref") if isinstance(raw.get("recipe_ref"), str) else None,
        raw=raw,
    )


def default_verdicts_dir() -> Path:
    """Vị trí DB khi chạy TRONG cây repo (dev/test): đi NGƯỢC lên từ file này
    tìm thư mục cha đầu tiên có ``catalog/compat/verdicts`` (bền với độ sâu
    đường dẫn — file này nằm sâu trong ``distro/.../namios_dichvu-src``). TRONG
    ẢNH NaMiOS thư mục đó KHÔNG tồn tại (catalog/ chưa đóng gói vào ảnh — việc
    đóng gói là P2); khi đó ``load_verdict_db`` trả DB rỗng fail-safe, KHÔNG
    crash."""

    here = Path(__file__).resolve()
    for parent in here.parents:
        candidate = parent / "catalog" / "compat" / "verdicts"
        if candidate.is_dir():
            return candidate
    # Không tìm thấy (vd chạy trong ảnh) — trả đường dẫn quy ước để load_verdict_db
    # báo load_error_vi rõ ràng, không raise.
    return here.parent / "catalog" / "compat" / "verdicts"


def _empty_db(error_vi: str) -> VerdictDb:
    return VerdictDb(schema_version="unknown", generated_at=None, entries=(), load_error_vi=error_vi)


def load_verdict_db(verdicts_dir: Path | None = None) -> VerdictDb:
    """Nạp ``index.json`` + xác thực. Fail-safe: thư mục/chỉ mục vắng/hỏng →
    DB rỗng kèm ``load_error_vi``. Mỗi entry trong index được kiểm qua
    ``validate_entry`` — entry hỏng KHÔNG bị bỏ lặng mà ghi vào
    ``load_error_vi`` (cùng tinh thần "hỏng dữ liệu cài sẵn = báo rõ")."""

    base = verdicts_dir if verdicts_dir is not None else default_verdicts_dir()
    index_path = base / "index.json"
    try:
        raw_text = index_path.read_text(encoding="utf-8")
    except OSError:
        return _empty_db(
            "Chưa có chỉ mục verdict (catalog/compat/verdicts/index.json) — DB tương thích "
            "rỗng. Trong ảnh NaMiOS, dữ liệu này có thể chưa được đóng gói (bước P2)."
        )
    try:
        data = json.loads(raw_text)
    except json.JSONDecodeError:
        return _empty_db("index.json verdict bị lỗi định dạng JSON.")

    if not isinstance(data, dict):
        return _empty_db("index.json verdict sai cấu trúc (không phải object).")

    apps_raw = data.get("apps")
    if not isinstance(apps_raw, list):
        return _empty_db("index.json verdict thiếu mảng 'apps'.")

    entries: list[VerdictEntry] = []
    problems: list[str] = []
    for item in apps_raw:
        if not isinstance(item, dict):
            problems.append("một phần tử 'apps' không phải object")
            continue
        errs = validate_entry(item, require_schema_version=False)
        if errs:
            problems.append(f"{item.get('app_id', '?')}: {'; '.join(errs)}")
            continue
        entries.append(_coerce_entry(item))

    return VerdictDb(
        schema_version=str(data.get("schema_version", "unknown")),
        generated_at=data.get("generated_at") if isinstance(data.get("generated_at"), str) else None,
        entries=tuple(entries),
        load_error_vi=("; ".join(problems) if problems else None),
    )
