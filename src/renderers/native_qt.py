from __future__ import annotations

import math
import random
from dataclasses import dataclass
from pathlib import Path
from typing import NamedTuple

from PyQt5.QtCore import (
    QElapsedTimer,
    QPointF,
    QRectF,
    QSizeF,
    Qt,
    QTimer,
)
from PyQt5.QtGui import (
    QBrush,
    QColor,
    QCursor,
    QFont,
    QFontMetricsF,
    QGuiApplication,
    QImage,
    QKeyEvent,
    QLinearGradient,
    QMouseEvent,
    QPainter,
    QPainterPath,
    QPaintEvent,
    QPen,
    QPixmap,
    QRadialGradient,
)
from PyQt5.QtSvg import QSvgRenderer
from PyQt5.QtWidgets import QApplication, QWidget

from src.core.audio import ChimePlayer
from src.renderers.base import SplashContext


class _ThemePalette(NamedTuple):
    bg_stops: tuple[QColor, QColor, QColor]
    bloom_primary: QColor
    bloom_secondary: QColor
    wash_start: QColor
    wash_mid: QColor
    wash_end: QColor
    arc_primary: QColor
    arc_secondary: QColor
    arc_node: QColor
    logo_halo_inner: QColor
    logo_halo_outer: QColor
    logo_disc_fill: QColor
    logo_disc_border: QColor
    title_color: QColor
    title_glow: QColor
    subtitle_color: QColor
    bar_track: QColor
    pill_fill: QColor
    pill_sheen: QColor
    pill_border: QColor
    pill_shadow: QColor
    pill_shadow_soft: QColor
    pill_tag_color: QColor
    pill_caption_color: QColor
    skip_hint_color: QColor
    star_colors: tuple[QColor, ...]
    petal_colors: tuple[QColor, ...]
    mote_colors: tuple[QColor, ...]


_LIGHT_PALETTE = _ThemePalette(
    bg_stops=(QColor("#FAF8FF"), QColor("#F3EDFF"), QColor("#FFF2F7")),
    bloom_primary=QColor(165, 180, 252, 42),
    bloom_secondary=QColor(251, 207, 232, 48),
    wash_start=QColor(250, 248, 255, 84),
    wash_mid=QColor(246, 241, 255, 36),
    wash_end=QColor(246, 241, 255, 0),
    arc_primary=QColor(129, 140, 248, 42),
    arc_secondary=QColor(196, 181, 253, 34),
    arc_node=QColor(129, 140, 248, 120),
    logo_halo_inner=QColor(129, 140, 248, 74),
    logo_halo_outer=QColor(232, 121, 249, 36),
    logo_disc_fill=QColor(255, 255, 255, 218),
    logo_disc_border=QColor(129, 140, 248, 92),
    title_color=QColor("#231E45"),
    title_glow=QColor(255, 255, 255, 225),
    subtitle_color=QColor("#5B527F"),
    bar_track=QColor(129, 140, 248, 56),
    pill_fill=QColor(255, 255, 255, 202),
    pill_sheen=QColor(255, 255, 255, 92),
    pill_border=QColor(129, 140, 248, 76),
    pill_shadow=QColor(91, 82, 127, 24),
    pill_shadow_soft=QColor(129, 140, 248, 18),
    pill_tag_color=QColor("#6366F1"),
    pill_caption_color=QColor("#2E2752"),
    skip_hint_color=QColor(76, 68, 112),
    star_colors=(
        QColor("#A78BFA"),
        QColor("#818CF8"),
        QColor("#F472B6"),
        QColor("#F59E0B"),
        QColor("#93C5FD"),
    ),
    petal_colors=(
        QColor(249, 168, 212),
        QColor(244, 154, 200),
        QColor(253, 218, 236),
        QColor(221, 201, 255),
    ),
    mote_colors=(),
)

_DARK_PALETTE = _ThemePalette(
    bg_stops=(QColor("#080B1A"), QColor("#101532"), QColor("#1A1436")),
    bloom_primary=QColor(99, 102, 241, 55),
    bloom_secondary=QColor(168, 85, 247, 38),
    wash_start=QColor(9, 12, 28, 76),
    wash_mid=QColor(12, 16, 38, 34),
    wash_end=QColor(12, 16, 38, 0),
    arc_primary=QColor(165, 180, 252, 58),
    arc_secondary=QColor(192, 132, 252, 40),
    arc_node=QColor(199, 210, 254, 170),
    logo_halo_inner=QColor(99, 102, 241, 88),
    logo_halo_outer=QColor(168, 85, 247, 40),
    logo_disc_fill=QColor(22, 28, 62, 145),
    logo_disc_border=QColor(165, 180, 252, 92),
    title_color=QColor("#F5F7FF"),
    title_glow=QColor(129, 140, 248, 120),
    subtitle_color=QColor("#C7D0F8"),
    bar_track=QColor(165, 180, 252, 52),
    pill_fill=QColor(19, 24, 52, 190),
    pill_sheen=QColor(255, 255, 255, 22),
    pill_border=QColor(165, 180, 252, 78),
    pill_shadow=QColor(4, 6, 18, 95),
    pill_shadow_soft=QColor(99, 102, 241, 32),
    pill_tag_color=QColor("#A5B4FC"),
    pill_caption_color=QColor("#EEF2FF"),
    skip_hint_color=QColor(203, 213, 248),
    star_colors=(
        QColor("#BFDBFE"),
        QColor("#DDD6FE"),
        QColor("#FDE68A"),
        QColor("#FFFFFF"),
        QColor("#93C5FD"),
    ),
    petal_colors=(),
    mote_colors=(
        QColor(147, 197, 253),
        QColor(196, 181, 253),
        QColor(224, 231, 255),
        QColor(253, 230, 138),
    ),
)

_FRAME_INTERVAL_MS = 16
_READY_POLL_INTERVAL_MS = 80
_WIDESCREEN_AR_THRESHOLD = 1.35
_KEN_BURNS_MS = 1500.0
_WIDESCREEN_BLEED = 1.018
_WIDESCREEN_START_SCALE = 1.058
_WIDESCREEN_CACHE_SCALE = 1.065

_VALID_ANIMATION_PRESETS = ("starlight", "meteor", "sakura", "minimal")
_VALID_SUBTITLE_EFFECTS = ("fade_up", "typewriter", "shimmer")

_METEOR_COLORS_LIGHT: tuple[tuple[QColor, QColor, QColor], ...] = (
    # (head_core, mid_glow, tail_tint)
    (QColor("#FFFFFF"), QColor("#818CF8"), QColor("#6366F1")),
    (QColor("#F0F9FF"), QColor("#60A5FA"), QColor("#3B82F6")),
    (QColor("#FFF1F2"), QColor("#F472B6"), QColor("#EC4899")),
)
_METEOR_COLORS_DARK: tuple[tuple[QColor, QColor, QColor], ...] = (
    (QColor("#FFFFFF"), QColor("#93C5FD"), QColor("#60A5FA")),
    (QColor("#F5F3FF"), QColor("#DDD6FE"), QColor("#A78BFA")),
    (QColor("#FFFFFF"), QColor("#E0E7FF"), QColor("#818CF8")),
)
_LIGHT_METEOR_MOTE_COLORS: tuple[QColor, ...] = (
    QColor(129, 140, 248),
    QColor(244, 114, 182),
    QColor(147, 197, 253),
    QColor(196, 181, 253),
)
_SAKURA_COLORS_LIGHT: tuple[QColor, ...] = (
    QColor("#F48EC1"),
    QColor("#FCE1F0"),
    QColor("#C4B5FD"),
    QColor("#F9A8D4"),
)
_SAKURA_COLORS_DARK: tuple[QColor, ...] = (
    QColor("#F5B8E1"),
    QColor("#C4B5FD"),
    QColor("#BAE6FD"),
    QColor("#F8FAFC"),
)


@dataclass(frozen=True)
class _Petal:
    x0: float
    y0: float
    size: float
    speed_y: float
    drift_amp: float
    drift_freq: float
    phase: float
    rot_deg: float
    rot_speed: float
    color_idx: int
    alpha: float
    aspect: float
    layer: int = 1


@dataclass(frozen=True)
class _Meteor:
    start_x: float
    start_y: float
    angle_deg: float
    travel_frac: float
    tail_length: float
    width: float
    period: float
    active_dur: float
    phase: float
    color_idx: int
    alpha: float


@dataclass(frozen=True)
class _Mote:
    x0: float
    y0: float
    radius: float
    speed_y: float
    drift_x: float
    drift_freq: float
    phase: float
    twinkle_freq: float
    color_idx: int
    alpha: float


@dataclass(frozen=True)
class _Star:
    x: float
    y: float
    radius: float
    twinkle_freq: float
    phase: float
    color_idx: int
    base_alpha: float
    rot_deg: float


def _clamp01(value: float) -> float:
    return 0.0 if value <= 0.0 else (1.0 if value >= 1.0 else value)


def _ease_out_cubic(t: float) -> float:
    u = 1.0 - _clamp01(t)
    return 1.0 - u * u * u


def _ease_out_back(t: float, overshoot: float = 1.45) -> float:
    p = _clamp01(t) - 1.0
    return 1.0 + (overshoot + 1.0) * p * p * p + overshoot * p * p


def _anim_progress(elapsed_s: float, start_s: float, end_s: float) -> float:
    if end_s <= start_s:
        return 1.0 if elapsed_s >= end_s else 0.0
    return _clamp01((elapsed_s - start_s) / (end_s - start_s))


def _hero_fade_alpha(elapsed_s: float, fade_in_ms: int) -> float:
    """Compute smoothstep hero opacity in [0, 1] starting from t=0s (0ms -> instant)."""
    if fade_in_ms <= 0:
        return 1.0
    p = _clamp01((elapsed_s * 1000.0) / float(fade_in_ms))
    return p * p * (3.0 - 2.0 * p)


def _with_alpha(color: QColor, alpha_01: float) -> QColor:
    out = QColor(color)
    out.setAlpha(int(round(max(0.0, min(1.0, alpha_01)) * 255.0)))
    return out


def _with_scaled_alpha(color: QColor, factor: float) -> QColor:
    out = QColor(color)
    out.setAlpha(int(round(max(0.0, min(1.0, factor)) * color.alpha())))
    return out


def _build_four_point_star_path(radius: float, inner_ratio: float = 0.22) -> QPainterPath:
    """Create a sleek concave Gemini 4-point star centered at (0, 0)."""
    inner = radius * inner_ratio
    path = QPainterPath()
    path.moveTo(0.0, -radius)
    path.quadTo(inner * 0.45, -inner * 0.45, radius, 0.0)
    path.quadTo(inner * 0.45, inner * 0.45, 0.0, radius)
    path.quadTo(-inner * 0.45, inner * 0.45, -radius, 0.0)
    path.quadTo(-inner * 0.45, -inner * 0.45, 0.0, -radius)
    path.closeSubpath()
    return path


def _build_petal_path(length: float, width: float) -> QPainterPath:
    """Create a delicate curved sakura petal silhouette centered at (0, 0)."""
    path = QPainterPath()
    top = -length * 0.54
    bottom = length * 0.46
    notch = top + length * 0.16
    path.moveTo(0.0, bottom)
    path.cubicTo(
        width * 0.72,
        length * 0.18,
        width * 0.66,
        -length * 0.36,
        width * 0.18,
        top,
    )
    path.quadTo(0.0, notch, -width * 0.18, top)
    path.cubicTo(
        -width * 0.66,
        -length * 0.36,
        -width * 0.72,
        length * 0.18,
        0.0,
        bottom,
    )
    path.closeSubpath()
    return path


def _sample_particle_xy(rng: random.Random, avoid_face: bool = True) -> tuple[float, float]:
    """Favor open left sky and outer edges so Gemini-chan's face stays unobstructed."""
    for _ in range(8):
        if rng.random() < 0.64:
            x = rng.uniform(0.02, 0.49)
            y = rng.uniform(0.04, 0.96)
        else:
            x = rng.uniform(0.49, 0.98)
            y = rng.uniform(0.03, 0.97)
        if not avoid_face or not (0.56 <= x <= 0.87 and 0.16 <= y <= 0.56):
            return x, y
    return rng.uniform(0.03, 0.46), rng.uniform(0.06, 0.94)


def _make_font(families: list[str], pixel_size: float, weight: int, spacing: float) -> QFont:
    font = QFont()
    if hasattr(font, "setFamilies"):
        font.setFamilies(families)
    else:  # pragma: no cover - Qt < 5.13 fallback
        font.setFamily(families[0])
    font.setPixelSize(max(9, int(round(pixel_size))))
    font.setWeight(weight)
    font.setLetterSpacing(QFont.AbsoluteSpacing, spacing)
    font.setStyleStrategy(QFont.PreferAntialias)
    return font


def _render_glow_sprite(color: QColor, diameter_px: int) -> QPixmap:
    """Pre-rasterize a soft circular radial glow sprite for low-cost particle blitting."""
    size = max(8, diameter_px)
    image = QImage(size, size, QImage.Format_ARGB32_Premultiplied)
    image.fill(Qt.transparent)
    painter = QPainter(image)
    painter.setRenderHint(QPainter.Antialiasing, True)
    center = QPointF(size / 2.0, size / 2.0)
    radius = size / 2.0
    grad = QRadialGradient(center, radius)
    core = QColor(255, 255, 255, 235)
    mid = QColor(color)
    mid.setAlpha(155)
    edge = QColor(color)
    edge.setAlpha(0)
    grad.setColorAt(0.0, core)
    grad.setColorAt(0.24, mid)
    grad.setColorAt(0.62, _with_alpha(color, 0.24))
    grad.setColorAt(1.0, edge)
    painter.setPen(Qt.NoPen)
    painter.setBrush(grad)
    painter.drawEllipse(QRectF(0.0, 0.0, float(size), float(size)))
    painter.end()
    return QPixmap.fromImage(image)


def _load_image_safe(path: Path | None) -> QImage | None:
    if path is None:
        return None
    try:
        candidate = Path(path)
        if not candidate.is_file():
            return None
        image = QImage(str(candidate))
        if image.isNull() or image.width() <= 0 or image.height() <= 0:
            return None
        return image.convertToFormat(QImage.Format_ARGB32_Premultiplied)
    except Exception:
        return None


def _prepare_widescreen_hero(image: QImage, width: int, height: int, dpr: float) -> QPixmap:
    """Pre-scale and cover-crop a widescreen hero slightly oversized for gap-free Ken Burns."""
    target_w = max(1, int(math.ceil(width * _WIDESCREEN_CACHE_SCALE * dpr)))
    target_h = max(1, int(math.ceil(height * _WIDESCREEN_CACHE_SCALE * dpr)))
    scaled = image.scaled(
        target_w,
        target_h,
        Qt.KeepAspectRatioByExpanding,
        Qt.SmoothTransformation,
    )
    crop_x = max(0, (scaled.width() - target_w) // 2)
    # Bias slightly toward the top so cat ears / ahoge stay cleanly framed on tall viewports.
    crop_y = max(0, int(round((scaled.height() - target_h) * 0.22)))
    cropped = scaled.copy(crop_x, crop_y, min(target_w, scaled.width()), min(target_h, scaled.height()))
    pixmap = QPixmap.fromImage(cropped)
    pixmap.setDevicePixelRatio(dpr)
    return pixmap


def _prepare_portrait_hero(image: QImage, height: int, dpr: float) -> QPixmap:
    """Pre-scale a portrait/square hero to ~94% screen height with soft edge alpha feathering."""
    target_h = max(1, int(round(height * 0.94 * dpr)))
    scaled = image.scaledToHeight(target_h, Qt.SmoothTransformation)
    canvas = scaled.convertToFormat(QImage.Format_ARGB32_Premultiplied)
    cw, ch = float(canvas.width()), float(canvas.height())

    painter = QPainter(canvas)
    painter.setCompositionMode(QPainter.CompositionMode_DestinationIn)

    # Smooth horizontal alpha feather across the leftmost 28%.
    feather_w = max(1.0, cw * 0.28)
    left_mask = QLinearGradient(0.0, 0.0, feather_w, 0.0)
    left_mask.setColorAt(0.0, QColor(0, 0, 0, 0))
    left_mask.setColorAt(0.32, QColor(0, 0, 0, 52))
    left_mask.setColorAt(0.68, QColor(0, 0, 0, 185))
    left_mask.setColorAt(1.0, QColor(0, 0, 0, 255))
    painter.fillRect(QRectF(0.0, 0.0, cw, ch), left_mask)

    # Soft top edge fade (10%) so custom vertical art melts cleanly into the sky.
    top_fade_h = max(1.0, ch * 0.10)
    top_mask = QLinearGradient(0.0, 0.0, 0.0, top_fade_h)
    top_mask.setColorAt(0.0, QColor(0, 0, 0, 0))
    top_mask.setColorAt(0.55, QColor(0, 0, 0, 175))
    top_mask.setColorAt(1.0, QColor(0, 0, 0, 255))
    painter.fillRect(QRectF(0.0, 0.0, cw, ch), top_mask)

    # Soft right edge fade (8%) so narrow portraits never show a hard rectangular border.
    right_fade_w = max(1.0, cw * 0.08)
    right_mask = QLinearGradient(cw, 0.0, cw - right_fade_w, 0.0)
    right_mask.setColorAt(0.0, QColor(0, 0, 0, 0))
    right_mask.setColorAt(0.60, QColor(0, 0, 0, 190))
    right_mask.setColorAt(1.0, QColor(0, 0, 0, 255))
    painter.fillRect(QRectF(0.0, 0.0, cw, ch), right_mask)

    painter.end()

    pixmap = QPixmap.fromImage(canvas)
    pixmap.setDevicePixelRatio(dpr)
    return pixmap


def _prepare_logo_pixmap(path: Path | None, logical_size: float, dpr: float) -> QPixmap | None:
    """Pre-rasterize the SVG logo cleanly at physical HiDPI resolution."""
    if path is None:
        return None
    try:
        candidate = Path(path)
        if not candidate.is_file():
            return None
        renderer = QSvgRenderer(str(candidate))
        if not renderer.isValid():
            return None
        px = max(16, int(round(logical_size * dpr)))
        image = QImage(px, px, QImage.Format_ARGB32_Premultiplied)
        image.fill(Qt.transparent)
        default_size = renderer.defaultSize()
        if default_size.isEmpty() or default_size.width() <= 0 or default_size.height() <= 0:
            draw_rect = QRectF(0.0, 0.0, float(px), float(px))
        else:
            fit = QSizeF(default_size).scaled(QSizeF(px, px), Qt.KeepAspectRatio)
            draw_rect = QRectF(
                (px - fit.width()) * 0.5,
                (px - fit.height()) * 0.5,
                fit.width(),
                fit.height(),
            )
        painter = QPainter(image)
        painter.setRenderHint(QPainter.Antialiasing, True)
        painter.setRenderHint(QPainter.SmoothPixmapTransform, True)
        renderer.render(painter, draw_rect)
        painter.end()
        pixmap = QPixmap.fromImage(image)
        pixmap.setDevicePixelRatio(dpr)
        return pixmap
    except Exception:
        return None


def _prepare_sticker_pixmap(
    path: Path | None,
    max_w: float,
    max_h: float,
    dpr: float,
) -> QPixmap | None:
    image = _load_image_safe(path)
    if image is None:
        return None
    scaled = image.scaled(
        max(16, int(round(max_w * dpr))),
        max(16, int(round(max_h * dpr))),
        Qt.KeepAspectRatio,
        Qt.SmoothTransformation,
    )
    pixmap = QPixmap.fromImage(scaled)
    pixmap.setDevicePixelRatio(dpr)
    return pixmap


class NativeSplashWindow(QWidget):
    """Frameless fullscreen 60fps QPainter splash renderer for Antigravity."""

    def __init__(self, ctx: SplashContext, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.ctx = ctx
        self._palette: _ThemePalette = _DARK_PALETTE if ctx.theme == "dark" else _LIGHT_PALETTE
        self._animation_preset: str = (
            ctx.animation_preset if ctx.animation_preset in _VALID_ANIMATION_PRESETS else "starlight"
        )
        self._subtitle_effect: str = (
            ctx.subtitle_effect if ctx.subtitle_effect in _VALID_SUBTITLE_EFFECTS else "fade_up"
        )

        self.setWindowTitle(ctx.brand_title or "Antigravity")
        self.setWindowFlags(Qt.FramelessWindowHint | Qt.WindowStaysOnTopHint | Qt.Tool)
        self.setAttribute(Qt.WA_QuitOnClose, True)
        self.setAttribute(Qt.WA_OpaquePaintEvent, True)
        self.setFocusPolicy(Qt.StrongFocus)
        self.setCursor(Qt.ArrowCursor)

        screen = QGuiApplication.screenAt(QCursor.pos()) or QApplication.primaryScreen()
        if screen is not None:
            self.setGeometry(screen.geometry())
            screen_dpr = float(screen.devicePixelRatio())
        else:
            self.setGeometry(0, 0, 1920, 1080)
            screen_dpr = 1.0

        self._w = max(1, self.width())
        self._h = max(1, self.height())
        self._dpr = max(1.0, float(self.devicePixelRatioF()), screen_dpr)
        self._s = max(0.55, min(self._w / 1920.0, self._h / 1080.0))

        self._started = False
        self._finished = False
        self._phase = "active"
        self._fade_out_start_ms = 0
        self._fade_out_duration_ms = max(0, int(ctx.fade_out_ms))
        self._fade_out_start_opacity = 1.0
        self._last_ready_poll_ms = -_READY_POLL_INTERVAL_MS
        self._painted_full_opacity = False
        self._screenshot_taken = False
        self._current_opacity = 0.0 if ctx.fade_in_ms > 0 else 1.0
        self.setWindowOpacity(self._current_opacity)

        self._elapsed_timer = QElapsedTimer()
        self._frame_timer = QTimer(self)
        self._frame_timer.setTimerType(Qt.PreciseTimer)
        self._frame_timer.setInterval(_FRAME_INTERVAL_MS)
        self._frame_timer.timeout.connect(self._on_tick)

        self._chime: ChimePlayer | None = None
        if ctx.audio_wav_path is not None:
            self._chime = ChimePlayer(ctx.audio_wav_path, ctx.sound_volume, parent=self)

        # Pre-cache visual assets & typography so paintEvent performs zero disk IO / heavy scaling.
        self._logo_size = 78.0 * self._s
        self._logo_pixmap = _prepare_logo_pixmap(ctx.logo_svg_path, self._logo_size, self._dpr)
        self._hero_pixmap: QPixmap | None = None
        self._hero_is_widescreen = False
        self._init_hero_cache()

        sticker_box_h = 74.0 * self._s
        sticker_box_w = 82.0 * self._s
        self._sticker_pixmap = _prepare_sticker_pixmap(
            ctx.sticker_image_path,
            sticker_box_w,
            sticker_box_h,
            self._dpr,
        )

        self._title_font = _make_font(
            ["Segoe UI", "Microsoft YaHei UI"],
            50.0 * self._s,
            QFont.DemiBold,
            2.0 * self._s,
        )
        subtitle_is_ascii = bool(self.ctx.subtitle) and self.ctx.subtitle.isascii()
        self._subtitle_font = _make_font(
            ["Segoe UI", "Microsoft YaHei UI"] if subtitle_is_ascii else ["Microsoft YaHei UI", "Segoe UI"],
            20.0 * self._s,
            QFont.Normal,
            0.85 * self._s if subtitle_is_ascii else 2.8 * self._s,
        )
        self._pill_tag_font = _make_font(
            ["Microsoft YaHei UI", "Segoe UI"],
            11.5 * self._s,
            QFont.DemiBold,
            0.75 * self._s,
        )
        self._pill_caption_font = _make_font(
            ["Microsoft YaHei UI", "Segoe UI"],
            14.0 * self._s,
            QFont.Normal,
            0.4 * self._s,
        )
        self._skip_font = _make_font(
            ["Microsoft YaHei UI", "Segoe UI"],
            13.0 * self._s,
            QFont.Normal,
            0.9 * self._s,
        )

        self._unit_star_path = _build_four_point_star_path(1.0)
        self._unit_petal_path = _build_petal_path(1.0, 0.70)
        self._petals: list[_Petal] = []
        self._motes: list[_Mote] = []
        self._stars: list[_Star] = []
        self._meteors: list[_Meteor] = []
        self._mote_sprites: list[QPixmap] = []
        self._petal_colors: tuple[QColor, ...] = self._palette.petal_colors
        self._init_particles()

    def _init_hero_cache(self) -> None:
        raw_hero = _load_image_safe(self.ctx.hero_image_path)
        if raw_hero is None:
            return
        ar = raw_hero.width() / float(raw_hero.height())
        if ar >= _WIDESCREEN_AR_THRESHOLD:
            self._hero_is_widescreen = True
            self._hero_pixmap = _prepare_widescreen_hero(raw_hero, self._w, self._h, self._dpr)
        else:
            self._hero_is_widescreen = False
            self._hero_pixmap = _prepare_portrait_hero(raw_hero, self._h, self._dpr)

    def _init_particles(self) -> None:
        preset = self._animation_preset
        if preset == "minimal":
            return

        rng = random.Random(2026)

        if preset == "sakura":
            self._petal_colors = (
                _SAKURA_COLORS_DARK if self.ctx.theme == "dark" else _SAKURA_COLORS_LIGHT
            )
            num_palette = len(self._petal_colors)
            # 3 depth layers totaling 44 blossoms: 14 distant, 22 midground, 8 foreground bokeh.
            layer_specs = (
                (0, 14, (9.0, 14.0), (0.011, 0.022), (10.0, 22.0), (0.44, 0.68), False),
                (1, 22, (16.0, 26.0), (0.020, 0.044), (20.0, 48.0), (0.68, 0.92), True),
                (2, 8, (32.0, 48.0), (0.032, 0.056), (34.0, 62.0), (0.38, 0.56), True),
            )
            for layer, count, size_r, speed_r, drift_r, alpha_r, avoid_face in layer_specs:
                for _ in range(count):
                    x0, y0 = _sample_particle_xy(rng, avoid_face=avoid_face)
                    self._petals.append(
                        _Petal(
                            x0=x0,
                            y0=y0,
                            size=rng.uniform(size_r[0], size_r[1]),
                            speed_y=rng.uniform(speed_r[0], speed_r[1]),
                            drift_amp=rng.uniform(drift_r[0], drift_r[1]),
                            drift_freq=rng.uniform(0.55, 1.35),
                            phase=rng.uniform(0.0, math.tau),
                            rot_deg=rng.uniform(0.0, 360.0),
                            rot_speed=rng.uniform(-42.0, 42.0),
                            color_idx=rng.randrange(num_palette),
                            alpha=rng.uniform(alpha_r[0], alpha_r[1]),
                            aspect=rng.uniform(0.62, 0.84),
                            layer=layer,
                        )
                    )
            for _ in range(12):
                x, y = _sample_particle_xy(rng, avoid_face=True)
                self._stars.append(
                    _Star(
                        x=x,
                        y=y,
                        radius=rng.uniform(3.8, 8.2),
                        twinkle_freq=rng.uniform(1.3, 2.8),
                        phase=rng.uniform(0.0, math.tau),
                        color_idx=rng.randrange(len(self._palette.star_colors)),
                        base_alpha=rng.uniform(0.42, 0.82),
                        rot_deg=rng.uniform(-8.0, 8.0),
                    )
                )
            return

        if preset == "meteor":
            mote_palette = (
                self._palette.mote_colors if self.ctx.theme == "dark" else _LIGHT_METEOR_MOTE_COLORS
            )
            sprite_px = max(20, int(round(32 * self._dpr)))
            self._mote_sprites = [_render_glow_sprite(color, sprite_px) for color in mote_palette]
            mote_count = 26 if self.ctx.theme == "dark" else 18
            for _ in range(mote_count):
                x0, y0 = _sample_particle_xy(rng, avoid_face=False)
                self._motes.append(
                    _Mote(
                        x0=x0,
                        y0=y0,
                        radius=rng.uniform(1.8, 6.4),
                        speed_y=rng.uniform(0.006, 0.020),
                        drift_x=rng.uniform(-0.007, 0.007),
                        drift_freq=rng.uniform(0.4, 1.0),
                        phase=rng.uniform(0.0, math.tau),
                        twinkle_freq=rng.uniform(1.2, 2.6),
                        color_idx=rng.randrange(len(mote_palette)),
                        alpha=rng.uniform(0.28, 0.72 if self.ctx.theme == "dark" else 0.56),
                    )
                )
            star_count = 11
            for _ in range(star_count):
                x, y = _sample_particle_xy(rng, avoid_face=True)
                self._stars.append(
                    _Star(
                        x=x,
                        y=y,
                        radius=rng.uniform(4.2, 10.6),
                        twinkle_freq=rng.uniform(1.5, 3.2),
                        phase=rng.uniform(0.0, math.tau),
                        color_idx=rng.randrange(len(self._palette.star_colors)),
                        base_alpha=rng.uniform(0.50, 0.92),
                        rot_deg=rng.uniform(-8.0, 8.0),
                    )
                )
            self._init_meteors()
            return

        # Default "starlight" classic look.
        self._petal_colors = self._palette.petal_colors
        if self.ctx.theme == "light":
            for _ in range(24):
                x0, y0 = _sample_particle_xy(rng, avoid_face=True)
                self._petals.append(
                    _Petal(
                        x0=x0,
                        y0=y0,
                        size=rng.uniform(12.0, 24.0),
                        speed_y=rng.uniform(0.018, 0.044),
                        drift_amp=rng.uniform(18.0, 46.0),
                        drift_freq=rng.uniform(0.65, 1.35),
                        phase=rng.uniform(0.0, math.tau),
                        rot_deg=rng.uniform(0.0, 360.0),
                        rot_speed=rng.uniform(-34.0, 34.0),
                        color_idx=rng.randrange(len(self._palette.petal_colors)),
                        alpha=rng.uniform(0.56, 0.88),
                        aspect=rng.uniform(0.62, 0.82),
                        layer=1,
                    )
                )
        else:
            sprite_px = max(20, int(round(32 * self._dpr)))
            self._mote_sprites = [
                _render_glow_sprite(color, sprite_px) for color in self._palette.mote_colors
            ]
            for _ in range(42):
                x0, y0 = _sample_particle_xy(rng, avoid_face=False)
                self._motes.append(
                    _Mote(
                        x0=x0,
                        y0=y0,
                        radius=rng.uniform(2.0, 7.6),
                        speed_y=rng.uniform(0.008, 0.026),
                        drift_x=rng.uniform(-0.008, 0.008),
                        drift_freq=rng.uniform(0.4, 1.1),
                        phase=rng.uniform(0.0, math.tau),
                        twinkle_freq=rng.uniform(1.2, 2.8),
                        color_idx=rng.randrange(len(self._palette.mote_colors)),
                        alpha=rng.uniform(0.28, 0.82),
                    )
                )

        for _ in range(18):
            x, y = _sample_particle_xy(rng, avoid_face=True)
            self._stars.append(
                _Star(
                    x=x,
                    y=y,
                    radius=rng.uniform(4.5, 11.5),
                    twinkle_freq=rng.uniform(1.5, 3.2),
                    phase=rng.uniform(0.0, math.tau),
                    color_idx=rng.randrange(len(self._palette.star_colors)),
                    base_alpha=rng.uniform(0.48, 0.92),
                    rot_deg=rng.uniform(-8.0, 8.0),
                )
            )

    def _init_meteors(self) -> None:
        rng = random.Random(202602)
        # Curated open-sky lanes sweeping top-right -> bottom-left (~32 deg),
        # verified clear of hero face/ear/hairpin ([0.56..0.90] x [0.05..0.56]) and brand block.
        lanes = (
            (0.45, 0.04, 2.40, 1.45, 1.95, 0),
            (0.36, 0.02, 2.80, 1.35, 2.05, 1),
            (0.46, 0.62, 3.10, 1.50, 2.60, 2),
            (0.24, 0.04, 2.60, 1.30, 0.60, 1),
            (0.38, 0.71, 3.40, 1.40, 2.25, 0),
            (0.32, 0.68, 2.90, 1.30, 0.95, 2),
        )
        for sx, sy, period, active_dur, phase, color_idx in lanes:
            self._meteors.append(
                _Meteor(
                    start_x=sx + rng.uniform(-0.015, 0.015),
                    start_y=sy + rng.uniform(-0.01, 0.01),
                    angle_deg=32.0 + rng.uniform(-2.5, 2.5),
                    travel_frac=rng.uniform(0.26, 0.36),
                    tail_length=rng.uniform(165.0, 255.0),
                    width=rng.uniform(2.1, 3.1),
                    period=period,
                    active_dur=active_dur,
                    phase=phase,
                    color_idx=color_idx,
                    alpha=rng.uniform(0.84, 0.98),
                )
            )

    def start(self) -> None:
        if self._started:
            return
        self._started = True
        self._elapsed_timer.start()
        self._frame_timer.start()
        if self._chime is not None:
            self._chime.play()

    def showEvent(self, event) -> None:  # noqa: N802 - Qt override
        super().showEvent(event)
        self.raise_()
        self.activateWindow()
        self.setFocus(Qt.ActiveWindowFocusReason)
        self.start()

    def closeEvent(self, event) -> None:  # noqa: N802 - Qt override
        was_finished = self._finished
        self._finished = True
        self._phase = "closed"
        self._frame_timer.stop()
        if self._chime is not None:
            self._chime.stop()
        super().closeEvent(event)
        if not was_finished:
            app = QApplication.instance()
            if app is not None:
                app.quit()

    def keyPressEvent(self, event: QKeyEvent) -> None:  # noqa: N802 - Qt override
        if event.key() == Qt.Key_Escape:
            event.accept()
            self._begin_fade_out(min(180, max(0, self.ctx.fade_out_ms)))
            return
        super().keyPressEvent(event)

    def mousePressEvent(self, event: QMouseEvent) -> None:  # noqa: N802 - Qt override
        if event.button() == Qt.LeftButton:
            event.accept()
            self._begin_fade_out(min(180, max(0, self.ctx.fade_out_ms)))
            return
        super().mousePressEvent(event)

    def _begin_fade_out(self, duration_ms: int) -> None:
        if self._phase != "active" or self._finished:
            return
        if duration_ms <= 0:
            self._finish()
            return
        self._phase = "fading_out"
        self._fade_out_start_ms = self._elapsed_timer.elapsed() if self._started else 0
        self._fade_out_duration_ms = max(1, int(duration_ms))
        self._fade_out_start_opacity = self._current_opacity

    def _finish(self) -> None:
        if self._finished:
            return
        self._finished = True
        self._phase = "closed"
        self._frame_timer.stop()
        if self._chime is not None:
            self._chime.stop()
        self.close()
        app = QApplication.instance()
        if app is not None:
            app.quit()

    def _is_host_ready(self) -> bool:
        try:
            return bool(self.ctx.is_ready_callback())
        except Exception:
            return False

    def _capture_screenshot(self) -> None:
        if self._screenshot_taken or self.ctx.screenshot_path is None:
            return
        self._screenshot_taken = True
        target = Path(self.ctx.screenshot_path)
        target.parent.mkdir(parents=True, exist_ok=True)
        pixmap = self.grab()
        pixmap.save(str(target), "PNG")

    def _on_tick(self) -> None:
        if self._finished or not self._started:
            return
        elapsed_ms = self._elapsed_timer.elapsed()

        if self._phase == "active":
            if self.ctx.fade_in_ms > 0 and elapsed_ms < self.ctx.fade_in_ms:
                opacity = _ease_out_cubic(elapsed_ms / float(self.ctx.fade_in_ms))
            else:
                opacity = 1.0
            self._current_opacity = opacity
            self.setWindowOpacity(opacity)
            self.update()

            if self.ctx.screenshot_path is not None:
                if (
                    not self._screenshot_taken
                    and self._painted_full_opacity
                    and elapsed_ms >= self.ctx.screenshot_at_ms
                ):
                    self._capture_screenshot()
                    self._finish()
                return

            if elapsed_ms >= self.ctx.max_duration_ms:
                self._begin_fade_out(self.ctx.fade_out_ms)
                return

            if (
                elapsed_ms >= self.ctx.min_duration_ms
                and elapsed_ms - self._last_ready_poll_ms >= _READY_POLL_INTERVAL_MS
            ):
                self._last_ready_poll_ms = elapsed_ms
                if self._is_host_ready():
                    self._begin_fade_out(self.ctx.fade_out_ms)
            return

        if self._phase == "fading_out":
            fade_elapsed = elapsed_ms - self._fade_out_start_ms
            if fade_elapsed >= self._fade_out_duration_ms:
                self._current_opacity = 0.0
                self.setWindowOpacity(0.0)
                self._finish()
                return
            ratio = _ease_out_cubic(fade_elapsed / float(self._fade_out_duration_ms))
            self._current_opacity = max(0.0, self._fade_out_start_opacity * (1.0 - ratio))
            self.setWindowOpacity(self._current_opacity)
            self.update()

    def paintEvent(self, event: QPaintEvent) -> None:  # noqa: N802 - Qt override
        elapsed_ms = self._elapsed_timer.elapsed() if self._started else 0
        t = elapsed_ms / 1000.0

        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing, True)
        painter.setRenderHint(QPainter.TextAntialiasing, True)
        painter.setRenderHint(QPainter.SmoothPixmapTransform, True)

        self._draw_background(painter, t)
        self._draw_hero_layer(painter, t)
        self._draw_orbital_arcs(painter, t)
        self._draw_particles(painter, t)
        self._draw_brand_block(painter, t)
        self._draw_sticker_pill(painter, t)
        self._draw_skip_hint(painter, t)
        painter.end()

        if self._current_opacity >= 1.0 and elapsed_ms >= max(0, self.ctx.fade_in_ms):
            self._painted_full_opacity = True

    def _draw_background(self, painter: QPainter, t: float) -> None:
        w, h = float(self._w), float(self._h)
        bg = QLinearGradient(0.0, 0.0, w, h)
        bg.setColorAt(0.0, self._palette.bg_stops[0])
        bg.setColorAt(0.52, self._palette.bg_stops[1])
        bg.setColorAt(1.0, self._palette.bg_stops[2])
        painter.fillRect(QRectF(0.0, 0.0, w, h), bg)

        # Two softly drifting ambient aurora blooms (slightly warmer/softer pulse for sakura).
        sakura_pulse = (
            1.0 + 0.14 * math.sin(t * 0.85) if self._animation_preset == "sakura" else 1.0
        )
        bloom1_color = self._palette.bloom_primary
        bloom2_color = self._palette.bloom_secondary
        if self._animation_preset == "sakura":
            bloom1_color = _with_scaled_alpha(bloom1_color, 0.92)
            bloom2_color = (
                QColor(244, 168, 212, 54)
                if self.ctx.theme == "dark"
                else QColor(251, 182, 216, 62)
            )

        b1_x = w * (0.20 + 0.03 * math.sin(t * 0.42))
        b1_y = h * (0.28 + 0.025 * math.cos(t * 0.36))
        b1_r = max(w, h) * 0.46 * (1.0 + 0.04 * (sakura_pulse - 1.0))
        bloom1 = QRadialGradient(QPointF(b1_x, b1_y), b1_r)
        bloom1.setColorAt(0.0, _with_scaled_alpha(bloom1_color, sakura_pulse))
        bloom1.setColorAt(0.55, _with_scaled_alpha(bloom1_color, 0.32 * sakura_pulse))
        bloom1.setColorAt(1.0, _with_alpha(bloom1_color, 0.0))
        painter.fillRect(QRectF(0.0, 0.0, w, h), bloom1)

        b2_x = w * (0.42 + 0.035 * math.cos(t * 0.31))
        b2_y = h * (0.76 + 0.025 * math.sin(t * 0.48))
        b2_r = max(w, h) * 0.44 * (1.0 + 0.06 * (sakura_pulse - 1.0))
        bloom2 = QRadialGradient(QPointF(b2_x, b2_y), b2_r)
        bloom2.setColorAt(0.0, _with_scaled_alpha(bloom2_color, sakura_pulse))
        bloom2.setColorAt(0.55, _with_scaled_alpha(bloom2_color, 0.30 * sakura_pulse))
        bloom2.setColorAt(1.0, _with_alpha(bloom2_color, 0.0))
        painter.fillRect(QRectF(0.0, 0.0, w, h), bloom2)

    def _draw_hero_layer(self, painter: QPainter, t: float) -> None:
        w, h = float(self._w), float(self._h)
        kb_ease = _ease_out_cubic((t * 1000.0) / _KEN_BURNS_MS)
        hero_alpha = _hero_fade_alpha(t, self.ctx.hero_fade_in_ms)

        if self._hero_pixmap is not None and self._hero_is_widescreen:
            if hero_alpha <= 0.001:
                return
            scale = _WIDESCREEN_START_SCALE - (_WIDESCREEN_START_SCALE - _WIDESCREEN_BLEED) * kb_ease
            draw_w = w * scale
            draw_h = h * scale
            max_dx = max(0.0, (draw_w - w) * 0.48)
            max_dy = max(0.0, (draw_h - h) * 0.48)
            drift_x = min(max_dx, (1.0 - kb_ease) * 18.0 * self._s)
            breath_y = max(-max_dy, min(max_dy, math.sin(t * 1.1) * 3.0 * self._s))
            # Slightly favor the top margin so cat ears / ahoge stay cleanly visible.
            left = (w - draw_w) * 0.5 + drift_x
            top = (h - draw_h) * 0.30 + breath_y
            painter.save()
            if hero_alpha < 0.999:
                painter.setOpacity(hero_alpha)
            painter.drawPixmap(QRectF(left, top, draw_w, draw_h), self._hero_pixmap, QRectF(self._hero_pixmap.rect()))

            wash = QLinearGradient(0.0, 0.0, w * 0.48, 0.0)
            wash.setColorAt(0.0, self._palette.wash_start)
            wash.setColorAt(0.55, self._palette.wash_mid)
            wash.setColorAt(1.0, self._palette.wash_end)
            painter.fillRect(QRectF(0.0, 0.0, w * 0.48, h), wash)
            painter.restore()
            return

        if self._hero_pixmap is not None and not self._hero_is_widescreen:
            if hero_alpha <= 0.001:
                return
            cx = w * 0.69
            cy = h * 0.50
            backlight_r = min(w, h) * 0.56
            backlight = QRadialGradient(QPointF(cx, cy), backlight_r)
            backlight.setColorAt(0.0, _with_scaled_alpha(self._palette.bloom_primary, 0.95))
            backlight.setColorAt(0.52, _with_scaled_alpha(self._palette.bloom_secondary, 0.55))
            backlight.setColorAt(1.0, _with_alpha(self._palette.bloom_primary, 0.0))

            logical_w = self._hero_pixmap.width() / self._dpr
            logical_h = self._hero_pixmap.height() / self._dpr
            scale = 1.045 - 0.045 * kb_ease
            draw_w = logical_w * scale
            draw_h = logical_h * scale
            drift_x = (1.0 - kb_ease) * 18.0 * self._s
            breath_y = math.sin(t * 1.1) * 3.5 * self._s
            left = cx - draw_w * 0.5 + drift_x
            top = h - draw_h * 0.97 + breath_y
            painter.save()
            if hero_alpha < 0.999:
                painter.setOpacity(hero_alpha)
            painter.fillRect(QRectF(w * 0.28, 0.0, w * 0.72, h), backlight)
            painter.drawPixmap(QRectF(left, top, draw_w, draw_h), self._hero_pixmap, QRectF(self._hero_pixmap.rect()))
            painter.restore()
            return

        self._draw_degraded_constellation(painter, t)

    def _draw_degraded_constellation(self, painter: QPainter, t: float) -> None:
        """Poetic orbital & constellation emblem used when no hero artwork is provided."""
        w, h = float(self._w), float(self._h)
        s = self._s
        cx, cy = w * 0.70, h * 0.49
        enter = _hero_fade_alpha(t, self.ctx.hero_fade_in_ms)
        if enter <= 0.001:
            return
        breath = 1.0 + 0.03 * math.sin(t * 1.35)

        halo_r = min(w, h) * 0.42 * breath
        halo = QRadialGradient(QPointF(cx, cy), halo_r)
        halo.setColorAt(0.0, _with_scaled_alpha(self._palette.logo_halo_inner, 1.0 * enter))
        halo.setColorAt(0.42, _with_scaled_alpha(self._palette.logo_halo_outer, 0.85 * enter))
        halo.setColorAt(1.0, _with_alpha(self._palette.logo_halo_outer, 0.0))
        painter.fillRect(QRectF(cx - halo_r, cy - halo_r, halo_r * 2.0, halo_r * 2.0), halo)

        # Dual counter-rotating orbital ellipses with glowing satellite nodes.
        painter.save()
        painter.translate(cx, cy)
        orbits = (
            (250.0 * s, 96.0 * s, -22.0 + t * 2.4, 0.72 * enter, 0.55),
            (188.0 * s, 128.0 * s, 26.0 - t * 1.8, 0.55 * enter, -0.42),
            (315.0 * s, 150.0 * s, -6.0 + t * 0.9, 0.34 * enter, 0.25),
        )
        for rx, ry, rot_deg, alpha, speed in orbits:
            painter.save()
            painter.rotate(rot_deg)
            pen = QPen(_with_alpha(self._palette.arc_primary, alpha * (0.62 if self.ctx.theme == "dark" else 0.48)))
            pen.setWidthF(1.3 * s)
            painter.setPen(pen)
            painter.setBrush(Qt.NoBrush)
            painter.drawEllipse(QRectF(-rx, -ry, rx * 2.0, ry * 2.0))

            angle = t * speed + 0.8
            nx = rx * math.cos(angle)
            ny = ry * math.sin(angle)
            node_r = 11.0 * s
            node_grad = QRadialGradient(QPointF(nx, ny), node_r)
            node_grad.setColorAt(0.0, _with_alpha(QColor("#FFFFFF"), 0.95 * enter))
            node_grad.setColorAt(0.32, _with_alpha(self._palette.arc_node, 0.8 * enter))
            node_grad.setColorAt(1.0, _with_alpha(self._palette.arc_node, 0.0))
            painter.setPen(Qt.NoPen)
            painter.setBrush(node_grad)
            painter.drawEllipse(QRectF(nx - node_r, ny - node_r, node_r * 2.0, node_r * 2.0))
            painter.restore()

        # Subtle constellation nodes linked around the central star.
        nodes = [
            QPointF(-158.0 * s, -62.0 * s),
            QPointF(-86.0 * s, -128.0 * s),
            QPointF(78.0 * s, -110.0 * s),
            QPointF(164.0 * s, -34.0 * s),
            QPointF(112.0 * s, 96.0 * s),
            QPointF(-68.0 * s, 118.0 * s),
        ]
        line_pen = QPen(_with_alpha(self._palette.arc_secondary, (0.34 if self.ctx.theme == "dark" else 0.28) * enter))
        line_pen.setWidthF(1.0 * s)
        painter.setPen(line_pen)
        for i in range(len(nodes)):
            painter.drawLine(nodes[i], nodes[(i + 1) % len(nodes)])
        for idx, pt in enumerate(nodes):
            twinkle = 0.55 + 0.45 * math.sin(t * 2.0 + idx * 1.1)
            self._draw_star_shape(
                painter,
                pt.x(),
                pt.y(),
                (7.5 + (idx % 3) * 2.5) * s,
                self._palette.star_colors[idx % len(self._palette.star_colors)],
                twinkle * enter,
                0.0,
            )

        # Central iridescent Gemini 4-point emblem with soft core glow.
        star_r = 76.0 * s * (0.86 + 0.14 * enter) * breath
        core_glow_r = star_r * 1.45
        core_glow = QRadialGradient(QPointF(0.0, 0.0), core_glow_r)
        core_glow.setColorAt(0.0, _with_alpha(QColor("#A5B4FC"), (0.48 if self.ctx.theme == "dark" else 0.34) * enter))
        core_glow.setColorAt(0.45, _with_alpha(QColor("#C084FC"), (0.20 if self.ctx.theme == "dark" else 0.14) * enter))
        core_glow.setColorAt(1.0, _with_alpha(QColor("#C084FC"), 0.0))
        painter.setPen(Qt.NoPen)
        painter.setBrush(core_glow)
        painter.drawEllipse(QRectF(-core_glow_r, -core_glow_r, core_glow_r * 2.0, core_glow_r * 2.0))

        star_path = _build_four_point_star_path(star_r, inner_ratio=0.21)
        star_grad = QLinearGradient(-star_r, -star_r, star_r, star_r)
        star_grad.setColorAt(0.0, _with_alpha(QColor("#60A5FA"), 0.94 * enter))
        star_grad.setColorAt(0.5, _with_alpha(QColor("#818CF8"), 0.94 * enter))
        star_grad.setColorAt(1.0, _with_alpha(QColor("#E879F9"), 0.92 * enter))
        painter.setPen(Qt.NoPen)
        painter.setBrush(star_grad)
        painter.drawPath(star_path)

        core_path = _build_four_point_star_path(star_r * 0.42, inner_ratio=0.22)
        painter.setBrush(_with_alpha(QColor("#FFFFFF"), 0.85 * enter))
        painter.drawPath(core_path)
        painter.restore()

    def _draw_orbital_arcs(self, painter: QPainter, t: float) -> None:
        if self._animation_preset == "minimal":
            return

        w, h = float(self._w), float(self._h)
        s = self._s
        is_dark = self.ctx.theme == "dark"
        arc_scale = 0.50 if self._animation_preset == "sakura" else 1.0

        arcs = (
            (w * 0.52, h * 0.56, w * 0.54, h * 0.24, -15.5 + math.sin(t * 0.28) * 1.4, self._palette.arc_primary, 0.35),
            (w * 0.44, h * 0.44, w * 0.62, h * 0.31, 11.0 + math.cos(t * 0.22) * 1.1, self._palette.arc_secondary, -0.24),
        )
        for idx, (cx, cy, rx, ry, rot_deg, color, node_speed) in enumerate(arcs):
            painter.save()
            painter.translate(cx, cy)
            painter.rotate(rot_deg)
            pen = QPen(_with_scaled_alpha(color, arc_scale))
            pen.setWidthF(1.2 * s)
            painter.setPen(pen)
            painter.setBrush(Qt.NoBrush)
            painter.drawEllipse(QRectF(-rx, -ry, rx * 2.0, ry * 2.0))

            if is_dark or idx == 0:
                ang = t * node_speed + (1.85 if idx == 0 else 4.1)
                nx = rx * math.cos(ang)
                ny = ry * math.sin(ang)
                nr = 6.5 * s
                dot_grad = QRadialGradient(QPointF(nx, ny), nr)
                dot_grad.setColorAt(0.0, _with_alpha(QColor("#FFFFFF"), (0.9 if is_dark else 0.7) * arc_scale))
                dot_grad.setColorAt(0.35, _with_alpha(self._palette.arc_node, (0.65 if is_dark else 0.45) * arc_scale))
                dot_grad.setColorAt(1.0, _with_alpha(self._palette.arc_node, 0.0))
                painter.setPen(Qt.NoPen)
                painter.setBrush(dot_grad)
                painter.drawEllipse(QRectF(nx - nr, ny - nr, nr * 2.0, nr * 2.0))
            painter.restore()

    def _draw_petal(self, painter: QPainter, petal: _Petal, t: float, fade_in: float) -> None:
        w, h = float(self._w), float(self._h)
        s = self._s
        px = petal.x0 * w + math.sin(t * petal.drift_freq + petal.phase) * petal.drift_amp * s
        py = ((petal.y0 + t * petal.speed_y) % 1.14 - 0.07) * h
        rot = petal.rot_deg + t * petal.rot_speed
        flip = max(0.34, 0.52 + 0.48 * math.cos(t * 1.6 + petal.phase))
        base_color = self._petal_colors[petal.color_idx]
        alpha = petal.alpha * fade_in

        painter.save()
        painter.translate(px, py)
        painter.rotate(rot)
        sx = petal.size * s * petal.aspect / 0.70
        sy = petal.size * s * flip

        # Soft dreamy outer halo for foreground sakura blossoms without costly per-frame blur.
        if petal.layer == 2:
            painter.save()
            painter.scale(sx * 1.28, sy * 1.28)
            painter.setPen(Qt.NoPen)
            painter.setBrush(QBrush(_with_alpha(base_color, alpha * 0.28)))
            painter.drawPath(self._unit_petal_path)
            painter.restore()

        painter.scale(sx, sy)
        fill = _with_alpha(base_color, alpha)
        stroke_alpha = alpha * (0.28 if petal.layer == 0 else (0.36 if petal.layer == 2 else 0.55))
        painter.setPen(QPen(_with_alpha(QColor("#FFFFFF"), stroke_alpha), 0.06))
        painter.setBrush(QBrush(fill))
        painter.drawPath(self._unit_petal_path)
        painter.restore()

    def _draw_meteors(self, painter: QPainter, t: float, fade_in: float) -> None:
        if not self._meteors:
            return
        w = float(self._w)
        h = float(self._h)
        s = self._s
        is_dark = self.ctx.theme == "dark"
        palette = _METEOR_COLORS_DARK if is_dark else _METEOR_COLORS_LIGHT

        for meteor in self._meteors:
            cycle_t = (t + meteor.phase) % meteor.period
            if cycle_t > meteor.active_dur:
                continue
            p = cycle_t / meteor.active_dur
            if p < 0.16:
                env = _ease_out_cubic(p / 0.16)
            elif p > 0.70:
                env = _ease_out_cubic((1.0 - p) / 0.30)
            else:
                env = 1.0
            alpha = meteor.alpha * env * fade_in
            if alpha <= 0.01:
                continue

            rad = math.radians(meteor.angle_deg)
            dx = -math.cos(rad)
            dy = math.sin(rad)
            travel = meteor.travel_frac * w * p
            hx = meteor.start_x * w + dx * travel
            hy = meteor.start_y * h + dy * travel

            tail_len = meteor.tail_length * s * (0.55 + 0.45 * min(1.0, p / 0.28))
            tx = hx - dx * tail_len
            ty = hy - dy * tail_len
            nx = -dy
            ny = dx

            head_core, mid_glow, tail_tint = palette[meteor.color_idx % len(palette)]
            half_w = meteor.width * s

            painter.save()
            # 1. Soft atmospheric outer glow streak along the trail.
            aura_grad = QLinearGradient(hx, hy, tx, ty)
            aura_grad.setColorAt(0.0, _with_alpha(mid_glow, alpha * (0.42 if is_dark else 0.32)))
            aura_grad.setColorAt(0.45, _with_alpha(tail_tint, alpha * (0.18 if is_dark else 0.14)))
            aura_grad.setColorAt(1.0, _with_alpha(tail_tint, 0.0))
            aura_pen = QPen(QBrush(aura_grad), half_w * 4.4, Qt.SolidLine, Qt.RoundCap)
            painter.setPen(aura_pen)
            painter.drawLine(QPointF(hx, hy), QPointF(tx, ty))

            # 2. Tapered luminous main ribbon (polygon wide at head -> razor tip at tail).
            ribbon = QPainterPath()
            ribbon.moveTo(hx + nx * half_w, hy + ny * half_w)
            ribbon.lineTo(tx, ty)
            ribbon.lineTo(hx - nx * half_w, hy - ny * half_w)
            ribbon.closeSubpath()
            tail_grad = QLinearGradient(hx, hy, tx, ty)
            tail_grad.setColorAt(0.0, _with_alpha(head_core, alpha * 0.94))
            tail_grad.setColorAt(0.14, _with_alpha(mid_glow, alpha * 0.85))
            tail_grad.setColorAt(0.55, _with_alpha(tail_tint, alpha * (0.44 if is_dark else 0.42)))
            tail_grad.setColorAt(1.0, _with_alpha(tail_tint, 0.0))
            painter.setPen(Qt.NoPen)
            painter.setBrush(tail_grad)
            painter.drawPath(ribbon)

            # 3. Inner bright white starlight core filament.
            core_w = max(0.7 * s, half_w * 0.42)
            core_ribbon = QPainterPath()
            core_ribbon.moveTo(hx + nx * core_w, hy + ny * core_w)
            core_ribbon.lineTo(hx - dx * tail_len * 0.56, hy - dy * tail_len * 0.56)
            core_ribbon.lineTo(hx - nx * core_w, hy - ny * core_w)
            core_ribbon.closeSubpath()
            core_grad = QLinearGradient(hx, hy, hx - dx * tail_len * 0.56, hy - dy * tail_len * 0.56)
            core_grad.setColorAt(0.0, _with_alpha(QColor("#FFFFFF"), alpha * 0.96))
            core_grad.setColorAt(1.0, _with_alpha(QColor("#FFFFFF"), 0.0))
            painter.setBrush(core_grad)
            painter.drawPath(core_ribbon)

            # 4. Radiant head bloom + crisp white center + tiny 4-point glint.
            glow_r = 13.5 * s
            glow = QRadialGradient(QPointF(hx, hy), glow_r)
            glow.setColorAt(0.0, _with_alpha(QColor("#FFFFFF"), alpha * 0.96))
            glow.setColorAt(0.28, _with_alpha(mid_glow, alpha * (0.68 if is_dark else 0.56)))
            glow.setColorAt(0.62, _with_alpha(tail_tint, alpha * (0.24 if is_dark else 0.20)))
            glow.setColorAt(1.0, _with_alpha(tail_tint, 0.0))
            painter.setBrush(glow)
            painter.drawEllipse(QRectF(hx - glow_r, hy - glow_r, glow_r * 2.0, glow_r * 2.0))

            self._draw_star_shape(
                painter,
                hx,
                hy,
                6.2 * s * (0.85 + 0.18 * math.sin(t * 7.5 + meteor.phase)),
                mid_glow if not is_dark else head_core,
                alpha * 0.92,
                14.0,
            )
            painter.restore()

    def _draw_particles(self, painter: QPainter, t: float) -> None:
        preset = self._animation_preset
        if preset == "minimal":
            return

        w, h = float(self._w), float(self._h)
        s = self._s
        fade_in = _ease_out_cubic(_anim_progress(t, 0.0, 0.85))

        if preset == "sakura":
            for petal in self._petals:
                if petal.layer == 0:
                    self._draw_petal(painter, petal, t, fade_in)
            for star in self._stars:
                twinkle = 0.35 + 0.65 * (0.5 + 0.5 * math.sin(t * star.twinkle_freq + star.phase))
                alpha = star.base_alpha * twinkle * fade_in
                radius = star.radius * s * (0.78 + 0.26 * twinkle)
                color = self._palette.star_colors[star.color_idx]
                self._draw_star_shape(painter, star.x * w, star.y * h, radius, color, alpha, star.rot_deg)
            for petal in self._petals:
                if petal.layer == 1:
                    self._draw_petal(painter, petal, t, fade_in)
            for petal in self._petals:
                if petal.layer == 2:
                    self._draw_petal(painter, petal, t, fade_in)
            return

        if preset == "meteor":
            for mote in self._motes:
                px = ((mote.x0 + t * mote.drift_x + math.sin(t * mote.drift_freq + mote.phase) * 0.012) % 1.04 - 0.02) * w
                py = ((mote.y0 - t * mote.speed_y) % 1.08 - 0.04) * h
                twinkle = 0.45 + 0.55 * (0.5 + 0.5 * math.sin(t * mote.twinkle_freq + mote.phase))
                sprite = self._mote_sprites[mote.color_idx]
                draw_d = mote.radius * 2.2 * s * (0.85 + 0.25 * twinkle)
                painter.save()
                painter.setOpacity(mote.alpha * twinkle * fade_in)
                painter.drawPixmap(
                    QRectF(px - draw_d * 0.5, py - draw_d * 0.5, draw_d, draw_d),
                    sprite,
                    QRectF(sprite.rect()),
                )
                painter.restore()
            for star in self._stars:
                twinkle = 0.35 + 0.65 * (0.5 + 0.5 * math.sin(t * star.twinkle_freq + star.phase))
                alpha = star.base_alpha * twinkle * fade_in
                radius = star.radius * s * (0.78 + 0.26 * twinkle)
                color = self._palette.star_colors[star.color_idx]
                self._draw_star_shape(painter, star.x * w, star.y * h, radius, color, alpha, star.rot_deg)
            self._draw_meteors(painter, t, fade_in)
            return

        # Default "starlight" classic particles.
        if self.ctx.theme == "light":
            for petal in self._petals:
                self._draw_petal(painter, petal, t, fade_in)
        else:
            for mote in self._motes:
                px = ((mote.x0 + t * mote.drift_x + math.sin(t * mote.drift_freq + mote.phase) * 0.012) % 1.04 - 0.02) * w
                py = ((mote.y0 - t * mote.speed_y) % 1.08 - 0.04) * h
                twinkle = 0.45 + 0.55 * (0.5 + 0.5 * math.sin(t * mote.twinkle_freq + mote.phase))
                sprite = self._mote_sprites[mote.color_idx]
                draw_d = mote.radius * 2.2 * s * (0.85 + 0.25 * twinkle)
                painter.save()
                painter.setOpacity(mote.alpha * twinkle * fade_in)
                painter.drawPixmap(
                    QRectF(px - draw_d * 0.5, py - draw_d * 0.5, draw_d, draw_d),
                    sprite,
                    QRectF(sprite.rect()),
                )
                painter.restore()

        for star in self._stars:
            twinkle = 0.35 + 0.65 * (0.5 + 0.5 * math.sin(t * star.twinkle_freq + star.phase))
            alpha = star.base_alpha * twinkle * fade_in
            radius = star.radius * s * (0.78 + 0.26 * twinkle)
            color = self._palette.star_colors[star.color_idx]
            self._draw_star_shape(painter, star.x * w, star.y * h, radius, color, alpha, star.rot_deg)

    def _draw_star_shape(
        self,
        painter: QPainter,
        x: float,
        y: float,
        radius: float,
        color: QColor,
        alpha: float,
        rot_deg: float,
    ) -> None:
        if alpha <= 0.01 or radius <= 0.5:
            return
        painter.save()
        painter.translate(x, y)
        if rot_deg:
            painter.rotate(rot_deg)

        glow_r = radius * 1.9
        glow = QRadialGradient(QPointF(0.0, 0.0), glow_r)
        glow.setColorAt(0.0, _with_alpha(color, alpha * 0.48))
        glow.setColorAt(1.0, _with_alpha(color, 0.0))
        painter.setPen(Qt.NoPen)
        painter.setBrush(glow)
        painter.drawEllipse(QRectF(-glow_r, -glow_r, glow_r * 2.0, glow_r * 2.0))

        painter.scale(radius, radius)
        painter.setBrush(_with_alpha(color, alpha))
        painter.drawPath(self._unit_star_path)
        painter.scale(0.45, 0.45)
        painter.setBrush(_with_alpha(QColor("#FFFFFF"), alpha * 0.85))
        painter.drawPath(self._unit_star_path)
        painter.restore()

    def _draw_brand_block(self, painter: QPainter, t: float) -> None:
        s = self._s
        left_x = self._w * 0.11

        fm_title = QFontMetricsF(self._title_font)
        fm_sub = QFontMetricsF(self._subtitle_font)
        title_h = fm_title.height()
        sub_h = fm_sub.height() if self.ctx.subtitle else 0.0
        gap_logo_title = 24.0 * s
        gap_title_sub = 14.0 * s if self.ctx.subtitle else 0.0
        gap_sub_bar = 28.0 * s
        bar_w = 180.0 * s
        bar_h = 3.6 * s

        total_h = self._logo_size + gap_logo_title + title_h + gap_title_sub + sub_h + gap_sub_bar + bar_h
        cursor_y = self._h * 0.47 - total_h * 0.5

        # 1. Glowing Antigravity Emblem (0.18s..0.78s)
        logo_p = _ease_out_cubic(_anim_progress(t, 0.18, 0.78))
        if logo_p > 0.001:
            logo_slide = (1.0 - logo_p) * 18.0 * s
            logo_rect = QRectF(left_x, cursor_y + logo_slide, self._logo_size, self._logo_size)
            center = logo_rect.center()
            pulse = 1.0 + 0.08 * math.sin(t * 2.2)

            painter.save()
            painter.setOpacity(logo_p)

            halo_r = self._logo_size * 0.98 * pulse
            halo = QRadialGradient(center, halo_r)
            halo.setColorAt(0.0, self._palette.logo_halo_inner)
            halo.setColorAt(0.55, self._palette.logo_halo_outer)
            halo.setColorAt(1.0, _with_alpha(self._palette.logo_halo_outer, 0.0))
            painter.setPen(Qt.NoPen)
            painter.setBrush(halo)
            painter.drawEllipse(QRectF(center.x() - halo_r, center.y() - halo_r, halo_r * 2.0, halo_r * 2.0))

            disc_rect = logo_rect.adjusted(-4.0 * s, -4.0 * s, 4.0 * s, 4.0 * s)
            painter.setBrush(self._palette.logo_disc_fill)
            painter.setPen(QPen(self._palette.logo_disc_border, 1.1 * s))
            painter.drawRoundedRect(disc_rect, 22.0 * s, 22.0 * s)

            if self._logo_pixmap is not None:
                painter.drawPixmap(logo_rect, self._logo_pixmap, QRectF(self._logo_pixmap.rect()))
            else:
                self._draw_fallback_logo_star(painter, center, self._logo_size * 0.34)
            painter.restore()

        cursor_y += self._logo_size + gap_logo_title

        # 2. Brand Title (0.30s..0.90s)
        if self.ctx.brand_title:
            title_p = _ease_out_cubic(_anim_progress(t, 0.30, 0.90))
            if title_p > 0.001:
                slide = (1.0 - title_p) * 18.0 * s
                baseline_y = cursor_y + slide + fm_title.ascent()
                painter.save()
                painter.setFont(self._title_font)

                # Soft radial/multi-offset glow shadow without expensive blur pass.
                glow_color = _with_scaled_alpha(self._palette.title_glow, title_p * (0.36 if self.ctx.theme == "dark" else 0.72))
                painter.setPen(glow_color)
                for ox, oy in ((0.0, 2.0 * s), (0.0, -1.0 * s), (1.8 * s, 1.0 * s), (-1.8 * s, 1.0 * s)):
                    painter.drawText(QPointF(left_x + ox, baseline_y + oy), self.ctx.brand_title)

                painter.setPen(_with_alpha(self._palette.title_color, title_p))
                painter.drawText(QPointF(left_x, baseline_y), self.ctx.brand_title)
                painter.restore()
            cursor_y += title_h + gap_title_sub

        # 3. Poetic Subtitle (fade_up / typewriter / shimmer)
        if self.ctx.subtitle:
            self._draw_subtitle(painter, t, left_x, cursor_y, fm_sub, sub_h)
            cursor_y += sub_h + gap_sub_bar

        # 4. Sleek Iridescent Shimmer Progress Bar (0.58s..1.10s)
        bar_p = _ease_out_cubic(_anim_progress(t, 0.58, 1.10))
        if bar_p > 0.001:
            slide = (1.0 - bar_p) * 12.0 * s
            bar_rect = QRectF(left_x, cursor_y + slide, bar_w, bar_h)
            radius = bar_h * 0.5

            painter.save()
            painter.setOpacity(bar_p)
            clip = QPainterPath()
            clip.addRoundedRect(bar_rect, radius, radius)
            painter.setClipPath(clip)

            painter.fillRect(bar_rect, self._palette.bar_track)

            cycle = (t * 0.62) % 1.45 - 0.35
            shimmer_x = left_x + cycle * bar_w
            shimmer_w = bar_w * 0.56
            shimmer = QLinearGradient(shimmer_x, 0.0, shimmer_x + shimmer_w, 0.0)
            shimmer.setColorAt(0.0, QColor(96, 165, 250, 0))
            shimmer.setColorAt(0.28, QColor("#60A5FA"))
            shimmer.setColorAt(0.54, QColor("#818CF8"))
            shimmer.setColorAt(0.78, QColor("#E879F9"))
            shimmer.setColorAt(1.0, QColor(232, 121, 249, 0))
            painter.fillRect(bar_rect, shimmer)
            painter.restore()

    def _draw_subtitle(
        self,
        painter: QPainter,
        t: float,
        left_x: float,
        cursor_y: float,
        fm_sub: QFontMetricsF,
        sub_h: float,
    ) -> None:
        s = self._s
        subtitle = self.ctx.subtitle
        effect = self._subtitle_effect
        is_dark = self.ctx.theme == "dark"

        if effect == "typewriter":
            fade_p = _ease_out_cubic(_anim_progress(t, 0.40, 0.52))
            if fade_p <= 0.001:
                return
            total_len = len(subtitle)
            type_p = _anim_progress(t, 0.42, 1.45)
            count = int(math.ceil(type_p * total_len)) if type_p > 0.0 else 0
            count = max(0, min(total_len, count))
            visible_text = subtitle[:count]
            baseline_y = cursor_y + fm_sub.ascent()

            painter.save()
            painter.setFont(self._subtitle_font)
            if visible_text:
                painter.setPen(_with_alpha(self._palette.subtitle_color, fade_p))
                painter.drawText(QPointF(left_x, baseline_y), visible_text)

            # Blinking glowing vertical starlight cursor (~1.1Hz smooth pulse, peaks near t=1.35s).
            adv = fm_sub.horizontalAdvance(visible_text) if visible_text else 0.0
            cursor_x = left_x + adv + 4.5 * s
            cur_h = fm_sub.ascent() * 0.96
            cur_y = baseline_y - cur_h + fm_sub.descent() * 0.14
            cur_w = max(1.8, 2.2 * s)
            blink = 0.32 + 0.68 * (0.5 + 0.5 * math.cos(math.tau * 1.1 * (t - 1.35)))
            cur_alpha = fade_p * blink
            cur_color = QColor("#A5B4FC") if is_dark else QColor("#6366F1")

            # Soft radial cursor aura for starlight feel.
            halo_r = 12.0 * s
            halo_center = QPointF(cursor_x + cur_w * 0.5, cur_y + cur_h * 0.5)
            halo = QRadialGradient(halo_center, halo_r)
            halo.setColorAt(0.0, _with_alpha(cur_color, cur_alpha * (0.72 if is_dark else 0.44)))
            halo.setColorAt(0.5, _with_alpha(cur_color, cur_alpha * (0.28 if is_dark else 0.18)))
            halo.setColorAt(1.0, _with_alpha(cur_color, 0.0))
            painter.setPen(Qt.NoPen)
            painter.setBrush(halo)
            painter.drawEllipse(QRectF(halo_center.x() - halo_r, halo_center.y() - halo_r, halo_r * 2.0, halo_r * 2.0))

            painter.setBrush(_with_alpha(cur_color, cur_alpha))
            painter.drawRoundedRect(QRectF(cursor_x, cur_y, cur_w, cur_h), cur_w * 0.5, cur_w * 0.5)
            painter.restore()
            return

        if effect == "shimmer":
            reveal_p = _ease_out_cubic(_anim_progress(t, 0.42, 1.05))
            if reveal_p <= 0.001:
                return
            full_w = fm_sub.horizontalAdvance(subtitle)
            baseline_y = cursor_y + fm_sub.ascent()
            clip_rect = QRectF(
                left_x - 3.0 * s,
                cursor_y - 3.0 * s,
                (full_w + 10.0 * s) * reveal_p,
                sub_h + 8.0 * s,
            )

            painter.save()
            painter.setClipRect(clip_rect)
            painter.setFont(self._subtitle_font)
            painter.setPen(_with_alpha(self._palette.subtitle_color, min(1.0, reveal_p * 1.4)))
            painter.drawText(QPointF(left_x, baseline_y), subtitle)

            # Silky iridescent shimmer wave sweeping left-to-right (0.55s..1.85s, every 2.6s).
            if t >= 0.55:
                cycle = (t - 0.55) % 2.6
                if cycle <= 1.30:
                    wave_p = cycle / 1.30
                    band_w = max(110.0 * s, full_w * 0.48)
                    center_x = (left_x - band_w * 0.5) + wave_p * (full_w + band_w)
                    band_x = center_x - band_w * 0.5
                    grad = QLinearGradient(band_x, 0.0, band_x + band_w, 0.0)
                    if is_dark:
                        grad.setColorAt(0.0, QColor(147, 197, 253, 0))
                        grad.setColorAt(0.28, QColor(147, 197, 253, 230))
                        grad.setColorAt(0.50, QColor(255, 255, 255, 255))
                        grad.setColorAt(0.72, QColor(232, 121, 249, 230))
                        grad.setColorAt(1.0, QColor(232, 121, 249, 0))
                    else:
                        grad.setColorAt(0.0, QColor(99, 102, 241, 0))
                        grad.setColorAt(0.26, QColor(99, 102, 241, 245))
                        grad.setColorAt(0.50, QColor(236, 72, 153, 255))
                        grad.setColorAt(0.74, QColor(139, 92, 246, 245))
                        grad.setColorAt(1.0, QColor(139, 92, 246, 0))
                    painter.setPen(QPen(QBrush(grad), 1.0))
                    painter.drawText(QPointF(left_x, baseline_y), subtitle)
            painter.restore()
            return

        # Default "fade_up" (0.44s..1.04s)
        sub_p = _ease_out_cubic(_anim_progress(t, 0.44, 1.04))
        if sub_p > 0.001:
            slide = (1.0 - sub_p) * 16.0 * s
            baseline_y = cursor_y + slide + fm_sub.ascent()
            painter.save()
            painter.setFont(self._subtitle_font)
            painter.setPen(_with_alpha(self._palette.subtitle_color, sub_p))
            painter.drawText(QPointF(left_x, baseline_y), subtitle)
            painter.restore()

    def _draw_fallback_logo_star(self, painter: QPainter, center: QPointF, radius: float) -> None:
        painter.save()
        painter.translate(center)
        grad = QLinearGradient(-radius, -radius, radius, radius)
        grad.setColorAt(0.0, QColor("#60A5FA"))
        grad.setColorAt(0.5, QColor("#6366F1"))
        grad.setColorAt(1.0, QColor("#C084FC"))

        pen = QPen(QBrush(grad), 3.6 * self._s, Qt.SolidLine, Qt.RoundCap)
        painter.setPen(pen)
        painter.setBrush(Qt.NoBrush)
        arc = QPainterPath()
        arc.moveTo(-radius * 1.08, radius * 0.92)
        arc.cubicTo(-radius * 0.62, -radius * 1.25, radius * 0.62, -radius * 1.25, radius * 1.08, radius * 0.92)
        painter.drawPath(arc)

        painter.save()
        painter.translate(0.0, radius * 0.08)
        painter.setPen(Qt.NoPen)
        painter.setBrush(grad)
        painter.scale(radius * 0.72, radius * 0.72)
        painter.drawPath(self._unit_star_path)
        painter.scale(0.46, 0.46)
        painter.setBrush(QColor(255, 255, 255, 220))
        painter.drawPath(self._unit_star_path)
        painter.restore()

        painter.save()
        painter.translate(radius * 0.88, -radius * 0.72)
        painter.setPen(Qt.NoPen)
        painter.setBrush(grad)
        painter.scale(radius * 0.24, radius * 0.24)
        painter.drawPath(self._unit_star_path)
        painter.restore()
        painter.restore()

    def _draw_sticker_pill(self, painter: QPainter, t: float) -> None:
        if self._sticker_pixmap is None:
            return
        raw_p = _anim_progress(t, 0.55, 1.05)
        if raw_p <= 0.001:
            return
        ease_slide = _ease_out_back(raw_p, overshoot=1.35)
        alpha = _ease_out_cubic(raw_p)

        s = self._s
        pill_x = 42.0 * s
        pill_h = 64.0 * s
        pill_y = self._h - 104.0 * s + (1.0 - ease_slide) * 18.0 * s
        radius = 32.0 * s

        sticker_w = self._sticker_pixmap.width() / self._dpr
        sticker_h = self._sticker_pixmap.height() / self._dpr
        sticker_left = pill_x + 11.0 * s
        sticker_top = pill_y + pill_h - sticker_h - 4.0 * s

        tag_text = f"✦ Gemini · {self.ctx.sticker_label}" if self.ctx.sticker_label else "✦ Gemini"
        caption_text = self.ctx.sticker_caption or ""

        fm_tag = QFontMetricsF(self._pill_tag_font)
        fm_cap = QFontMetricsF(self._pill_caption_font)
        text_w = max(
            fm_tag.horizontalAdvance(tag_text),
            fm_cap.horizontalAdvance(caption_text) if caption_text else 0.0,
        )
        text_x = sticker_left + sticker_w + 13.0 * s
        pill_w = max(196.0 * s, min((text_x - pill_x) + text_w + 26.0 * s, self._w * 0.42))
        pill_rect = QRectF(pill_x, pill_y, pill_w, pill_h)

        painter.save()
        painter.setOpacity(alpha)

        # Layered soft shadow for frosted elevation.
        painter.setPen(Qt.NoPen)
        painter.setBrush(self._palette.pill_shadow_soft)
        painter.drawRoundedRect(pill_rect.adjusted(-4.0 * s, 2.0 * s, 4.0 * s, 10.0 * s), radius + 4.0 * s, radius + 4.0 * s)
        painter.setBrush(self._palette.pill_shadow)
        painter.drawRoundedRect(pill_rect.adjusted(0.0, 4.0 * s, 0.0, 6.0 * s), radius, radius)

        # Translucent frosted pill body with subtle top highlight sheen.
        painter.setBrush(self._palette.pill_fill)
        painter.setPen(Qt.NoPen)
        painter.drawRoundedRect(pill_rect, radius, radius)

        painter.save()
        clip = QPainterPath()
        clip.addRoundedRect(pill_rect, radius, radius)
        painter.setClipPath(clip)
        sheen = QLinearGradient(0.0, pill_y, 0.0, pill_y + pill_h * 0.55)
        sheen.setColorAt(0.0, self._palette.pill_sheen)
        sheen.setColorAt(1.0, _with_alpha(self._palette.pill_sheen, 0.0))
        painter.fillRect(pill_rect, sheen)
        painter.restore()

        painter.setBrush(Qt.NoBrush)
        painter.setPen(QPen(self._palette.pill_border, 1.0 * s))
        painter.drawRoundedRect(pill_rect, radius, radius)

        # Die-cut Gemini sticker slightly breaking top edge.
        painter.drawPixmap(
            QRectF(sticker_left, sticker_top, sticker_w, sticker_h),
            self._sticker_pixmap,
            QRectF(self._sticker_pixmap.rect()),
        )

        # Micro-tag + main caption text, centered vertically inside pill.
        if caption_text:
            gap = 3.0 * s
            block_h = fm_tag.height() + gap + fm_cap.height()
            block_top = pill_y + (pill_h - block_h) * 0.5
            painter.setFont(self._pill_tag_font)
            painter.setPen(self._palette.pill_tag_color)
            painter.drawText(QPointF(text_x, block_top + fm_tag.ascent()), tag_text)

            painter.setFont(self._pill_caption_font)
            painter.setPen(self._palette.pill_caption_color)
            painter.drawText(QPointF(text_x, block_top + fm_tag.height() + gap + fm_cap.ascent()), caption_text)
        else:
            painter.setFont(self._pill_tag_font)
            painter.setPen(self._palette.pill_tag_color)
            base_y = pill_y + (pill_h - fm_tag.height()) * 0.5 + fm_tag.ascent()
            painter.drawText(QPointF(text_x, base_y), tag_text)

        painter.restore()

    def _draw_skip_hint(self, painter: QPainter, t: float) -> None:
        hint_p = _ease_out_cubic(_anim_progress(t, 0.65, 1.15))
        if hint_p <= 0.001:
            return
        hint_text = "按 Esc 或点击跳过"
        s = self._s
        fm = QFontMetricsF(self._skip_font)
        text_w = fm.horizontalAdvance(hint_text)
        pad_x = 14.0 * s
        chip_h = 30.0 * s
        chip_w = text_w + pad_x * 2.0
        chip_x = self._w - 42.0 * s - chip_w
        # Align bottom edge cleanly with the bottom-left sticker pill (h - 40 * s).
        chip_y = self._h - 40.0 * s - chip_h
        chip_rect = QRectF(chip_x, chip_y, chip_w, chip_h)
        radius = chip_h * 0.5

        painter.save()
        painter.setOpacity(hint_p)
        is_dark = self.ctx.theme == "dark"
        bg_alpha = 152 if is_dark else 182
        border_alpha = 56 if is_dark else 58
        painter.setBrush(_with_alpha(self._palette.pill_fill, bg_alpha / 255.0))
        painter.setPen(QPen(_with_alpha(self._palette.pill_border, border_alpha / 255.0), 1.0 * s))
        painter.drawRoundedRect(chip_rect, radius, radius)

        painter.setFont(self._skip_font)
        text_alpha = 0.68 if is_dark else 0.66
        painter.setPen(_with_alpha(self._palette.skip_hint_color, text_alpha))
        baseline_y = chip_y + (chip_h - fm.height()) * 0.5 + fm.ascent()
        painter.drawText(QPointF(chip_x + pad_x, baseline_y), hint_text)
        painter.restore()


def run_native_splash(ctx: SplashContext) -> int:
    """Initialize Qt if needed, display the fullscreen native splash, and return 0 on clean exit."""
    app = QApplication.instance()
    if app is None:
        QApplication.setAttribute(Qt.AA_EnableHighDpiScaling, True)
        QApplication.setAttribute(Qt.AA_UseHighDpiPixmaps, True)
        try:
            QGuiApplication.setHighDpiScaleFactorRoundingPolicy(
                Qt.HighDpiScaleFactorRoundingPolicy.PassThrough
            )
        except AttributeError:
            pass
        app = QApplication([])

    window = NativeSplashWindow(ctx)
    window.show()
    window.raise_()
    window.activateWindow()
    window.setFocus(Qt.ActiveWindowFocusReason)
    window.start()
    app.exec_()
    return 0
