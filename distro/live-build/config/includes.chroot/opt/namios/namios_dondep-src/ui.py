# verified_on_host: NO — UI PySide6 CHỈ chạy trên desktop session thật; môi
# trường build/dev headless không có PySide6 nên file này chưa chạy thật.
"""Cửa sổ app Dọn dẹp (nClean) PySide6 — CHỈ chạy trên desktop session thật,
KHÔNG chạy trong môi trường build/test headless (cùng ghi chú
``namios_antoan.ui``).

Mọi quyết định "ước lượng bao nhiêu"/"dọn cái gì" nằm ở
``namios_dondep.probes``/``namios_dondep.actions`` (Python thuần, test được
không cần GUI) — file này CHỈ lắp bốn "thẻ" (Thùng rác/Bộ nhớ đệm/Gói cài
apt/Nhật ký) + chạy probe/action trong ``QThread`` riêng (tránh treo giao
diện) + hiện hộp XÁC NHẬN nêu rõ "sẽ xoá gì" trước mỗi hành động dọn.

KHÔNG có logic xoá/quyết định tự chế ở tầng UI — mỗi nút chỉ gọi đúng một hàm
``probes``/``actions`` rồi hiển thị kết quả nguyên văn."""

# mypy: ignore-errors
# PySide6 không có stub/không được cài trong môi trường build headless — mypy
# coi mọi import Qt là ``Any``. File này KHÔNG chứa quyết định an toàn/business
# logic (chỉ lắp UI rồi gọi ``namios_dondep.probes``/``actions``), nên tắt mypy
# riêng cho file này (cùng quy ước ``namios_antoan.ui``).

from __future__ import annotations

from collections.abc import Callable
from typing import Any

from PySide6.QtCore import QObject, Qt, QThread, Signal  # type: ignore[import-not-found]
from PySide6.QtWidgets import (  # type: ignore[import-not-found]
    QDialog,
    QFrame,
    QHBoxLayout,
    QLabel,
    QMainWindow,
    QMessageBox,
    QPushButton,
    QScrollArea,
    QTextEdit,
    QVBoxLayout,
    QWidget,
)

from namios_dondep import actions, probes
from namios_dondep.branding import (
    STATUS_ATTENTION,
    STATUS_OK,
    STATUS_UNKNOWN,
    build_stylesheet,
)
from namios_i18n import Lang, resolve_lang, t

__all__ = ["DondepWindow"]


# ---------------------------------------------------------------------------
# Hạ tầng chạy bất đồng bộ dùng chung — cùng khuôn ``_Job``/``_AsyncSlot`` của
# ``namios_antoan.ui`` (QObject chạy trong QThread riêng, finished/failed
# signal). Cả probe (quét ước lượng) và action (dọn) đều là "gọi một hàm
# không tham số, trả 1 kết quả, có thể lỗi".
# ---------------------------------------------------------------------------
class _Job(QObject):
    """Chạy ``fn()`` (không tham số) trong luồng riêng. Bắt MỌI ``Exception``
    thành ``failed`` — fail-safe tuyệt đối, một lỗi không lường được ở
    ``probes``/``actions`` không bao giờ làm sập cửa sổ."""

    finished = Signal(object)
    failed = Signal(str)

    def __init__(self, fn: Callable[[], Any]) -> None:
        super().__init__()
        self._fn = fn

    def run(self) -> None:
        try:
            result = self._fn()
        except Exception as exc:  # noqa: BLE001 - fail-safe tuyệt đối, xem docstring lớp
            self.failed.emit(str(exc))
            return
        self.finished.emit(result)


class _AsyncSlot:
    """Giữ (QThread, _Job) đang chạy cho MỘT nút/hành động — chặn double-click
    khi đang chạy (``start`` trả ``False``), tự dọn khi xong (cùng khuôn
    ``namios_antoan.ui._AsyncSlot``)."""

    def __init__(self, owner: QObject) -> None:
        self._owner = owner
        self._thread: QThread | None = None
        self._worker: _Job | None = None

    @property
    def busy(self) -> bool:
        return self._thread is not None

    def start(
        self,
        fn: Callable[[], Any],
        on_done: Callable[[Any], None],
        on_fail: Callable[[str], None],
    ) -> bool:
        if self.busy:
            return False
        worker = _Job(fn)
        thread = QThread(self._owner)
        worker.moveToThread(thread)
        thread.started.connect(worker.run)
        worker.finished.connect(on_done)
        worker.failed.connect(on_fail)
        worker.finished.connect(thread.quit)
        worker.failed.connect(thread.quit)
        thread.finished.connect(self._clear)
        thread.finished.connect(thread.deleteLater)
        self._thread = thread
        self._worker = worker
        thread.start()
        return True

    def _clear(self) -> None:
        self._thread = None
        self._worker = None

    def stop(self, wait_ms: int = 3000) -> None:
        """Khi ĐÓNG cửa sổ: xin thread nền thoát rồi chờ CÓ GIỚI HẠN (không
        treo UI). Giảm nguy cơ "QThread: Destroyed while thread is still
        running" khi người dùng tắt app giữa chừng."""

        thread = self._thread
        if thread is not None:
            thread.quit()
            thread.wait(wait_ms)


def _space_dot_color(report: probes.SpaceReport) -> str:
    if not report.available:
        return STATUS_UNKNOWN
    if report.reclaimable_bytes is None:
        return STATUS_UNKNOWN
    if report.reclaimable_bytes == 0:
        return STATUS_OK  # không còn gì để dọn = đã gọn
    return STATUS_ATTENTION  # có dung lượng thu hồi được


def _show_result(parent: QWidget, *, success: bool, message: str, lang: Lang) -> None:
    """Hộp thoại kết quả DÙNG CHUNG cho mọi hành động dọn — hiển thị nguyên
    văn ``CleanResult.message`` (KHÔNG diễn giải lại)."""

    title_key = "dondep.ui.dialog.result.title_ok" if success else "dondep.ui.dialog.result.title_fail"
    box = QMessageBox(parent)
    box.setWindowTitle(t(title_key, lang=lang))
    box.setIcon(QMessageBox.Icon.Information if success else QMessageBox.Icon.Warning)
    if len(message) > 600:
        box.setText(message[:600] + "\n\n[... bấm nút hiện chi tiết bên dưới để xem đầy đủ ...]")
        box.setDetailedText(message)
    else:
        box.setText(message or "(không có nội dung)")
    box.exec()


# ---------------------------------------------------------------------------
# Thẻ dọn dẹp — lắp khung chung (chấm màu + tiêu đề + nút Quét lại + headline
# + detail + MỘT nút Dọn có hộp xác nhận). Mỗi thẻ cấu hình bằng: probe_fn
# (quét), clean_fn (dọn), và các key i18n (tiêu đề/nút/câu xác nhận). Dùng
# MỘT lớp cấu hình thay vì bốn lớp con vì bốn thẻ chỉ khác data, không khác
# hành vi (DRY) — vẫn giữ tách bạch base-khung / cấu-hình-thẻ như
# ``namios_antoan.ui``.
# ---------------------------------------------------------------------------
class _CleanCard(QFrame):
    def __init__(
        self,
        *,
        title_key: str,
        button_key: str,
        confirm_key: str,
        probe_fn: Callable[[], probes.SpaceReport],
        clean_fn: Callable[[], actions.CleanResult],
        lang: Lang,
        parent: QWidget | None = None,
    ) -> None:
        super().__init__(parent)
        self.setObjectName("StatusCard")
        self._title_key = title_key
        self._button_key = button_key
        self._confirm_key = confirm_key
        self._probe_fn = probe_fn
        self._clean_fn = clean_fn
        self._lang = lang
        self._probe_slot = _AsyncSlot(self)
        self._action_slot = _AsyncSlot(self)
        self._latest: probes.SpaceReport | None = None

        layout = QVBoxLayout(self)
        layout.setContentsMargins(14, 12, 14, 12)
        layout.setSpacing(6)

        top_row = QHBoxLayout()
        self._dot = QLabel()
        self._dot.setFixedSize(14, 14)
        self._set_dot_color(STATUS_UNKNOWN)
        title_label = QLabel(t(title_key, lang=lang))
        title_label.setObjectName("CardTitle")
        self._refresh_btn = QPushButton(t("dondep.ui.button.refresh", lang=lang))
        self._refresh_btn.clicked.connect(self.refresh)
        top_row.addWidget(self._dot)
        top_row.addSpacing(6)
        top_row.addWidget(title_label)
        top_row.addStretch(1)
        top_row.addWidget(self._refresh_btn)
        layout.addLayout(top_row)

        self._headline_label = QLabel(t("dondep.ui.status.scanning", lang=lang))
        self._headline_label.setObjectName("CardHeadline")
        self._headline_label.setWordWrap(True)
        layout.addWidget(self._headline_label)

        self._detail_label = QLabel("")
        self._detail_label.setObjectName("CardDetail")
        self._detail_label.setWordWrap(True)
        layout.addWidget(self._detail_label)

        actions_row = QHBoxLayout()
        self._clean_btn = QPushButton(t(button_key, lang=lang))
        self._clean_btn.setObjectName("PrimaryButton")
        self._clean_btn.setEnabled(False)
        self._clean_btn.clicked.connect(self._on_clean_clicked)
        actions_row.addWidget(self._clean_btn)
        actions_row.addStretch(1)
        layout.addLayout(actions_row)

    # ------------------------------------------------------------------
    # Probe (quét ước lượng) — chạy trong QThread, KHÔNG chặn UI.
    # ------------------------------------------------------------------
    def refresh(self) -> None:
        if not self._probe_slot.start(self._probe_fn, self._on_probe_done, self._on_probe_failed):
            return
        self._refresh_btn.setEnabled(False)
        self._clean_btn.setEnabled(False)
        self._headline_label.setText(t("dondep.ui.status.scanning", lang=self._lang))

    def _on_probe_done(self, report: probes.SpaceReport) -> None:
        self._refresh_btn.setEnabled(True)
        self._latest = report
        self._set_dot_color(_space_dot_color(report))

        if not report.available:
            headline = t("dondep.ui.card.not_available_prefix", lang=self._lang) + report.headline
            detail = report.detail
            if report.hint:
                detail = (
                    detail
                    + ("\n" if detail else "")
                    + t("dondep.ui.card.hint_prefix", lang=self._lang)
                    + report.hint
                )
            self._clean_btn.setEnabled(False)
        else:
            headline = report.headline
            detail = report.detail
            # Chỉ bật nút Dọn khi THỰC SỰ có gì để dọn (reclaimable > 0 hoặc
            # không đo được nhưng công cụ dùng được) — tránh "dọn" rỗng.
            has_work = report.reclaimable_bytes is None or report.reclaimable_bytes > 0
            self._clean_btn.setEnabled(has_work)

        self._headline_label.setText(headline)
        self._detail_label.setText(detail)

    def _on_probe_failed(self, message: str) -> None:
        self._refresh_btn.setEnabled(True)
        self._clean_btn.setEnabled(False)
        self._set_dot_color(STATUS_UNKNOWN)
        self._headline_label.setText(
            "Đã xảy ra lỗi không lường trước khi quét — nhấn 'Quét lại' để thử lại."
        )
        self._detail_label.setText(message)

    def _set_dot_color(self, color: str) -> None:
        self._dot.setStyleSheet(f"border-radius:7px; background-color:{color};")

    def stop_background(self) -> None:
        self._probe_slot.stop()
        self._action_slot.stop()

    # ------------------------------------------------------------------
    # Action (dọn) — LUÔN hỏi xác nhận nêu rõ "sẽ xoá gì" trước, rồi chạy
    # trong QThread riêng.
    # ------------------------------------------------------------------
    def _on_clean_clicked(self) -> None:
        confirmed = QMessageBox.question(
            self,
            t(self._title_key, lang=self._lang),
            t(self._confirm_key, lang=self._lang),
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            QMessageBox.StandardButton.No,
        )
        if confirmed != QMessageBox.StandardButton.Yes:
            return
        self._clean_btn.setEnabled(False)
        self._headline_label.setText(t("dondep.ui.status.working", lang=self._lang))
        if not self._action_slot.start(self._clean_fn, self._on_clean_done, self._on_clean_failed):
            self._clean_btn.setEnabled(True)

    def _on_clean_done(self, result: actions.CleanResult) -> None:
        _show_result(self, success=result.success, message=result.message, lang=self._lang)
        self.refresh()

    def _on_clean_failed(self, message: str) -> None:
        self._clean_btn.setEnabled(True)
        _show_result(self, success=False, message=message, lang=self._lang)


# ---------------------------------------------------------------------------
# Cửa sổ chính — header + nút Quét lại tất cả/Giới thiệu + 4 thẻ cuộn được +
# chân trang với câu an toàn ngắn (luôn hiển thị).
# ---------------------------------------------------------------------------
class DondepWindow(QMainWindow):
    def __init__(
        self,
        *,
        lang: Lang | str | None = None,
        parent: QWidget | None = None,
    ) -> None:
        super().__init__(parent)
        self._lang = resolve_lang(lang)
        self.setWindowTitle(t("dondep.ui.window_title", lang=self._lang))
        self.resize(760, 760)
        self.setStyleSheet(build_stylesheet())
        self._cards: list[_CleanCard] = []
        self._build_ui()
        self.refresh_all()

    def closeEvent(self, event) -> None:  # noqa: N802 (tên override của Qt)
        for card in self._cards:
            card.stop_background()
        super().closeEvent(event)

    def _build_ui(self) -> None:
        root = QWidget()
        root.setObjectName("DondepRoot")
        self.setCentralWidget(root)
        root_layout = QVBoxLayout(root)
        root_layout.setContentsMargins(0, 0, 0, 0)
        root_layout.setSpacing(0)

        root_layout.addWidget(self._build_header())
        root_layout.addLayout(self._build_toolbar())

        scroll = QScrollArea()
        scroll.setObjectName("CardScroll")
        scroll.setWidgetResizable(True)

        content = QWidget()
        content.setObjectName("CardScrollContent")
        content_layout = QVBoxLayout(content)
        content_layout.setContentsMargins(16, 12, 16, 12)
        content_layout.setSpacing(12)

        self._cards = [
            _CleanCard(
                title_key="dondep.ui.card.trash.title",
                button_key="dondep.ui.card.trash.button.clean",
                confirm_key="dondep.ui.card.trash.confirm",
                probe_fn=probes.probe_trash,
                clean_fn=actions.empty_trash,
                lang=self._lang,
            ),
            _CleanCard(
                title_key="dondep.ui.card.cache.title",
                button_key="dondep.ui.card.cache.button.clean",
                confirm_key="dondep.ui.card.cache.confirm",
                probe_fn=probes.probe_cache,
                clean_fn=actions.clear_cache,
                lang=self._lang,
            ),
            _CleanCard(
                title_key="dondep.ui.card.apt.title",
                button_key="dondep.ui.card.apt.button.clean",
                confirm_key="dondep.ui.card.apt.confirm",
                probe_fn=probes.probe_apt_cache,
                clean_fn=actions.clean_apt_cache,
                lang=self._lang,
            ),
            _CleanCard(
                title_key="dondep.ui.card.journal.title",
                button_key="dondep.ui.card.journal.button.clean",
                confirm_key="dondep.ui.card.journal.confirm",
                probe_fn=probes.probe_journal,
                clean_fn=actions.vacuum_journal,
                lang=self._lang,
            ),
        ]
        for card in self._cards:
            content_layout.addWidget(card)
        content_layout.addStretch(1)

        scroll.setWidget(content)
        root_layout.addWidget(scroll, 1)

        footer = QLabel(t("dondep.ui.footer.disclaimer", lang=self._lang))
        footer.setObjectName("FooterDisclaimer")
        footer.setWordWrap(True)
        footer.setContentsMargins(16, 6, 16, 10)
        root_layout.addWidget(footer)

    def _build_header(self) -> QFrame:
        header = QFrame()
        header.setObjectName("Header")
        layout = QVBoxLayout(header)
        layout.setContentsMargins(20, 16, 20, 16)
        layout.setSpacing(2)
        title = QLabel(t("dondep.ui.header.title", lang=self._lang))
        title.setObjectName("HeaderTitle")
        subtitle = QLabel(t("dondep.ui.header.subtitle", lang=self._lang))
        subtitle.setObjectName("HeaderSubtitle")
        subtitle.setWordWrap(True)
        layout.addWidget(title)
        layout.addWidget(subtitle)
        return header

    def _build_toolbar(self) -> QHBoxLayout:
        toolbar = QHBoxLayout()
        toolbar.setContentsMargins(16, 10, 16, 0)
        self._refresh_all_btn = QPushButton(t("dondep.ui.button.refresh_all", lang=self._lang))
        self._refresh_all_btn.setObjectName("RefreshAllButton")
        self._refresh_all_btn.clicked.connect(self.refresh_all)
        about_btn = QPushButton(t("dondep.ui.button.about", lang=self._lang))
        about_btn.clicked.connect(self._show_about)
        toolbar.addWidget(self._refresh_all_btn)
        toolbar.addStretch(1)
        toolbar.addWidget(about_btn)
        return toolbar

    def refresh_all(self) -> None:
        for card in self._cards:
            card.refresh()

    def _show_about(self) -> None:
        dialog = QDialog(self)
        dialog.setWindowTitle(t("dondep.ui.about.title", lang=self._lang))
        dialog.resize(640, 560)
        layout = QVBoxLayout(dialog)
        body = QTextEdit()
        body.setReadOnly(True)
        body.setPlainText(t("dondep.ui.about.body", lang=self._lang))
        layout.addWidget(body)
        close_btn = QPushButton(t("dondep.ui.about.close", lang=self._lang))
        close_btn.clicked.connect(dialog.accept)
        layout.addWidget(close_btn, alignment=Qt.AlignmentFlag.AlignRight)
        dialog.exec()
