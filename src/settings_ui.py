from __future__ import annotations

import argparse
import os
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path
from typing import Literal

from PyQt5.QtCore import QSize, Qt, QTimer
from PyQt5.QtGui import (
    QCloseEvent,
    QColor,
    QFont,
    QFontMetrics,
    QIcon,
    QPainter,
    QPainterPath,
    QPaintEvent,
    QPen,
    QPixmap,
)
from PyQt5.QtSvg import QSvgRenderer
from PyQt5.QtWidgets import (
    QApplication,
    QButtonGroup,
    QCheckBox,
    QFileDialog,
    QFrame,
    QGridLayout,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QMainWindow,
    QPlainTextEdit,
    QPushButton,
    QScrollArea,
    QSizePolicy,
    QSlider,
    QVBoxLayout,
    QWidget,
)

from src.cli import PROJECT_ROOT as DEFAULT_PROJECT_ROOT
from src.core.config import (
    VALID_ANIMATION_PRESETS,
    VALID_SUBTITLE_EFFECTS,
    AnimationPreset,
    AppConfig,
    SubtitleEffect,
    load_config,
    save_config,
)

CUSTOM_HERO_EXTENSIONS: tuple[str, ...] = (".png", ".webp", ".jpg", ".jpeg")

_ANIMATION_PRESET_META: tuple[tuple[AnimationPreset, str, str, str], ...] = (
    ("starlight", "✦", "星河花雨", "经典星光花瓣与柔光"),
    ("meteor", "☄", "流星许愿", "斜向星光流星划过夜空"),
    ("sakura", "✿", "樱瓣轻舞", "多层次柔光花瓣飘落"),
    ("minimal", "◉", "极简静谧", "纯净极光零粒子干扰"),
)

_SUBTITLE_EFFECT_META: tuple[tuple[SubtitleEffect, str, str, str], ...] = (
    ("fade_up", "↑", "轻柔上浮", "平滑上滑淡入"),
    ("typewriter", "▏", "打字机逐字", "星光光标逐字浮现"),
    ("shimmer", "✧", "流光扫影", "柔光高光横向扫过"),
)

_ENGINE_META: tuple[tuple[Literal["native", "web"], str], ...] = (
    ("native", "原生秒开 (推荐)"),
    ("web", "网页高自由度"),
)

_THEME_META: tuple[tuple[Literal["auto", "light", "dark", "random"], str], ...] = (
    ("auto", "按时间自动"),
    ("light", "始终亮色"),
    ("dark", "始终暗色"),
    ("random", "每次随机"),
)

_QSS = """
QMainWindow, QWidget#CentralRoot {
    background-color: #F6F5FB;
    color: #1E1B2E;
}

QWidget#HeaderBar {
    background: qlineargradient(x1:0, y1:0, x2:1, y2:0,
        stop:0 #FFFFFF, stop:0.65 #FAF9FF, stop:1 #F3F1FE);
    border-bottom: 1px solid #E5E3F4;
}

QLabel#HeaderLogo {
    background-color: #EEF0FF;
    border: 1px solid #DDE1FF;
    border-radius: 12px;
}

QLabel#HeaderTitle {
    color: #1E1B2E;
    font-size: 18px;
    font-weight: 700;
}

QLabel#HeaderSubtitle {
    color: #635B85;
    font-size: 12px;
}

QLabel#HeaderBadge {
    background-color: #EEF0FF;
    color: #4F46E5;
    border: 1px solid #D7DCFF;
    border-radius: 12px;
    padding: 4px 11px;
    font-size: 12px;
    font-weight: 600;
}

QScrollArea#MainScroll, QWidget#ScrollContent {
    background-color: #F6F5FB;
    border: none;
}

QScrollBar:vertical {
    background: transparent;
    width: 8px;
    margin: 4px 2px 4px 0;
}

QScrollBar::handle:vertical {
    background: #D4D0EA;
    border-radius: 4px;
    min-height: 28px;
}

QScrollBar::handle:vertical:hover {
    background: #B8B2DC;
}

QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {
    height: 0;
}

QFrame#SectionCard {
    background-color: #FFFFFF;
    border: 1px solid #E5E3F4;
    border-radius: 14px;
}

QLabel#CardIndex {
    background-color: #EEF0FF;
    color: #4F46E5;
    border-radius: 8px;
    padding: 2px 7px;
    font-size: 11px;
    font-weight: 700;
}

QLabel#CardTitle {
    color: #1E1B2E;
    font-size: 14px;
    font-weight: 700;
}

QLabel#FieldLabel {
    color: #352F52;
    font-size: 12px;
    font-weight: 600;
}

QLabel#FieldHint {
    color: #7A729B;
    font-size: 12px;
}

QLabel#SubSectionLabel {
    color: #4B436E;
    font-size: 12px;
    font-weight: 600;
}

QLineEdit, QPlainTextEdit {
    background-color: #FAF9FE;
    color: #1E1B2E;
    border: 1px solid #DFDCF0;
    border-radius: 10px;
    padding: 8px 11px;
    font-size: 13px;
    selection-background-color: #C7D2FE;
    selection-color: #1E1B2E;
}

QLineEdit:hover, QPlainTextEdit:hover {
    border-color: #C5BFE8;
    background-color: #FFFFFF;
}

QLineEdit:focus, QPlainTextEdit:focus {
    border: 1.5px solid #6366F1;
    background-color: #FFFFFF;
}

QPushButton#OptionCard {
    background-color: #FAF9FE;
    border: 1.5px solid #E5E3F4;
    border-radius: 12px;
    text-align: left;
    padding: 0;
}

QPushButton#OptionCard:hover {
    background-color: #F4F3FC;
    border-color: #C7CAF7;
}

QPushButton#OptionCard:checked {
    background-color: #EEF0FF;
    border: 1.5px solid #4F46E5;
}

QLabel#CardGlyph {
    color: #5C5482;
    font-size: 17px;
    font-weight: 600;
    background-color: #F0EEFA;
    border-radius: 10px;
}

QLabel#CardGlyph[selected="true"] {
    color: #4F46E5;
    background-color: #DFE3FF;
}

QLabel#CardBtnTitle {
    color: #1E1B2E;
    font-size: 13px;
    font-weight: 700;
    background: transparent;
}

QLabel#CardBtnTitle[selected="true"] {
    color: #3730A3;
}

QLabel#CardBtnDesc {
    color: #635B85;
    font-size: 12px;
    background: transparent;
}

QLabel#CardBtnDesc[selected="true"] {
    color: #4F46E5;
}

QLabel#CardCheckDot {
    background-color: #FFFFFF;
    border: 1.5px solid #CFCBE6;
    border-radius: 8px;
    color: transparent;
    font-size: 10px;
    font-weight: 700;
}

QLabel#CardCheckDot[selected="true"] {
    background-color: #4F46E5;
    border: 1.5px solid #4F46E5;
    color: #FFFFFF;
}

QPushButton#SegmentBtn {
    background-color: #F6F5FC;
    color: #4B436E;
    border: 1px solid #E1DEF2;
    border-radius: 9px;
    padding: 7px 10px;
    font-size: 12px;
    font-weight: 600;
}

QPushButton#SegmentBtn:hover {
    background-color: #EFEFFD;
    border-color: #C5CBFA;
    color: #312E81;
}

QPushButton#SegmentBtn:checked {
    background-color: #4F46E5;
    color: #FFFFFF;
    border: 1px solid #4F46E5;
}

QLabel#ValuePill {
    background-color: #EEF0FF;
    color: #4338CA;
    border-radius: 8px;
    padding: 3px 9px;
    font-size: 12px;
    font-weight: 700;
}

QSlider {
    min-height: 26px;
    background: transparent;
}

QSlider::groove:horizontal {
    height: 6px;
    background: #E5E3F4;
    border-radius: 3px;
}

QSlider::sub-page:horizontal {
    background: qlineargradient(x1:0, y1:0, x2:1, y2:0,
        stop:0 #6366F1, stop:1 #818CF8);
    border-radius: 3px;
}

QSlider::sub-page:horizontal:disabled {
    background: #D4D1E6;
}

QSlider::handle:horizontal {
    background: #FFFFFF;
    border: 2px solid #4F46E5;
    width: 14px;
    height: 14px;
    margin: -6px 0;
    border-radius: 9px;
}

QSlider::handle:horizontal:hover {
    background: #EEF0FF;
    border-color: #4338CA;
}

QSlider::handle:horizontal:disabled {
    border-color: #B8B4CF;
    background: #F3F2F8;
}

QCheckBox {
    color: #2A2442;
    font-size: 13px;
    font-weight: 600;
    spacing: 8px;
    background: transparent;
}

QFrame#InnerDivider {
    background-color: #ECEAF6;
    max-height: 1px;
    min-height: 1px;
    border: none;
}

QLabel#HeroStatus {
    background-color: #F6F5FC;
    color: #4B436E;
    border: 1px solid #E5E3F4;
    border-radius: 9px;
    padding: 6px 11px;
    font-size: 12px;
}

QPushButton#GhostBtn {
    background-color: #FAF9FE;
    color: #352F52;
    border: 1px solid #D9D5EE;
    border-radius: 9px;
    padding: 7px 13px;
    font-size: 12px;
    font-weight: 600;
}

QPushButton#GhostBtn:hover {
    background-color: #EEF0FF;
    border-color: #B8C0F8;
    color: #3730A3;
}

QPushButton#DangerGhostBtn {
    background-color: #FFFFFF;
    color: #635B85;
    border: 1px solid #E1DEF2;
    border-radius: 9px;
    padding: 7px 13px;
    font-size: 12px;
    font-weight: 600;
}

QPushButton#DangerGhostBtn:hover {
    background-color: #FEF2F2;
    border-color: #FECACA;
    color: #B91C1C;
}

QWidget#ActionBar {
    background-color: #FFFFFF;
    border-top: 1px solid #E5E3F4;
}

QPushButton#ActionSecondary {
    background-color: #F5F4FC;
    color: #312E81;
    border: 1px solid #D9DDF8;
    border-radius: 10px;
    padding: 8px 14px;
    font-size: 12px;
    font-weight: 600;
}

QPushButton#ActionSecondary:hover {
    background-color: #E9ECFF;
    border-color: #B5BFF7;
}

QPushButton#ActionReset {
    background-color: transparent;
    color: #635B85;
    border: 1px solid #E1DEF2;
    border-radius: 10px;
    padding: 8px 13px;
    font-size: 12px;
    font-weight: 600;
}

QPushButton#ActionReset:hover {
    background-color: #F6F5FC;
    color: #1E1B2E;
    border-color: #CCC7E5;
}

QPushButton#PrimaryBtn {
    background-color: #4F46E5;
    color: #FFFFFF;
    border: 1px solid #4F46E5;
    border-radius: 10px;
    padding: 9px 22px;
    font-size: 13px;
    font-weight: 700;
}

QPushButton#PrimaryBtn:hover {
    background-color: #4338CA;
    border-color: #4338CA;
}

QPushButton#PrimaryBtn:pressed {
    background-color: #3730A3;
}

QLabel#StatusLabel {
    color: #635B85;
    font-size: 12px;
    padding: 0 6px;
}

QLabel#StatusLabel[tone="success"] {
    color: #047857;
    font-weight: 600;
}

QLabel#StatusLabel[tone="error"] {
    color: #B91C1C;
    font-weight: 600;
}

QLabel#StatusLabel[tone="info"] {
    color: #4338CA;
    font-weight: 600;
}
"""


def _render_svg_pixmap(svg_path: Path, size: int) -> QPixmap | None:
    if not svg_path.is_file():
        return None
    renderer = QSvgRenderer(str(svg_path))
    if not renderer.isValid():
        return None
    pixmap = QPixmap(size, size)
    pixmap.fill(Qt.transparent)
    painter = QPainter(pixmap)
    painter.setRenderHint(QPainter.Antialiasing, True)
    painter.setRenderHint(QPainter.SmoothPixmapTransform, True)
    renderer.render(painter)
    painter.end()
    return pixmap


def _build_svg_icon(svg_path: Path) -> QIcon:
    icon = QIcon()
    for size in (32, 64, 128):
        pm = _render_svg_pixmap(svg_path, size)
        if pm is not None:
            icon.addPixmap(pm)
    return icon


def _find_custom_hero(project_root: Path, theme: Literal["light", "dark"]) -> Path | None:
    custom_dir = project_root / "assets" / "custom"
    if not custom_dir.is_dir():
        return None
    stem = f"hero_{theme}"
    for ext in CUSTOM_HERO_EXTENSIONS:
        candidate = custom_dir / f"{stem}{ext}"
        if candidate.is_file():
            return candidate
    return None


def _find_shared_custom_hero(project_root: Path) -> Path | None:
    custom_dir = project_root / "assets" / "custom"
    if not custom_dir.is_dir():
        return None
    for ext in CUSTOM_HERO_EXTENSIONS:
        candidate = custom_dir / f"hero{ext}"
        if candidate.is_file():
            return candidate
    return None


def install_custom_hero_file(
    project_root: Path,
    theme: Literal["light", "dark"],
    source_path: Path,
) -> Path:
    """Copy a user-selected image into assets/custom/hero_{theme}{ext}, replacing old extensions."""
    if theme not in ("light", "dark"):
        raise ValueError(f"Unsupported theme: {theme}")

    src = Path(source_path)
    if not src.is_file():
        raise ValueError(f"立绘文件不存在：{src}")

    ext_lower = src.suffix.lower()
    if ext_lower not in CUSTOM_HERO_EXTENSIONS:
        allowed = ", ".join(CUSTOM_HERO_EXTENSIONS)
        raise ValueError(f"不支持的图片格式 {ext_lower or '(无后缀)'}，请选择：{allowed}")

    custom_dir = Path(project_root) / "assets" / "custom"
    custom_dir.mkdir(parents=True, exist_ok=True)
    dest = custom_dir / f"hero_{theme}{ext_lower}"

    for ext in CUSTOM_HERO_EXTENSIONS:
        old_candidate = custom_dir / f"hero_{theme}{ext}"
        if old_candidate.is_file() and old_candidate.resolve() != dest.resolve():
            old_candidate.unlink()

    if src.resolve() != dest.resolve():
        shutil.copy2(src, dest)
    return dest


def clear_custom_hero_files(project_root: Path) -> int:
    """Delete hero_light.*, hero_dark.*, and hero.* overrides in assets/custom/."""
    custom_dir = Path(project_root) / "assets" / "custom"
    if not custom_dir.is_dir():
        return 0

    deleted = 0
    for stem in ("hero_light", "hero_dark", "hero"):
        for ext in CUSTOM_HERO_EXTENSIONS:
            candidate = custom_dir / f"{stem}{ext}"
            if candidate.is_file():
                candidate.unlink()
                deleted += 1
    return deleted


def _parse_lines(text: str, fallback: list[str]) -> list[str]:
    lines = [line.strip() for line in text.splitlines() if line.strip()]
    return lines if lines else list(fallback)


def _format_seconds(ms: int) -> str:
    return f"{ms / 1000.0:.1f} 秒"


def _set_dynamic_prop(widget: QWidget, name: str, value: object) -> None:
    widget.setProperty(name, value)
    style = widget.style()
    if style is not None:
        style.unpolish(widget)
        style.polish(widget)


class _ModernCheckBox(QCheckBox):
    """QCheckBox rendered with a crisp rounded indigo box and painted white checkmark."""

    def __init__(self, text: str, parent: QWidget | None = None) -> None:
        super().__init__(text, parent)
        self.setCursor(Qt.PointingHandCursor)
        self.setSizePolicy(QSizePolicy.Minimum, QSizePolicy.Fixed)

    def _label_font(self) -> QFont:
        font = QFont(self.font())
        font.setWeight(QFont.DemiBold)
        return font

    def paintEvent(self, event: QPaintEvent) -> None:  # noqa: N802
        del event
        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing, True)

        box_size = 18
        y = (self.height() - box_size) / 2.0
        box_rect_x = 1.0

        checked = self.isChecked()
        hovered = self.underMouse()
        path = QPainterPath()
        path.addRoundedRect(box_rect_x, y, box_size, box_size, 5.5, 5.5)

        if checked:
            fill = QColor("#4338CA" if hovered else "#4F46E5")
            painter.fillPath(path, fill)
            painter.setPen(QPen(fill, 1.4))
            painter.drawPath(path)

            tick_pen = QPen(QColor("#FFFFFF"), 2.1, Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin)
            painter.setPen(tick_pen)
            tick = QPainterPath()
            tick.moveTo(box_rect_x + 4.8, y + 9.4)
            tick.lineTo(box_rect_x + 7.9, y + 12.6)
            tick.lineTo(box_rect_x + 13.4, y + 5.9)
            painter.drawPath(tick)
        else:
            painter.fillPath(path, QColor("#FFFFFF" if hovered else "#FAF9FE"))
            border = QColor("#6366F1" if hovered else "#C4C0DD")
            painter.setPen(QPen(border, 1.5))
            painter.drawPath(path)

        text_x = int(box_rect_x + box_size + 9)
        painter.setPen(QColor("#2A2442"))
        painter.setFont(self._label_font())
        painter.drawText(
            text_x,
            0,
            max(0, self.width() - text_x),
            self.height(),
            int(Qt.AlignLeft | Qt.AlignVCenter),
            self.text(),
        )
        painter.end()

    def sizeHint(self) -> QSize:
        fm = QFontMetrics(self._label_font())
        width = 1 + 18 + 9 + fm.horizontalAdvance(self.text()) + 12
        height = max(26, fm.height() + 8)
        return QSize(width, height)

    def minimumSizeHint(self) -> QSize:
        return self.sizeHint()


def _make_option_card_button(
    glyph: str,
    title: str,
    description: str,
) -> tuple[QPushButton, list[QWidget]]:
    """Create a modern checkable card button containing bold title, muted hint, and check badge."""
    btn = QPushButton()
    btn.setObjectName("OptionCard")
    btn.setCheckable(True)
    btn.setCursor(Qt.PointingHandCursor)
    btn.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Fixed)
    btn.setMinimumHeight(68)

    layout = QHBoxLayout(btn)
    layout.setContentsMargins(13, 10, 13, 10)
    layout.setSpacing(11)

    glyph_lbl = QLabel(glyph)
    glyph_lbl.setObjectName("CardGlyph")
    glyph_lbl.setAlignment(Qt.AlignCenter)
    glyph_lbl.setFixedSize(36, 36)
    glyph_lbl.setAttribute(Qt.WA_TransparentForMouseEvents, True)

    text_col = QVBoxLayout()
    text_col.setContentsMargins(0, 0, 0, 0)
    text_col.setSpacing(2)

    title_lbl = QLabel(title)
    title_lbl.setObjectName("CardBtnTitle")
    title_lbl.setAttribute(Qt.WA_TransparentForMouseEvents, True)

    desc_lbl = QLabel(description)
    desc_lbl.setObjectName("CardBtnDesc")
    desc_lbl.setAttribute(Qt.WA_TransparentForMouseEvents, True)

    text_col.addWidget(title_lbl)
    text_col.addWidget(desc_lbl)

    check_dot = QLabel("✓")
    check_dot.setObjectName("CardCheckDot")
    check_dot.setAlignment(Qt.AlignCenter)
    check_dot.setFixedSize(16, 16)
    check_dot.setAttribute(Qt.WA_TransparentForMouseEvents, True)

    layout.addWidget(glyph_lbl, 0, Qt.AlignVCenter)
    layout.addLayout(text_col, 1)
    layout.addWidget(check_dot, 0, Qt.AlignTop)

    return btn, [glyph_lbl, title_lbl, desc_lbl, check_dot]


class SettingsWindow(QMainWindow):
    """Beginner-friendly visual customizer for the Antigravity startup splash."""

    def __init__(
        self,
        config_path: Path | None = None,
        project_root: Path | None = None,
        parent: QWidget | None = None,
    ) -> None:
        super().__init__(parent)
        self.project_root = (
            Path(project_root) if project_root is not None else DEFAULT_PROJECT_ROOT
        )
        self.config_path = (
            Path(config_path)
            if config_path is not None
            else self.project_root / "config.json"
        )
        self._base_config: AppConfig = load_config(self.config_path)
        self._preview_sessions: list[tuple[subprocess.Popen[bytes] | None, Path]] = []
        self._preview_temp_files: list[Path] = []
        self._option_card_labels: dict[QPushButton, list[QWidget]] = {}
        self._sweep_stale_preview_temp_files()

        self._init_window_chrome()
        self._build_ui()
        self.setStyleSheet(_QSS)
        self._wire_signals()
        self.load_from_config(self._base_config)
        self._refresh_hero_status()

    def _init_window_chrome(self) -> None:
        self.setWindowTitle("Antigravity 启动动画设置")
        self.resize(840, 760)
        self.setMinimumSize(700, 620)
        svg_path = self.project_root / "assets" / "logo" / "antigravity-gemini.svg"
        if svg_path.is_file():
            self.setWindowIcon(_build_svg_icon(svg_path))

    def _build_ui(self) -> None:
        root = QWidget()
        root.setObjectName("CentralRoot")
        self.setCentralWidget(root)

        outer = QVBoxLayout(root)
        outer.setContentsMargins(0, 0, 0, 0)
        outer.setSpacing(0)

        outer.addWidget(self._build_header_bar())

        scroll = QScrollArea()
        scroll.setObjectName("MainScroll")
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.NoFrame)
        scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        self.scroll_area = scroll

        scroll_content = QWidget()
        scroll_content.setObjectName("ScrollContent")
        cards_layout = QVBoxLayout(scroll_content)
        cards_layout.setContentsMargins(22, 18, 22, 20)
        cards_layout.setSpacing(15)

        cards_layout.addWidget(self._build_copy_card())
        cards_layout.addWidget(self._build_motion_card())
        cards_layout.addWidget(self._build_appearance_card())
        cards_layout.addStretch(1)

        scroll.setWidget(scroll_content)
        outer.addWidget(scroll, 1)
        outer.addWidget(self._build_action_bar())

    def _build_header_bar(self) -> QWidget:
        header = QWidget()
        header.setObjectName("HeaderBar")
        header.setAttribute(Qt.WA_StyledBackground, True)
        row = QHBoxLayout(header)
        row.setContentsMargins(24, 15, 24, 15)
        row.setSpacing(13)

        logo_label = QLabel()
        logo_label.setObjectName("HeaderLogo")
        logo_label.setFixedSize(46, 46)
        logo_label.setAlignment(Qt.AlignCenter)
        svg_path = self.project_root / "assets" / "logo" / "antigravity-gemini.svg"
        pm = _render_svg_pixmap(svg_path, 34)
        if pm is not None:
            logo_label.setPixmap(pm)
        else:
            logo_label.setText("✦")
        row.addWidget(logo_label)

        title_col = QVBoxLayout()
        title_col.setContentsMargins(0, 0, 0, 0)
        title_col.setSpacing(2)

        title = QLabel("Antigravity 启动动画可视化设置")
        title.setObjectName("HeaderTitle")
        subtitle = QLabel("无需改代码：输入副标题、点选动效、实时预览并一键保存")
        subtitle.setObjectName("HeaderSubtitle")
        title_col.addWidget(title)
        title_col.addWidget(subtitle)
        row.addLayout(title_col, 1)

        badge = QLabel("✦ Gemini Starlight")
        badge.setObjectName("HeaderBadge")
        row.addWidget(badge, 0, Qt.AlignVCenter)
        return header

    def _create_card(self, index_text: str, title_text: str) -> tuple[QFrame, QVBoxLayout]:
        card = QFrame()
        card.setObjectName("SectionCard")
        layout = QVBoxLayout(card)
        layout.setContentsMargins(18, 16, 18, 16)
        layout.setSpacing(12)

        head = QHBoxLayout()
        head.setContentsMargins(0, 0, 0, 0)
        head.setSpacing(8)

        idx = QLabel(index_text)
        idx.setObjectName("CardIndex")
        title = QLabel(title_text)
        title.setObjectName("CardTitle")
        head.addWidget(idx)
        head.addWidget(title)
        head.addStretch(1)
        layout.addLayout(head)
        return card, layout

    def _build_copy_card(self) -> QFrame:
        card, layout = self._create_card("01", "标题与副标题文案")

        title_lbl = QLabel("主标题")
        title_lbl.setObjectName("FieldLabel")
        self.brand_title_edit = QLineEdit()
        self.brand_title_edit.setPlaceholderText("Antigravity")
        layout.addWidget(title_lbl)
        layout.addWidget(self.brand_title_edit)

        quotes_row = QHBoxLayout()
        quotes_row.setSpacing(14)

        light_col = QVBoxLayout()
        light_col.setSpacing(5)
        light_head = QHBoxLayout()
        light_lbl = QLabel("亮色模式副标题")
        light_lbl.setObjectName("FieldLabel")
        light_hint = QLabel("每行一句 · 留 1 行即固定显示")
        light_hint.setObjectName("FieldHint")
        light_head.addWidget(light_lbl)
        light_head.addStretch(1)
        light_head.addWidget(light_hint)
        self.light_quotes_edit = QPlainTextEdit()
        self.light_quotes_edit.setPlaceholderText("每行一句，例如：Where logic meets starlight.")
        self.light_quotes_edit.setFixedHeight(94)
        light_col.addLayout(light_head)
        light_col.addWidget(self.light_quotes_edit)

        dark_col = QVBoxLayout()
        dark_col.setSpacing(5)
        dark_head = QHBoxLayout()
        dark_lbl = QLabel("暗色模式副标题")
        dark_lbl.setObjectName("FieldLabel")
        dark_hint = QLabel("每行一句 · 随机轮换")
        dark_hint.setObjectName("FieldHint")
        dark_head.addWidget(dark_lbl)
        dark_head.addStretch(1)
        dark_head.addWidget(dark_hint)
        self.dark_quotes_edit = QPlainTextEdit()
        self.dark_quotes_edit.setPlaceholderText("每行一句，例如：Beyond gravity, coded in starlight.")
        self.dark_quotes_edit.setFixedHeight(94)
        dark_col.addLayout(dark_head)
        dark_col.addWidget(self.dark_quotes_edit)

        quotes_row.addLayout(light_col, 1)
        quotes_row.addLayout(dark_col, 1)
        layout.addLayout(quotes_row)

        cap_head = QHBoxLayout()
        cap_lbl = QLabel("左下角 ✦ Gemini 贴纸气泡文案")
        cap_lbl.setObjectName("FieldLabel")
        cap_hint = QLabel("每行一句 · 随机轮换")
        cap_hint.setObjectName("FieldHint")
        cap_head.addWidget(cap_lbl)
        cap_head.addStretch(1)
        cap_head.addWidget(cap_hint)
        self.sticker_captions_edit = QPlainTextEdit()
        self.sticker_captions_edit.setPlaceholderText("每行一句，例如：正在唤醒双子星...")
        self.sticker_captions_edit.setFixedHeight(106)
        layout.addLayout(cap_head)
        layout.addWidget(self.sticker_captions_edit)

        return card

    def _build_motion_card(self) -> QFrame:
        card, layout = self._create_card("02", "动效风格一键选择")

        scene_lbl = QLabel("场景动效")
        scene_lbl.setObjectName("SubSectionLabel")
        layout.addWidget(scene_lbl)

        self.animation_group = QButtonGroup(self)
        self.animation_group.setExclusive(True)
        self.animation_buttons: dict[str, QPushButton] = {}

        scene_grid = QGridLayout()
        scene_grid.setHorizontalSpacing(11)
        scene_grid.setVerticalSpacing(11)
        for idx, (preset, glyph, name, desc) in enumerate(_ANIMATION_PRESET_META):
            btn, labels = _make_option_card_button(glyph, name, desc)
            self.animation_group.addButton(btn)
            self.animation_buttons[preset] = btn
            self._option_card_labels[btn] = labels
            scene_grid.addWidget(btn, idx // 2, idx % 2)
        layout.addLayout(scene_grid)

        sub_lbl = QLabel("副标题入场动效")
        sub_lbl.setObjectName("SubSectionLabel")
        layout.addWidget(sub_lbl)

        self.subtitle_effect_group = QButtonGroup(self)
        self.subtitle_effect_group.setExclusive(True)
        self.subtitle_effect_buttons: dict[str, QPushButton] = {}

        sub_row = QHBoxLayout()
        sub_row.setSpacing(11)
        for effect, glyph, name, desc in _SUBTITLE_EFFECT_META:
            btn, labels = _make_option_card_button(glyph, name, desc)
            self.subtitle_effect_group.addButton(btn)
            self.subtitle_effect_buttons[effect] = btn
            self._option_card_labels[btn] = labels
            sub_row.addWidget(btn, 1)
        layout.addLayout(sub_row)

        return card

    def _build_appearance_card(self) -> QFrame:
        card, layout = self._create_card("03", "外观、时长、音效与自定义立绘")

        # Engine & Theme row
        mode_grid = QGridLayout()
        mode_grid.setHorizontalSpacing(18)
        mode_grid.setVerticalSpacing(6)

        engine_lbl = QLabel("渲染引擎")
        engine_lbl.setObjectName("FieldLabel")
        theme_lbl = QLabel("主题模式")
        theme_lbl.setObjectName("FieldLabel")
        mode_grid.addWidget(engine_lbl, 0, 0)
        mode_grid.addWidget(theme_lbl, 0, 1)

        self.engine_group = QButtonGroup(self)
        self.engine_group.setExclusive(True)
        self.engine_buttons: dict[str, QPushButton] = {}
        engine_row = QHBoxLayout()
        engine_row.setSpacing(7)
        for key, label in _ENGINE_META:
            btn = QPushButton(label)
            btn.setObjectName("SegmentBtn")
            btn.setCheckable(True)
            btn.setCursor(Qt.PointingHandCursor)
            self.engine_group.addButton(btn)
            self.engine_buttons[key] = btn
            engine_row.addWidget(btn, 1)
        mode_grid.addLayout(engine_row, 1, 0)

        self.theme_group = QButtonGroup(self)
        self.theme_group.setExclusive(True)
        self.theme_buttons: dict[str, QPushButton] = {}
        theme_row = QHBoxLayout()
        theme_row.setSpacing(7)
        for key, label in _THEME_META:
            btn = QPushButton(label)
            btn.setObjectName("SegmentBtn")
            btn.setCheckable(True)
            btn.setCursor(Qt.PointingHandCursor)
            self.theme_group.addButton(btn)
            self.theme_buttons[key] = btn
            theme_row.addWidget(btn, 1)
        mode_grid.addLayout(theme_row, 1, 1)

        mode_grid.setColumnStretch(0, 2)
        mode_grid.setColumnStretch(1, 3)
        layout.addLayout(mode_grid)

        # Durations row
        dur_row = QHBoxLayout()
        dur_row.setSpacing(20)

        min_col = QVBoxLayout()
        min_col.setSpacing(6)
        min_head = QHBoxLayout()
        min_lbl = QLabel("最短停留时长")
        min_lbl.setObjectName("FieldLabel")
        self.min_duration_label = QLabel("2.8 秒")
        self.min_duration_label.setObjectName("ValuePill")
        min_head.addWidget(min_lbl)
        min_head.addStretch(1)
        min_head.addWidget(self.min_duration_label)
        self.min_duration_slider = QSlider(Qt.Horizontal)
        self.min_duration_slider.setRange(800, 6000)
        self.min_duration_slider.setSingleStep(100)
        self.min_duration_slider.setPageStep(200)
        min_col.addLayout(min_head)
        min_col.addWidget(self.min_duration_slider)

        max_col = QVBoxLayout()
        max_col.setSpacing(6)
        max_head = QHBoxLayout()
        max_lbl = QLabel("最长兜底时长")
        max_lbl.setObjectName("FieldLabel")
        self.max_duration_label = QLabel("4.2 秒")
        self.max_duration_label.setObjectName("ValuePill")
        max_head.addWidget(max_lbl)
        max_head.addStretch(1)
        max_head.addWidget(self.max_duration_label)
        self.max_duration_slider = QSlider(Qt.Horizontal)
        self.max_duration_slider.setRange(1500, 8000)
        self.max_duration_slider.setSingleStep(100)
        self.max_duration_slider.setPageStep(200)
        max_col.addLayout(max_head)
        max_col.addWidget(self.max_duration_slider)

        dur_row.addLayout(min_col, 1)
        dur_row.addLayout(max_col, 1)
        layout.addLayout(dur_row)

        # Hero fade-in duration row (starts from 0.0s)
        hero_fade_col = QVBoxLayout()
        hero_fade_col.setSpacing(6)
        hero_fade_head = QHBoxLayout()
        hero_fade_head.setSpacing(8)
        hero_fade_lbl = QLabel("立绘淡入时间")
        hero_fade_lbl.setObjectName("FieldLabel")
        hero_fade_hint = QLabel("从 0.0 秒开始 · 0.0 秒为立即显示")
        hero_fade_hint.setObjectName("FieldHint")
        self.hero_fade_in_label = QLabel(_format_seconds(AppConfig().hero_fade_in_ms))
        self.hero_fade_in_label.setObjectName("ValuePill")
        hero_fade_head.addWidget(hero_fade_lbl)
        hero_fade_head.addWidget(hero_fade_hint)
        hero_fade_head.addStretch(1)
        hero_fade_head.addWidget(self.hero_fade_in_label)
        self.hero_fade_in_slider = QSlider(Qt.Horizontal)
        self.hero_fade_in_slider.setRange(0, 3000)
        self.hero_fade_in_slider.setSingleStep(100)
        self.hero_fade_in_slider.setPageStep(200)
        hero_fade_col.addLayout(hero_fade_head)
        hero_fade_col.addWidget(self.hero_fade_in_slider)
        layout.addLayout(hero_fade_col)

        # Sound & Sticker row
        toggle_row = QHBoxLayout()
        toggle_row.setSpacing(10)

        self.sound_checkbox = _ModernCheckBox("播放启动星铃音效")
        self.volume_slider = QSlider(Qt.Horizontal)
        self.volume_slider.setRange(0, 100)
        self.volume_slider.setMinimumWidth(110)
        self.volume_slider.setMaximumWidth(190)
        self.volume_label = QLabel("45%")
        self.volume_label.setObjectName("ValuePill")
        self.volume_label.setMinimumWidth(48)
        self.volume_label.setAlignment(Qt.AlignCenter)

        self.sticker_checkbox = _ModernCheckBox("显示左下角 ✦ Gemini 贴纸")

        toggle_row.addWidget(self.sound_checkbox)
        toggle_row.addWidget(self.volume_slider, 1)
        toggle_row.addWidget(self.volume_label)
        toggle_row.addSpacing(10)
        toggle_row.addStretch(1)
        toggle_row.addWidget(self.sticker_checkbox)
        layout.addLayout(toggle_row)

        divider = QFrame()
        divider.setObjectName("InnerDivider")
        layout.addWidget(divider)

        # Custom hero artwork row
        hero_head = QHBoxLayout()
        hero_head.setSpacing(10)
        hero_lbl = QLabel("自定义主立绘")
        hero_lbl.setObjectName("FieldLabel")
        self.hero_status_label = QLabel("当前立绘：默认星河立绘")
        self.hero_status_label.setObjectName("HeroStatus")
        hero_head.addWidget(hero_lbl)
        hero_head.addWidget(self.hero_status_label, 1)
        layout.addLayout(hero_head)

        hero_btns = QHBoxLayout()
        hero_btns.setSpacing(10)
        self.pick_light_hero_btn = QPushButton("更换亮色立绘")
        self.pick_light_hero_btn.setObjectName("GhostBtn")
        self.pick_light_hero_btn.setCursor(Qt.PointingHandCursor)

        self.pick_dark_hero_btn = QPushButton("更换暗色立绘")
        self.pick_dark_hero_btn.setObjectName("GhostBtn")
        self.pick_dark_hero_btn.setCursor(Qt.PointingHandCursor)

        self.clear_hero_btn = QPushButton("还原默认立绘")
        self.clear_hero_btn.setObjectName("DangerGhostBtn")
        self.clear_hero_btn.setCursor(Qt.PointingHandCursor)

        hero_hint = QLabel("支持 PNG / WebP / JPG")
        hero_hint.setObjectName("FieldHint")

        hero_btns.addWidget(self.pick_light_hero_btn)
        hero_btns.addWidget(self.pick_dark_hero_btn)
        hero_btns.addWidget(self.clear_hero_btn)
        hero_btns.addStretch(1)
        hero_btns.addWidget(hero_hint)
        layout.addLayout(hero_btns)

        return card

    def _build_action_bar(self) -> QWidget:
        bar = QWidget()
        bar.setObjectName("ActionBar")
        bar.setAttribute(Qt.WA_StyledBackground, True)
        row = QHBoxLayout(bar)
        row.setContentsMargins(22, 12, 22, 13)
        row.setSpacing(10)

        self.preview_light_btn = QPushButton("预览亮色")
        self.preview_light_btn.setObjectName("ActionSecondary")
        self.preview_light_btn.setCursor(Qt.PointingHandCursor)

        self.preview_dark_btn = QPushButton("预览暗色")
        self.preview_dark_btn.setObjectName("ActionSecondary")
        self.preview_dark_btn.setCursor(Qt.PointingHandCursor)

        self.reset_btn = QPushButton("恢复默认")
        self.reset_btn.setObjectName("ActionReset")
        self.reset_btn.setCursor(Qt.PointingHandCursor)

        self.status_label = QLabel("准备就绪")
        self.status_label.setObjectName("StatusLabel")
        self.status_label.setAlignment(Qt.AlignCenter)
        self.status_label.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Preferred)

        self.save_btn = QPushButton("保存配置")
        self.save_btn.setObjectName("PrimaryBtn")
        self.save_btn.setCursor(Qt.PointingHandCursor)
        self.save_btn.setMinimumSize(QSize(112, 38))

        row.addWidget(self.preview_light_btn)
        row.addWidget(self.preview_dark_btn)
        row.addWidget(self.reset_btn)
        row.addWidget(self.status_label, 1)
        row.addWidget(self.save_btn)
        return bar

    def _wire_signals(self) -> None:
        for btn in self._option_card_labels:
            btn.toggled.connect(lambda checked, b=btn: self._sync_option_card_style(b, checked))

        self.min_duration_slider.valueChanged.connect(self._on_min_duration_changed)
        self.max_duration_slider.valueChanged.connect(self._on_max_duration_changed)
        self.hero_fade_in_slider.valueChanged.connect(
            lambda v: self.hero_fade_in_label.setText(_format_seconds(v))
        )
        self.volume_slider.valueChanged.connect(
            lambda v: self.volume_label.setText(f"{v}%")
        )
        self.sound_checkbox.toggled.connect(self.volume_slider.setEnabled)

        self.pick_light_hero_btn.clicked.connect(lambda: self._on_pick_hero("light"))
        self.pick_dark_hero_btn.clicked.connect(lambda: self._on_pick_hero("dark"))
        self.clear_hero_btn.clicked.connect(self._on_clear_heroes)

        self.preview_light_btn.clicked.connect(lambda: self.launch_preview("light"))
        self.preview_dark_btn.clicked.connect(lambda: self.launch_preview("dark"))
        self.reset_btn.clicked.connect(self.reset_defaults)
        self.save_btn.clicked.connect(self.save)

    def _sync_option_card_style(self, btn: QPushButton, checked: bool) -> None:
        selected_val = "true" if checked else "false"
        for child in self._option_card_labels.get(btn, ()):
            _set_dynamic_prop(child, "selected", selected_val)

    def _set_status(self, message: str, tone: str = "neutral") -> None:
        self.status_label.setText(message)
        _set_dynamic_prop(self.status_label, "tone", tone)

    def _on_min_duration_changed(self, value: int) -> None:
        self.min_duration_label.setText(_format_seconds(value))
        if self.max_duration_slider.value() < value:
            self.max_duration_slider.blockSignals(True)
            self.max_duration_slider.setValue(value)
            self.max_duration_slider.blockSignals(False)
            self.max_duration_label.setText(_format_seconds(value))

    def _on_max_duration_changed(self, value: int) -> None:
        self.max_duration_label.setText(_format_seconds(value))
        if self.min_duration_slider.value() > value:
            self.min_duration_slider.blockSignals(True)
            self.min_duration_slider.setValue(value)
            self.min_duration_slider.blockSignals(False)
            self.min_duration_label.setText(_format_seconds(value))

    def _refresh_hero_status(self) -> None:
        light_hero = _find_custom_hero(self.project_root, "light")
        dark_hero = _find_custom_hero(self.project_root, "dark")
        shared_hero = _find_shared_custom_hero(self.project_root)

        if light_hero and dark_hero:
            text = f"当前立绘：亮色自定义 ({light_hero.name}) · 暗色自定义 ({dark_hero.name})"
        elif light_hero:
            text = f"当前立绘：亮色自定义 ({light_hero.name}) · 暗色使用默认"
        elif dark_hero:
            text = f"当前立绘：亮色使用默认 · 暗色自定义 ({dark_hero.name})"
        elif shared_hero:
            text = f"当前立绘：通用自定义 ({shared_hero.name})"
        else:
            text = "当前立绘：默认星河立绘"
        self.hero_status_label.setText(text)

    def _on_pick_hero(self, theme: Literal["light", "dark"]) -> None:
        theme_label = "亮色" if theme == "light" else "暗色"
        selected, _ = QFileDialog.getOpenFileName(
            self,
            f"选择{theme_label}模式主立绘",
            str(self.project_root),
            "Images (*.png *.webp *.jpg *.jpeg)",
        )
        if not selected:
            return
        try:
            dest = self.install_custom_hero(theme, Path(selected))
        except (OSError, ValueError) as exc:
            self._set_status(f"更换立绘失败：{exc}", "error")
            return
        self._set_status(f"已应用{theme_label}自定义立绘：{dest.name}", "success")

    def _on_clear_heroes(self) -> None:
        try:
            count = self.clear_custom_heroes()
        except OSError as exc:
            self._set_status(f"还原默认立绘失败：{exc}", "error")
            return
        if count > 0:
            self._set_status(f"已移除 {count} 张自定义立绘，恢复默认画面", "success")
        else:
            self._set_status("当前已在使用默认立绘", "info")

    def install_custom_hero(self, theme: Literal["light", "dark"], src_path: Path) -> Path:
        """Install a custom hero image for the specified theme and update UI status."""
        dest = install_custom_hero_file(self.project_root, theme, src_path)
        self._refresh_hero_status()
        return dest

    def clear_custom_heroes(self) -> int:
        """Remove custom hero overrides and update UI status."""
        removed = clear_custom_hero_files(self.project_root)
        self._refresh_hero_status()
        return removed

    def load_from_config(self, cfg: AppConfig) -> None:
        """Populate every control in the window from an AppConfig instance."""
        self.brand_title_edit.setText(cfg.brand_title)
        self.light_quotes_edit.setPlainText("\n".join(cfg.quotes.get("light", [])))
        self.dark_quotes_edit.setPlainText("\n".join(cfg.quotes.get("dark", [])))
        self.sticker_captions_edit.setPlainText("\n".join(cfg.sticker_captions))

        anim_key = (
            cfg.animation_preset if cfg.animation_preset in VALID_ANIMATION_PRESETS else "starlight"
        )
        self.animation_buttons[anim_key].setChecked(True)

        sub_key = (
            cfg.subtitle_effect if cfg.subtitle_effect in VALID_SUBTITLE_EFFECTS else "fade_up"
        )
        self.subtitle_effect_buttons[sub_key].setChecked(True)

        for btn in self._option_card_labels:
            self._sync_option_card_style(btn, btn.isChecked())

        engine_key = cfg.renderer if cfg.renderer in self.engine_buttons else "native"
        self.engine_buttons[engine_key].setChecked(True)

        theme_key = cfg.theme if cfg.theme in self.theme_buttons else "auto"
        self.theme_buttons[theme_key].setChecked(True)

        min_val = max(
            self.min_duration_slider.minimum(),
            min(self.min_duration_slider.maximum(), int(cfg.min_duration_ms)),
        )
        max_val = max(
            min_val,
            max(
                self.max_duration_slider.minimum(),
                min(self.max_duration_slider.maximum(), int(cfg.max_duration_ms)),
            ),
        )
        self.min_duration_slider.blockSignals(True)
        self.max_duration_slider.blockSignals(True)
        self.min_duration_slider.setValue(min_val)
        self.max_duration_slider.setValue(max_val)
        self.min_duration_slider.blockSignals(False)
        self.max_duration_slider.blockSignals(False)
        self.min_duration_label.setText(_format_seconds(min_val))
        self.max_duration_label.setText(_format_seconds(max_val))

        hero_fade_val = max(
            self.hero_fade_in_slider.minimum(),
            min(self.hero_fade_in_slider.maximum(), int(cfg.hero_fade_in_ms)),
        )
        self.hero_fade_in_slider.blockSignals(True)
        self.hero_fade_in_slider.setValue(hero_fade_val)
        self.hero_fade_in_slider.blockSignals(False)
        self.hero_fade_in_label.setText(_format_seconds(hero_fade_val))

        self.sound_checkbox.setChecked(bool(cfg.sound_enabled))
        vol_pct = max(0, min(100, round(float(cfg.sound_volume) * 100)))
        self.volume_slider.setValue(vol_pct)
        self.volume_slider.setEnabled(bool(cfg.sound_enabled))
        self.volume_label.setText(f"{vol_pct}%")

        self.sticker_checkbox.setChecked(bool(cfg.sticker_enabled))

    def _selected_key(self, mapping: dict[str, QPushButton], fallback: str) -> str:
        for key, btn in mapping.items():
            if btn.isChecked():
                return key
        return fallback

    def build_config(self) -> AppConfig:
        """Read current UI controls into an AppConfig, preserving non-UI base fields."""
        defaults = AppConfig()
        brand_title = self.brand_title_edit.text().strip() or defaults.brand_title
        light_quotes = _parse_lines(self.light_quotes_edit.toPlainText(), defaults.quotes["light"])
        dark_quotes = _parse_lines(self.dark_quotes_edit.toPlainText(), defaults.quotes["dark"])
        sticker_captions = _parse_lines(
            self.sticker_captions_edit.toPlainText(), defaults.sticker_captions
        )

        animation_preset = self._selected_key(
            self.animation_buttons, defaults.animation_preset
        )
        subtitle_effect = self._selected_key(
            self.subtitle_effect_buttons, defaults.subtitle_effect
        )
        renderer = self._selected_key(self.engine_buttons, defaults.renderer)
        theme = self._selected_key(self.theme_buttons, defaults.theme)

        min_ms = int(self.min_duration_slider.value())
        max_ms = max(min_ms, int(self.max_duration_slider.value()))

        return AppConfig(
            renderer=renderer,  # type: ignore[arg-type]
            theme=theme,  # type: ignore[arg-type]
            min_duration_ms=min_ms,
            max_duration_ms=max_ms,
            fade_in_ms=self._base_config.fade_in_ms,
            fade_out_ms=self._base_config.fade_out_ms,
            hero_fade_in_ms=int(self.hero_fade_in_slider.value()),
            sound_enabled=self.sound_checkbox.isChecked(),
            sound_volume=round(self.volume_slider.value() / 100.0, 2),
            sticker_enabled=self.sticker_checkbox.isChecked(),
            antigravity_exe=self._base_config.antigravity_exe,
            antigravity_args=list(self._base_config.antigravity_args),
            inherit_shortcut_args=self._base_config.inherit_shortcut_args,
            brand_title=brand_title,
            quotes={"light": light_quotes, "dark": dark_quotes},
            sticker_captions=sticker_captions,
            animation_preset=animation_preset,  # type: ignore[arg-type]
            subtitle_effect=subtitle_effect,  # type: ignore[arg-type]
        )

    def save(self) -> bool:
        """Atomically persist current UI settings to config.json."""
        cfg = self.build_config()
        try:
            save_config(self.config_path, cfg)
        except OSError as exc:
            self._set_status(f"保存失败：{exc}", "error")
            return False
        self._base_config = cfg
        self._set_status("已保存到 config.json，下次启动立即生效", "success")
        return True

    def reset_defaults(self) -> None:
        """Restore visual defaults into UI while preserving Antigravity launch path and args."""
        defaults = AppConfig()
        preserved = AppConfig(
            renderer=defaults.renderer,
            theme=defaults.theme,
            min_duration_ms=defaults.min_duration_ms,
            max_duration_ms=defaults.max_duration_ms,
            fade_in_ms=defaults.fade_in_ms,
            fade_out_ms=defaults.fade_out_ms,
            hero_fade_in_ms=defaults.hero_fade_in_ms,
            sound_enabled=defaults.sound_enabled,
            sound_volume=defaults.sound_volume,
            sticker_enabled=defaults.sticker_enabled,
            antigravity_exe=self._base_config.antigravity_exe,
            antigravity_args=list(self._base_config.antigravity_args),
            inherit_shortcut_args=self._base_config.inherit_shortcut_args,
            brand_title=defaults.brand_title,
            quotes={
                "light": list(defaults.quotes["light"]),
                "dark": list(defaults.quotes["dark"]),
            },
            sticker_captions=list(defaults.sticker_captions),
            animation_preset=defaults.animation_preset,
            subtitle_effect=defaults.subtitle_effect,
        )
        self._base_config = preserved
        self.load_from_config(preserved)
        self._set_status("已恢复默认设置（点击「保存配置」写入磁盘）", "info")

    def build_preview_command(
        self,
        theme: Literal["light", "dark"],
        temp_config_path: Path,
    ) -> list[str]:
        """Build the CLI command line used to launch a fullscreen splash preview."""
        return [
            sys.executable,
            "-m",
            "src.cli",
            "--config",
            str(temp_config_path),
            "--theme",
            theme,
            "--preview",
        ]

    @staticmethod
    def _sweep_stale_preview_temp_files(
        max_age_seconds: float = 600.0,
        temp_dir: Path | None = None,
    ) -> None:
        """Best-effort cleanup of abandoned preview draft files older than 10 minutes."""
        try:
            target_dir = temp_dir if temp_dir is not None else Path(tempfile.gettempdir())
            cutoff = time.time() - max_age_seconds
            for path in target_dir.glob("ag_splash_preview_*.json"):
                try:
                    if path.is_file() and path.stat().st_mtime < cutoff:
                        path.unlink(missing_ok=True)
                except OSError:
                    pass
        except OSError:
            pass

    def launch_preview(
        self,
        theme: Literal["light", "dark"],
    ) -> subprocess.Popen[bytes] | None:
        """Write current unsaved draft to a temp JSON and spawn a fullscreen splash preview."""
        tmp_path: Path | None = None
        try:
            with tempfile.NamedTemporaryFile(
                prefix="ag_splash_preview_",
                suffix=".json",
                delete=False,
            ) as tmp_file:
                tmp_path = Path(tmp_file.name)
            save_config(tmp_path, self.build_config())

            cmd = self.build_preview_command(theme, tmp_path)
            creationflags = getattr(subprocess, "CREATE_NO_WINDOW", 0) if os.name == "nt" else 0
            proc = subprocess.Popen(
                cmd,
                cwd=str(self.project_root),
                creationflags=creationflags,
            )
            self._preview_sessions.append((proc, tmp_path))
            self._preview_temp_files.append(tmp_path)
            theme_text = "亮色" if theme == "light" else "暗色"
            self._set_status(f"正在启动{theme_text}全屏预览...", "info")
            return proc
        except OSError as exc:
            if tmp_path is not None:
                tmp_path.unlink(missing_ok=True)
                self._preview_sessions = [
                    (p, path) for p, path in self._preview_sessions if path != tmp_path
                ]
                if tmp_path in self._preview_temp_files:
                    self._preview_temp_files.remove(tmp_path)
            self._set_status(f"启动预览失败：{exc}", "error")
            return None

    def _cleanup_preview_temp_files(self) -> None:
        remaining_sessions: list[tuple[subprocess.Popen[bytes] | None, Path]] = []
        session_paths: set[Path] = set()
        for proc, path in self._preview_sessions:
            session_paths.add(path)
            if proc is not None and proc.poll() is None:
                remaining_sessions.append((proc, path))
                continue
            try:
                path.unlink(missing_ok=True)
            except OSError:
                pass

        for path in self._preview_temp_files:
            if path in session_paths:
                continue
            try:
                path.unlink(missing_ok=True)
            except OSError:
                pass

        self._preview_sessions = remaining_sessions
        self._preview_temp_files = [path for _, path in remaining_sessions]

    def closeEvent(self, event: QCloseEvent) -> None:  # noqa: N802
        self._cleanup_preview_temp_files()
        super().closeEvent(event)


def _build_arg_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="antigravity-splash-settings",
        description="Visual customizer for the Antigravity Gemini Starlight startup splash.",
    )
    parser.add_argument(
        "--config",
        type=Path,
        default=None,
        help="Optional path to config JSON file.",
    )
    parser.add_argument(
        "--screenshot",
        type=Path,
        default=None,
        help="Optional PNG path to capture window preview and exit.",
    )
    return parser


def run_settings_ui(
    config_path: Path | None = None,
    screenshot_path: Path | None = None,
) -> int:
    """Launch the PyQt5 desktop customizer window."""
    existing_app = QApplication.instance()
    if existing_app is None:
        QApplication.setAttribute(Qt.AA_EnableHighDpiScaling, True)
        QApplication.setAttribute(Qt.AA_UseHighDpiPixmaps, True)
        app = QApplication(sys.argv[:1])
    else:
        app = existing_app  # type: ignore[assignment]

    if os.name == "nt":
        app.setFont(QFont("Microsoft YaHei UI", 10))

    win = SettingsWindow(config_path=config_path)
    win.show()

    if screenshot_path is not None:
        target = Path(screenshot_path)
        target.parent.mkdir(parents=True, exist_ok=True)

        def _capture_and_quit() -> None:
            win.grab().save(str(target), "PNG")
            win.close()
            app.quit()

        QTimer.singleShot(300, _capture_and_quit)

    return int(app.exec_())


def main(argv: list[str] | None = None) -> int:
    parser = _build_arg_parser()
    args = parser.parse_args(argv)
    return run_settings_ui(config_path=args.config, screenshot_path=args.screenshot)


if __name__ == "__main__":
    raise SystemExit(main())
