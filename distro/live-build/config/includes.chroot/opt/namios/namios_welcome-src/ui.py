"""Wizard PySide6 mỏng cho luồng đầu tiên (UI-005) — CHỈ chạy trên desktop
session thật, KHÔNG chạy trong môi trường build/test headless hiện tại.

4 bước (RÚT GỌN từ 5 bước, 11/11/2026 — chỉ đạo chủ dự án "đơn giản nhất có
thể cho người Việt không rành kỹ thuật"): Chào mừng → Cài đặt cơ bản (bộ gõ
+ cỡ chữ + phần mềm mặc định, MỌI thứ đã chọn sẵn khuyến nghị, phần "tự đổi
phần mềm" gộp xuống dưới một nút "Nâng cao" ẩn mặc định) → Chuyển dữ liệu từ
Windows (không bắt buộc) → Xong. Trang "Bộ gõ/Cỡ chữ" và "App mặc định" cũ đã
GỘP làm MỘT trang duy nhất (``_BasicSetupPage``) — giảm số bước wizard,
KHÔNG bớt bất kỳ lựa chọn/hành động chức năng nào: 4 ô nhập app/máy in cũ vẫn
còn nguyên, chỉ ẩn sau "Nâng cao" vì giá trị mặc định đã đúng cho hầu hết máy.

Mọi logic thật (ghi config, quét/copy dữ liệu) nằm ở
``namios_welcome.firstrun``/``namios_welcome.migrate`` — file này chỉ lắp
widget rồi gọi, KHÔNG chứa quyết định an toàn nào của riêng nó (để test được
toàn bộ logic mà không cần PySide6/desktop — xem ``tests/unit/welcome/``).

Song ngữ (đợt nâng cấp i18n 03/11/2026): mọi tiêu đề/label hiển thị đi qua
``namios_i18n.t`` (nhóm key ``welcome.ui.*``, VI/EN đã seed) — khác với
``namios_cli``/``namios_eco`` (nơi các trường dữ liệu ``message_vi``/
``reason_vi`` PHẢI luôn tiếng Việt theo hợp đồng liên-WP), wizard này KHÔNG
phải một hợp đồng dữ liệu liên-module — ngôn ngữ hiệu lực phân giải MỘT lần
lúc dựng wizard qua ``namios_i18n.resolve_lang()`` (biến môi trường
``NAMIOS_LANG`` > VI mặc định), không có cờ CLI riêng ở đây (wizard chạy từ
desktop session, không phải subprocess ``namios``).

BỔ SUNG (28/11/2026): chèn thêm MỘT trang chỉ-đọc "5 Cam kết NaMi"
(``_CommitmentsPage``) ngay sau trang Chào mừng — hiển thị 5 cam kết thương
hiệu (nguồn chuẩn: ``docs/branding/CAM-KET-NAMI.md``, nhóm key
``welcome.ui.commit.*``) + ghi chú "Trung thực (alpha)". Trang này KHÔNG có
lựa chọn/hành động, KHÔNG đụng ``_on_accepted``; wizard thành 5 trang hiển thị
nhưng luồng ghi cấu hình giữ nguyên. verified_on_host: NO.

``verified_on_boot: NO`` — bố cục/hành vi dưới đây chưa được xác nhận bằng
mắt trên một desktop KDE thật (container này không có display); chỉ xác
nhận được khi boot ISO thật (xem ADR 0011).
"""

# mypy: ignore-errors
# PySide6 không có stub/không được cài trong môi trường build headless hiện
# tại (FACT 02/11/2026) — mypy coi mọi import Qt là ``Any``. File này KHÔNG
# chứa quyết định an toàn/business logic (chỉ lắp UI rồi gọi
# ``namios_welcome.firstrun``/``namios_welcome.migrate``, nơi mypy strict
# vẫn áp dụng đầy đủ), nên tắt mypy riêng cho file này thay vì nới lỏng toàn
# cục. Bỏ dòng này khi desktop thật có PySide6 + stub để kiểm tra lại.

from __future__ import annotations

from pathlib import Path

from PySide6.QtCore import QUrl  # type: ignore[import-not-found]
from PySide6.QtGui import QDesktopServices  # type: ignore[import-not-found]
from PySide6.QtWidgets import (  # type: ignore[import-not-found]
    QComboBox,
    QFileDialog,
    QLabel,
    QLineEdit,
    QPushButton,
    QScrollArea,
    QVBoxLayout,
    QWidget,
    QWizard,
    QWizardPage,
)

from namios_i18n import Lang, resolve_lang, t
from namios_welcome.firstrun import (
    ConfigApplier,
    FirstRunChoices,
    FirstRunValidationError,
    WelcomeDoneMarker,
    apply_runtime_desktop_settings,
)
from namios_welcome.migrate import WindowsDataMigrator, WindowsVolumeUnsafeError

#: Đường dẫn "Hướng dẫn nhanh cho người quen dùng Windows" trên ảnh đã build —
#: PHẢI khớp đúng ``Exec=`` của
#: ``usr/share/applications/namios-huong-dan.desktop`` (cùng một file HTML,
#: cùng một nguồn sự thật — xem ``docs/huong-dan/HUONG-DAN-NHANH-WINDOWS.md``
#: cho bản nguồn Markdown). Không tồn tại thì nút chỉ im lặng không mở được gì
#: (``QDesktopServices.openUrl`` trả ``False``) — KHÔNG crash wizard.
QUICK_GUIDE_HTML_PATH = "/usr/share/namios/huong-dan-nhanh.html"

#: Kiểu chữ cho "đầu mục nhỏ" bên trong MỘT trang (phân biệt với tiêu đề
#: trang do chính QWizard vẽ to sẵn ở thanh trên cùng) — chỉ đổi cỡ/đậm,
#: KHÔNG đổi màu/layout để không phụ thuộc theme Qt đang chạy trên máy.
_SECTION_LABEL_STYLE = "font-size: 11pt; font-weight: 600; margin-top: 10px;"

#: Dòng trấn an/ghi chú (vd "đã chọn sẵn", "không bắt buộc") — chữ thường
#: nhưng đủ tương phản cho người lớn tuổi/mắt kém (KHÔNG dùng xám quá nhạt —
#: cùng ngưỡng WCAG contrast áp cho toàn hệ thống ở PL12 namios_ux).
_HINT_LABEL_STYLE = "font-size: 10pt; color: #3a3a3a;"


def _section_label(text: str) -> QLabel:
    label = QLabel(text)
    label.setStyleSheet(_SECTION_LABEL_STYLE)
    return label


def _hint_label(text: str) -> QLabel:
    label = QLabel(text)
    label.setStyleSheet(_HINT_LABEL_STYLE)
    label.setWordWrap(True)
    return label


class _WelcomePage(QWizardPage):
    def __init__(self, lang: Lang) -> None:
        super().__init__()
        self.setTitle(t("welcome.ui.welcome.title", lang=lang))
        layout = QVBoxLayout()
        body = QLabel(t("welcome.ui.welcome.body", lang=lang))
        body.setWordWrap(True)
        layout.addWidget(body)
        self.setLayout(layout)


class _CommitmentsPage(QWizardPage):
    """Trang chỉ-ĐỌC "5 Cam kết NaMi" (bổ sung 28/11/2026). Gắn 5 cam kết
    thương hiệu (nguồn nội dung chuẩn: ``docs/branding/CAM-KET-NAMI.md``) vào
    onboarding để HIỂN THỊ cho người dùng, kèm ghi chú "Trung thực (alpha)".

    Trang chỉ hiển thị văn bản song ngữ qua ``namios_i18n.t`` (nhóm key
    ``welcome.ui.commit.*``, VI/EN đã seed) — KHÔNG có ô nhập/lựa chọn/hành
    động nào, nên ``WelcomeWizard._on_accepted`` KHÔNG đọc gì từ trang này và
    logic ghi cấu hình giữ nguyên. Danh sách cam kết được bọc trong
    ``QScrollArea`` để không tràn trên màn hình nhỏ của máy đời cũ.

    verified_on_host: NO — bố cục chưa được xác nhận bằng mắt trên desktop
    KDE thật (container build không có display).
    """

    #: 5 cam kết theo ĐÚNG thứ tự trong docs/branding/CAM-KET-NAMI.md.
    _ITEM_KEYS: tuple[tuple[str, str], ...] = (
        ("welcome.ui.commit.item1_title", "welcome.ui.commit.item1_body"),
        ("welcome.ui.commit.item2_title", "welcome.ui.commit.item2_body"),
        ("welcome.ui.commit.item3_title", "welcome.ui.commit.item3_body"),
        ("welcome.ui.commit.item4_title", "welcome.ui.commit.item4_body"),
        ("welcome.ui.commit.item5_title", "welcome.ui.commit.item5_body"),
    )

    def __init__(self, lang: Lang) -> None:
        super().__init__()
        self.setTitle(t("welcome.ui.commit.title", lang=lang))

        content = QWidget()
        content_layout = QVBoxLayout()
        content_layout.addWidget(_hint_label(t("welcome.ui.commit.intro", lang=lang)))
        for title_key, body_key in self._ITEM_KEYS:
            content_layout.addWidget(_section_label(t(title_key, lang=lang)))
            content_layout.addWidget(_hint_label(t(body_key, lang=lang)))
        content_layout.addWidget(
            _section_label(t("welcome.ui.commit.honest_title", lang=lang))
        )
        content_layout.addWidget(
            _hint_label(t("welcome.ui.commit.honest_body", lang=lang))
        )
        content_layout.addStretch(1)
        content.setLayout(content_layout)

        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setWidget(content)

        layout = QVBoxLayout()
        layout.addWidget(scroll)
        self.setLayout(layout)


class _BasicSetupPage(QWizardPage):
    """GỘP 2 trang cũ ("Bộ gõ & cỡ chữ" + "Phần mềm mặc định") thành MỘT
    trang duy nhất — giảm số bước wizard mà KHÔNG bớt lựa chọn nào.

    Mọi lựa chọn trên trang này đã có sẵn giá trị KHUYẾN NGHỊ (Telex/100%/bộ
    ứng dụng mở văn bản-bảng tính-PDF đi kèm máy) — người dùng không rành kỹ
    thuật chỉ cần bấm "Tiếp tục", không bắt buộc phải quyết định gì. 4 ô nhập
    cũ (docx/xlsx/pdf/máy in) vẫn CÒN NGUYÊN chức năng, chỉ ẩn mặc định sau
    nút "Nâng cao" cho ai muốn tự đổi — vẫn đọc qua đúng các thuộc tính
    ``docx_edit``/``xlsx_edit``/``pdf_edit``/``printer_edit`` như trang cũ,
    nên ``WelcomeWizard._on_accepted`` không đổi logic ghi cấu hình, chỉ đổi
    tên trang nguồn (``_basic_setup_page`` thay vì ``_ime_scale_page`` +
    ``_apps_page``)."""

    def __init__(self, lang: Lang) -> None:
        super().__init__()
        self._lang = lang
        self.setTitle(t("welcome.ui.basic_setup.title", lang=lang))
        layout = QVBoxLayout()
        layout.addWidget(_hint_label(t("welcome.ui.basic_setup.intro", lang=lang)))

        # --- Bộ gõ tiếng Việt + cỡ chữ — đã chọn sẵn mục khuyến nghị (mục
        # đầu tiên trong từng danh sách) bằng ``setCurrentIndex(0)`` tường
        # minh, dù ``QComboBox`` mặc định đã hiện mục đầu. Hiển thị dùng
        # nhãn thân thiện qua ``addItem(text, userData)``; logic đọc giá trị
        # THẬT qua ``currentData()`` (xem ``WelcomeWizard._on_accepted``) —
        # KHÔNG đổi tập giá trị hợp lệ (vẫn đúng "telex"/"vni" và
        # 100/125/150 mà ``FirstRunChoices.validate()`` chấp nhận).
        layout.addWidget(_section_label(t("welcome.ui.ime_scale.title", lang=lang)))
        layout.addWidget(QLabel(t("welcome.ui.ime_scale.ime_label", lang=lang)))
        self.ime_combo = QComboBox()
        self.ime_combo.addItem(t("welcome.ui.ime_scale.ime_option_telex", lang=lang), "telex")
        self.ime_combo.addItem(t("welcome.ui.ime_scale.ime_option_vni", lang=lang), "vni")
        self.ime_combo.setCurrentIndex(0)  # Telex — khuyến nghị, phổ biến nhất
        layout.addWidget(self.ime_combo)

        layout.addWidget(QLabel(t("welcome.ui.ime_scale.scale_label", lang=lang)))
        self.scale_combo = QComboBox()
        self.scale_combo.addItem(t("welcome.ui.ime_scale.scale_option_100", lang=lang), 100)
        self.scale_combo.addItem(t("welcome.ui.ime_scale.scale_option_125", lang=lang), 125)
        self.scale_combo.addItem(t("welcome.ui.ime_scale.scale_option_150", lang=lang), 150)
        self.scale_combo.setCurrentIndex(0)  # 100% — khuyến nghị
        layout.addWidget(self.scale_combo)

        # --- Phần mềm mở tài liệu — ĐÃ chọn sẵn, chi tiết ẩn sau "Nâng cao".
        layout.addWidget(_section_label(t("welcome.ui.default_apps.title", lang=lang)))
        layout.addWidget(_hint_label(t("welcome.ui.default_apps.summary", lang=lang)))

        self.docx_edit = QLineEdit("libreoffice-writer")
        self.xlsx_edit = QLineEdit("libreoffice-calc")
        self.pdf_edit = QLineEdit("okular")
        self.printer_edit = QLineEdit()

        self._advanced_apps_box = QWidget()
        advanced_layout = QVBoxLayout()
        advanced_layout.setContentsMargins(0, 0, 0, 0)
        for label_key, edit in (
            ("welcome.ui.default_apps.docx_label", self.docx_edit),
            ("welcome.ui.default_apps.xlsx_label", self.xlsx_edit),
            ("welcome.ui.default_apps.pdf_label", self.pdf_edit),
            ("welcome.ui.default_apps.printer_label", self.printer_edit),
        ):
            advanced_layout.addWidget(QLabel(t(label_key, lang=lang)))
            advanced_layout.addWidget(edit)
        self._advanced_apps_box.setLayout(advanced_layout)
        # Ẩn mặc định (Phụ lục 13 §6 "tiếp cận nhẹ nhàng" — không dội thông
        # tin kỹ thuật vào mặt người dùng khi giá trị mặc định đã đúng cho
        # hầu hết máy). Ẩn CHỈ là ``setVisible(False)`` — 4 ô nhập vẫn tồn
        # tại với giá trị mặc định của chúng, nên bấm "Tiếp tục" mà không mở
        # "Nâng cao" vẫn áp đúng 3 app mặc định như trước.
        self._advanced_apps_box.setVisible(False)

        self._advanced_toggle_button = QPushButton(
            t("welcome.ui.default_apps.advanced_toggle_show", lang=lang)
        )
        self._advanced_toggle_button.setCheckable(True)
        self._advanced_toggle_button.toggled.connect(self._on_advanced_toggled)
        layout.addWidget(self._advanced_toggle_button)
        layout.addWidget(self._advanced_apps_box)

        self.setLayout(layout)

    def _on_advanced_toggled(self, checked: bool) -> None:
        # Chỉ đổi hiển thị (show/hide) — KHÔNG xoá/reset nội dung 4 ô nhập,
        # nên mở "Nâng cao" rồi thu gọn lại không mất giá trị đã gõ.
        self._advanced_apps_box.setVisible(checked)
        key = (
            "welcome.ui.default_apps.advanced_toggle_hide"
            if checked
            else "welcome.ui.default_apps.advanced_toggle_show"
        )
        self._advanced_toggle_button.setText(t(key, lang=self._lang))


class _MigratePage(QWizardPage):
    def __init__(self, lang: Lang) -> None:
        super().__init__()
        self._lang = lang
        self.setTitle(t("welcome.ui.migrate.title", lang=lang))
        layout = QVBoxLayout()
        layout.addWidget(_hint_label(t("welcome.ui.migrate.intro", lang=lang)))
        self.source_edit = QLineEdit()
        browse_button = QPushButton(t("welcome.ui.migrate.browse_button", lang=lang))
        browse_button.clicked.connect(self._browse)
        self.status_label = QLabel(t("welcome.ui.migrate.status_label", lang=lang))
        self.status_label.setWordWrap(True)
        layout.addWidget(self.source_edit)
        layout.addWidget(browse_button)
        layout.addWidget(self.status_label)
        self.setLayout(layout)

    def _browse(self) -> None:
        directory = QFileDialog.getExistingDirectory(
            self, t("welcome.ui.migrate.dialog_title", lang=self._lang)
        )
        if directory:
            self.source_edit.setText(directory)


class _DonePage(QWizardPage):
    def __init__(self, lang: Lang) -> None:
        super().__init__()
        self.setTitle(t("welcome.ui.done.title", lang=lang))
        layout = QVBoxLayout()
        body = QLabel(t("welcome.ui.done.body", lang=lang))
        body.setWordWrap(True)
        layout.addWidget(body)
        guide_button = QPushButton(t("welcome.ui.done.quick_guide_button", lang=lang))
        guide_button.clicked.connect(self._open_quick_guide)
        layout.addWidget(guide_button)
        self.setLayout(layout)

    @staticmethod
    def _open_quick_guide() -> None:
        # Mở file HTML tĩnh đã đóng gói sẵn trong ảnh (KHÔNG tải mạng, KHÔNG
        # eval) — cùng file mà namios-huong-dan.desktop đã trỏ tới. Trả
        # ``False`` nếu thiếu file/không có trình xem mặc định — bỏ qua lặng
        # lẽ, không chặn luồng "Xong".
        QDesktopServices.openUrl(QUrl.fromLocalFile(QUICK_GUIDE_HTML_PATH))


class WelcomeWizard(QWizard):
    """Wizard 4 bước (RÚT GỌN từ 5 — xem docstring module đầu file).
    ``config_dir``/``dest_home`` được tiêm từ ngoài (không hardcode ``$HOME``
    trong file UI) để nơi gọi (``__main__``) kiểm soát.

    ``lang`` chọn ngôn ngữ hiển thị (``None`` ⇒ phân giải qua
    ``namios_i18n.resolve_lang()`` — biến môi trường ``NAMIOS_LANG`` > VI
    mặc định, xem NOTE i18n ở đầu module)."""

    def __init__(
        self,
        config_dir: Path,
        dest_home: Path,
        parent: QWidget | None = None,
        *,
        lang: Lang | str | None = None,
    ) -> None:
        super().__init__(parent)
        resolved_lang = resolve_lang(lang)
        self.setWindowTitle(t("welcome.ui.window_title", lang=resolved_lang))
        self._config_dir = config_dir
        self._dest_home = dest_home

        self._welcome_page = _WelcomePage(resolved_lang)
        # Trang "5 Cam kết NaMi" — bổ sung, chỉ hiển thị, đặt ngay sau Chào
        # mừng (verified_on_host: NO — xem NOTE đầu module + _CommitmentsPage).
        self._commitments_page = _CommitmentsPage(resolved_lang)
        self._basic_setup_page = _BasicSetupPage(resolved_lang)
        self._migrate_page = _MigratePage(resolved_lang)
        self._done_page = _DonePage(resolved_lang)

        for page in (
            self._welcome_page,
            self._commitments_page,
            self._basic_setup_page,
            self._migrate_page,
            self._done_page,
        ):
            self.addPage(page)

        self.accepted.connect(self._on_accepted)
        # `finished(int)` (QDialog) bắn cho CẢ hai nhánh — bấm "Hoàn tất"
        # (accepted) lẫn "Hủy"/đóng cửa sổ (rejected) — nên dùng đây thay vì
        # nối riêng accepted+rejected. Ý định: đã CHO XEM wizard một lần là
        # không tự mở lại nữa, kể cả khi người dùng bấm Hủy giữa chừng (Phụ
        # lục 13 §6 "tiếp cận nhẹ nhàng" — không ép phải hoàn tất mới thôi
        # làm phiền). Muốn làm lại, người dùng tự gọi lệnh `namios-welcome`.
        self.finished.connect(self._mark_welcome_done)

    def _mark_welcome_done(self) -> None:
        try:
            WelcomeDoneMarker(self._config_dir).mark_done()
        except OSError:
            pass  # noqa: S110 - đĩa đầy/quyền lúc ghi marker KHÔNG được sập phiên đăng nhập

    def _on_accepted(self) -> None:
        """Ghi + ÁP THẬT lựa chọn (UI-005). Mỗi bước tự bọc try/except RIÊNG
        — PySide6 bản gần đây mặc định DỪNG tiến trình nếu một slot nối với
        signal Qt (như hàm này, nối với ``accepted``) ném lỗi không bắt
        (khác hành vi Qt5 cũ chỉ in ra stderr), nên "wizard không bao giờ
        sập phiên đăng nhập lần đầu" áp dụng cho CHÍNH hàm này, không chỉ
        cho logic bên trong ``apply_runtime_desktop_settings``/
        ``ConfigApplier`` (nơi đã tự cô lập lỗi theo từng khía cạnh)."""

        try:
            choices = FirstRunChoices(
                ime_method=self._basic_setup_page.ime_combo.currentData(),  # type: ignore[arg-type]
                ui_scale_percent=int(  # type: ignore[arg-type]
                    self._basic_setup_page.scale_combo.currentData()
                ),
                default_app_docx=self._basic_setup_page.docx_edit.text(),
                default_app_xlsx=self._basic_setup_page.xlsx_edit.text(),
                default_app_pdf=self._basic_setup_page.pdf_edit.text(),
                default_printer=self._basic_setup_page.printer_edit.text() or None,
            )
        except (ValueError, TypeError):
            # Combo cỡ chữ/bộ gõ lẽ ra luôn có ``currentData()`` hợp lệ (gắn
            # sẵn lúc ``addItem`` ở ``_BasicSetupPage``) — bắt lỗi ở đây chỉ
            # để tuyệt đối không có đường nào crash.
            return

        applier = ConfigApplier(self._config_dir)
        try:
            applier.apply(choices)
        except (FirstRunValidationError, OSError):
            # Lựa chọn không hợp lệ (vd người dùng xoá trắng ô app mặc
            # định) — KHÔNG ghi welcome.json/áp gì cả, nhưng cũng KHÔNG sập
            # wizard; marker "đã xong" vẫn được ghi ở ``_mark_welcome_done``
            # (nối riêng với signal ``finished``) theo đúng tinh thần "tiếp
            # cận nhẹ nhàng" — người dùng tự chạy lại ``namios-welcome`` nếu
            # muốn áp lại cho đúng.
            return

        try:
            report = apply_runtime_desktop_settings(
                choices, config_dir=self._config_dir, home=self._dest_home
            )
            applier.write_apply_report(report)
        except Exception:  # noqa: S110, BLE001 - phòng thủ kép, xem docstring hàm
            pass

        source_text = self._migrate_page.source_edit.text().strip()
        if source_text:
            try:
                migrator = WindowsDataMigrator(source_text)
                migrator.migrate(self._dest_home)
            except (WindowsVolumeUnsafeError, OSError):
                # Ổ/USB Windows lỗi hoặc hibernated — bỏ qua bước chuyển dữ
                # liệu, KHÔNG để sập cả luồng "Hoàn tất" chỉ vì bước tuỳ
                # chọn này (người dùng vẫn chọn lại nguồn rồi chạy lại
                # ``namios-welcome`` thủ công nếu muốn).
                pass
