""""Tải não AI" — tải MỘT model GGUF (bộ não AI nội bộ) từ nguồn chính chủ
đã được pin, verify trước khi dùng. KHÔNG nhồi model vào ISO (giữ ISO ~2,8 GB,
giữ lời hứa "nhẹ") — model được tải MỘT LẦN theo yêu cầu người dùng.

TÁI DÙNG đúng khuôn an toàn của ``engine/installer.py::install_deb_from_url``
(cùng repo, đã kiểm chứng) — ``is_official_https_url`` được IMPORT lại
(domain-pin https://, khớp domain/subdomain, tái kiểm sau redirect), rồi THÊM
đúng những gì owner chốt cho não AI:

  1. **domain-pin** (https:// + domain chính chủ) — y như installer.
  2. **magic bytes GGUF** — mọi file GGUF hợp lệ bắt đầu bằng 4 byte ``GGUF``
     (0x47 47 55 46) rồi uint32 version; kiểm byte THẬT, KHÔNG tin đuôi tên/
     ``Content-Type`` server khai báo (song song ``installer._looks_like_deb``
     cho .deb).
  3. **sha256** — chốt cứng hash của bản quant đã duyệt (reproducible/SBOM,
     KHÔNG "latest"); tải về phải khớp từng byte.

FAIL-CLOSED theo THỨ TỰ: vi phạm rào NÀO -> dừng ngay, xoá tệp tạm, trả lỗi
TRUNG THỰC, KHÔNG BAO GIỜ thực thi/giải nén/chạy tệp đã tải. Nếu spec CHƯA
chốt sha256 (``sha256 is None``) -> TỪ CHỐI tải (không verify được integrity
thì không nhận) — đây là trạng thái hiện tại của các spec dưới đây: URL/nguồn
đã pin đúng repo chính chủ Apache-2.0, nhưng **sha256 PHẢI được chốt bằng file
Q4_K_M thật khi đóng gói** (xem roadmap §5 + ``docs/assumptions.md`` "không
dùng latest") — tới lúc đó downloader trung thực báo "chưa chốt bản phát hành".

AN TOÀN: KHÔNG ``curl|bash``, KHÔNG tự tải nền, KHÔNG thực thi. Đây CHỈ là tải
dữ liệu + verify; việc NẠP model là của ``llama-server`` (xem
``engine/local_backend.py``).

TODO (build-variant follow-up, KHÔNG làm trong đợt này): (a) chốt sha256 thật
cho mỗi quant + ghi vào SBOM; (b) tải/vendor luôn binary ``llama.cpp`` (MIT,
tarball CPU biên dịch sẵn) cùng cơ chế verify này; (c) bản ISO riêng "NaMiOS
AI edition" nhồi sẵn Qwen3-1.7B cho người không mạng — là MỘT pipeline build
RIÊNG, KHÔNG dựng trong đợt này."""

from __future__ import annotations

import hashlib
import os
import tempfile
import urllib.error
import urllib.request
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path

from namios_assistant.engine.installer import is_official_https_url
from namios_core.paths import cache_dir

__all__ = [
    "GGUF_MAGIC",
    "BrainSpec",
    "BrainResult",
    "available_brain_specs",
    "brain_spec_for_tier",
    "default_brain_dir",
    "download_brain",
    "installed_brain_path",
    "is_valid_sha256_hex",
    "looks_like_gguf",
    "resolved_brain_path",
    "sha256_file",
    "verify_gguf_file",
]

#: Magic mở đầu MỌI file GGUF (xem spec ggml-org/ggml GGUF): 4 byte ASCII
#: ``GGUF`` rồi phiên bản. Kiểm byte thật của file đã tải.
GGUF_MAGIC = b"GGUF"
_GGUF_MAGIC_READ_SIZE = 8

#: Giới hạn kích thước model được phép tải — chặn một mirror bị chiếm trả nội
#: dung khổng lồ (tràn đĩa/DoS). 8 GiB rộng hơn mọi quant mặc định (4B
#: Q4_K_M ~2,5 GB, kể cả 8B Q4_K_M ~5 GB vẫn dưới ngưỡng).
_BRAIN_MAX_DOWNLOAD_BYTES = 8 * 1024**3

_BRAIN_DOWNLOAD_TIMEOUT_SECONDS = 300.0
_BRAIN_DOWNLOAD_USER_AGENT = "NaMiOS-Assistant/1.0 (nAssistant Brain downloader; Tai nao AI)"
_BRAIN_DOWNLOAD_CHUNK_BYTES = 1024 * 1024
_SHA256_READ_CHUNK_BYTES = 1024 * 1024


@dataclass(frozen=True)
class BrainSpec:
    """Một bản phát hành model GGUF đã duyệt để tải. ``sha256`` ``None`` =
    CHƯA chốt bản phát hành (downloader TỪ CHỐI tải — xem docstring module).
    Mọi field là HẰNG trong mã (không do người dùng gõ) — đây là "catalog đã
    kiểm duyệt" của não AI, song song catalog app/driver của Concierge."""

    model_id: str
    label: str
    tier: str
    url: str
    verify_domain: str
    sha256: str | None
    size_bytes_approx: int
    license: str
    filename: str


@dataclass(frozen=True)
class BrainResult:
    """Kết quả một lần tải/verify não. ``success=False`` luôn kèm ``message``
    nêu RÕ rào nào trượt (domain/sha256/magic/mạng/đĩa) — không gộp thành
    "thất bại" mơ hồ (nguyên tắc no-fake của NaMiOS). ``path`` chỉ khác
    ``None`` khi thành công (file GGUF đã verify, sẵn sàng cho llama-server)."""

    success: bool
    message: str
    path: Path | None = None


#: Catalog não đã duyệt — chỉ model GIẤY PHÉP SẠCH để phân phối trong OS tự do
#: (Qwen3, Apache-2.0). URL trỏ repo GGUF chính chủ của Qwen trên
#: huggingface.co. ``sha256=None`` = CHỜ chốt bằng file thật khi đóng gói
#: (roadmap §2.1 ghi chú: repo chính thức 1.7B mới đăng Q8_0; số/hash Q4_K_M
#: cần xác nhận bằng file thật) — tới lúc đó downloader báo trung thực, KHÔNG
#: tải một bản chưa pin.
_BRAIN_SPECS: dict[str, BrainSpec] = {
    "qwen3-1.7b": BrainSpec(
        model_id="qwen3-1.7b",
        label="Qwen3-1.7B Q4_K_M",
        tier="T1",
        url="https://huggingface.co/Qwen/Qwen3-1.7B-GGUF/resolve/main/Qwen3-1.7B-Q4_K_M.gguf",
        verify_domain="huggingface.co",
        sha256=None,
        size_bytes_approx=int(1.4 * 1024**3),
        license="Apache-2.0",
        filename="Qwen3-1.7B-Q4_K_M.gguf",
    ),
    "qwen3-4b": BrainSpec(
        model_id="qwen3-4b",
        label="Qwen3-4B Q4_K_M",
        tier="T2",
        url="https://huggingface.co/Qwen/Qwen3-4B-GGUF/resolve/main/Qwen3-4B-Q4_K_M.gguf",
        verify_domain="huggingface.co",
        sha256=None,
        size_bytes_approx=int(2.5 * 1024**3),
        license="Apache-2.0",
        filename="Qwen3-4B-Q4_K_M.gguf",
    ),
}


def available_brain_specs() -> tuple[BrainSpec, ...]:
    """Mọi spec não đã duyệt (thứ tự tier tăng dần)."""

    return tuple(_BRAIN_SPECS[key] for key in ("qwen3-1.7b", "qwen3-4b"))


def brain_spec_for_tier(tier: str) -> BrainSpec | None:
    """Spec khuyến nghị cho một tier phần cứng (``engine/hardware.py``):
    T1 -> 1.7B, T2 -> 4B; T0/khác -> ``None`` (máy không đủ, không gợi ý tải)."""

    for spec in available_brain_specs():
        if spec.tier == tier:
            return spec
    return None


def default_brain_dir() -> Path:
    """``$XDG_CACHE_HOME/namios/brain/`` — nơi lưu model đã tải (cache, tải
    lại được; KHÔNG để trong config/state)."""

    return cache_dir() / "brain"


def resolved_brain_path(spec: BrainSpec, *, brain_dir: Path | None = None) -> Path:
    """Đường dẫn ĐÍCH của model sau khi tải+verify xong."""

    base = brain_dir if brain_dir is not None else default_brain_dir()
    return base / spec.filename


def installed_brain_path(spec: BrainSpec, *, brain_dir: Path | None = None) -> Path | None:
    """Trả path nếu model của ``spec`` ĐÃ tải & có magic GGUF hợp lệ trên máy,
    ngược lại ``None`` (chưa tải / file hỏng). KHÔNG kiểm lại sha256 ở đây (tốn
    I/O mỗi lần mở app) — sha256 đã verify lúc TẢI; magic là kiểm nhẹ phát hiện
    file cụt/hỏng."""

    path = resolved_brain_path(spec, brain_dir=brain_dir)
    if path.is_file() and looks_like_gguf(path):
        return path
    return None


def is_valid_sha256_hex(value: str | None) -> bool:
    """``True`` khi ``value`` là đúng 64 ký tự hex (một digest sha256 hợp lệ)."""

    if not value or len(value) != 64:
        return False
    try:
        int(value, 16)
    except ValueError:
        return False
    return True


def looks_like_gguf(path: Path) -> bool:
    """Đọc byte ĐẦU THẬT, xác nhận magic ``GGUF``. Lỗi I/O -> ``False`` (an
    toàn mặc định, KHÔNG raise)."""

    try:
        with path.open("rb") as handle:
            header = handle.read(_GGUF_MAGIC_READ_SIZE)
    except OSError:
        return False
    return header.startswith(GGUF_MAGIC)


def sha256_file(path: Path) -> str:
    """sha256 hex của nội dung file (đọc theo khối, không nạp hết vào RAM —
    model nhiều GB)."""

    digest = hashlib.sha256()
    with path.open("rb") as handle:
        while True:
            chunk = handle.read(_SHA256_READ_CHUNK_BYTES)
            if not chunk:
                break
            digest.update(chunk)
    return digest.hexdigest()


def verify_gguf_file(path: Path, *, expected_sha256: str | None) -> BrainResult:
    """Verify một file GGUF đã có trên đĩa: (1) magic GGUF; (2) sha256 khớp
    ``expected_sha256``. ``expected_sha256`` không hợp lệ -> TỪ CHỐI (không có
    gì để so thì không nhận). Trả ``BrainResult`` (success + path khi khớp)."""

    if not path.is_file():
        return BrainResult(success=False, message=f"Không thấy tệp model: {path}.")
    if not looks_like_gguf(path):
        return BrainResult(
            success=False,
            message=(
                "Tệp tải về KHÔNG phải model GGUF hợp lệ (sai magic bytes 'GGUF' "
                "mở đầu) — từ chối dùng."
            ),
        )
    if not is_valid_sha256_hex(expected_sha256):
        return BrainResult(
            success=False,
            message=(
                "Bản phát hành model này CHƯA được chốt sha256 (chưa thể xác minh "
                "toàn vẹn) — NaMi không nhận một bộ não chưa kiểm được. Hãy chờ bản "
                "phát hành đã pin sha256."
            ),
        )
    actual = sha256_file(path)
    assert expected_sha256 is not None
    if actual.lower() != expected_sha256.lower():
        return BrainResult(
            success=False,
            message=(
                "sha256 của tệp tải về KHÔNG khớp bản đã duyệt — tệp có thể hỏng "
                "hoặc bị tráo trên đường truyền. Đã từ chối (không khớp: "
                f"{actual[:12]}… ≠ {expected_sha256[:12]}…)."
            ),
        )
    return BrainResult(success=True, message="Model GGUF đã verify (magic + sha256).", path=path)


def _download_to_file(
    url: str,
    dest_file,  # IO[bytes] đang mở ghi nhị phân
    *,
    verify_domain: str,
    progress: Callable[[int, int | None], None] | None = None,
) -> BrainResult | None:
    """Tải ``url`` (ĐÃ qua ``is_official_https_url`` ở caller) vào ``dest_file``,
    tái kiểm domain SAU redirect (y khuôn ``installer._download_to_file``), giới
    hạn kích thước + timeout + User-Agent thật. Trả ``None`` nếu tải xong không
    lỗi; ``BrainResult(success=False)`` nếu bất kỳ bước nào trượt (KHÔNG raise)."""

    request = urllib.request.Request(url, headers={"User-Agent": _BRAIN_DOWNLOAD_USER_AGENT})
    try:
        with urllib.request.urlopen(  # noqa: S310 - scheme chỉ https do is_official_https_url chặn
            request, timeout=_BRAIN_DOWNLOAD_TIMEOUT_SECONDS
        ) as response:
            final_url = response.geturl()
            if not is_official_https_url(final_url, verify_domain):
                return BrainResult(
                    success=False,
                    message=(
                        "Đường dẫn chuyển hướng (redirect) sang domain KHÔNG khớp "
                        f"domain chính chủ đã duyệt ('{verify_domain}'): '{final_url}' "
                        "— từ chối tải tiếp."
                    ),
                )
            declared_total: int | None = None
            content_length = response.headers.get("Content-Length")
            if content_length is not None:
                try:
                    declared_total = int(content_length)
                except ValueError:
                    declared_total = None
                if declared_total is not None and declared_total > _BRAIN_MAX_DOWNLOAD_BYTES:
                    return BrainResult(
                        success=False,
                        message=(
                            f"Tệp khai báo {declared_total} byte, vượt giới hạn "
                            f"{_BRAIN_MAX_DOWNLOAD_BYTES} byte — từ chối tải."
                        ),
                    )
            written = 0
            if progress is not None:
                progress(0, declared_total)
            while True:
                chunk = response.read(_BRAIN_DOWNLOAD_CHUNK_BYTES)
                if not chunk:
                    break
                written += len(chunk)
                if written > _BRAIN_MAX_DOWNLOAD_BYTES:
                    return BrainResult(
                        success=False,
                        message=(
                            f"Tệp tải về vượt giới hạn {_BRAIN_MAX_DOWNLOAD_BYTES} "
                            "byte — đã huỷ tải."
                        ),
                    )
                dest_file.write(chunk)
                if progress is not None:
                    progress(written, declared_total)
    except urllib.error.HTTPError as exc:
        return BrainResult(
            success=False,
            message=f"Máy chủ '{verify_domain}' trả lỗi HTTP {exc.code} khi tải model.",
        )
    except urllib.error.URLError as exc:
        return BrainResult(success=False, message=f"Không tải được model: {exc.reason}")
    except OSError as exc:
        return BrainResult(success=False, message=f"Lỗi ghi tệp tạm khi tải model: {exc}")
    return None


def download_brain(
    spec: BrainSpec,
    *,
    brain_dir: Path | None = None,
    progress: Callable[[int, int | None], None] | None = None,
) -> BrainResult:
    """Tải + verify model của ``spec`` về ``brain_dir`` (mặc định
    ``default_brain_dir()``). FAIL-CLOSED theo thứ tự:

      0. spec PHẢI đã chốt sha256 hợp lệ — nếu chưa, TỪ CHỐI NGAY (không tải
         một bản không xác minh được; tránh tốn vài GB băng thông vô ích).
      1. ``is_official_https_url`` — chỉ https:// + domain chính chủ đã pin.
      2. Tải vào tệp tạm (``NamedTemporaryFile``, quyền 0600, tên ngẫu nhiên)
         trong CHÍNH thư mục đích (để rename là atomic, cùng filesystem),
         giới hạn kích thước + timeout + UA thật; redirect phải vẫn khớp domain.
      3. magic bytes GGUF + sha256 khớp (``verify_gguf_file``).
      4. CHỈ khi mọi rào pass: ``os.replace`` (atomic) tệp tạm -> đường dẫn
         đích. Không bao giờ để lại một file đích verify-trượt.

    Tệp tạm LUÔN bị xoá nếu KHÔNG được rename (``finally``)."""

    if not is_valid_sha256_hex(spec.sha256):
        return BrainResult(
            success=False,
            message=(
                f"Model '{spec.label}' CHƯA được chốt sha256 trong bản NaMi này — "
                "chưa thể tải an toàn (không xác minh được toàn vẹn). Đây là giới "
                "hạn đã biết: nguồn đã pin đúng repo chính chủ nhưng hash bản quant "
                "phải được chốt bằng file thật trước khi phát hành."
            ),
        )

    if not is_official_https_url(spec.url, spec.verify_domain):
        return BrainResult(
            success=False,
            message=(
                f"Đường dẫn '{spec.url}' KHÔNG phải https:// thuộc domain chính chủ "
                f"đã duyệt ('{spec.verify_domain}') — từ chối tải."
            ),
        )

    dest_dir = brain_dir if brain_dir is not None else default_brain_dir()
    try:
        dest_dir.mkdir(parents=True, exist_ok=True)
    except OSError as exc:
        return BrainResult(success=False, message=f"Không tạo được thư mục lưu não: {exc}")

    final_path = dest_dir / spec.filename
    tmp_file = tempfile.NamedTemporaryFile(
        prefix="namios-brain-", suffix=".gguf.part", dir=str(dest_dir), delete=False
    )
    tmp_path = Path(tmp_file.name)
    moved = False
    try:
        with tmp_file:
            download_error = _download_to_file(
                spec.url, tmp_file, verify_domain=spec.verify_domain, progress=progress
            )
        if download_error is not None:
            return download_error

        verified = verify_gguf_file(tmp_path, expected_sha256=spec.sha256)
        if not verified.success:
            return verified

        try:
            os.replace(tmp_path, final_path)
        except OSError as exc:
            return BrainResult(
                success=False, message=f"Không di chuyển được model đã verify vào chỗ: {exc}"
            )
        moved = True
        return BrainResult(
            success=True,
            message=f"Đã tải & verify não AI: {spec.label}.",
            path=final_path,
        )
    finally:
        if not moved:
            try:
                tmp_path.unlink(missing_ok=True)
            except OSError:
                pass
