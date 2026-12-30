from __future__ import annotations

import json
import sys
from pathlib import Path

from PyQt5.QtCore import (
    QElapsedTimer,
    QEvent,
    Qt,
    QTimer,
    QUrl,
)
from PyQt5.QtGui import (
    QColor,
    QCursor,
    QGuiApplication,
    QKeyEvent,
    QPalette,
)
from PyQt5.QtWebEngineWidgets import (
    QWebEngineScript,
    QWebEngineSettings,
    QWebEngineView,
)
from PyQt5.QtWidgets import QApplication, QMainWindow, QWidget

from src.core.audio import ChimePlayer
from src.renderers.base import SplashContext

_FRAME_INTERVAL_MS = 16
_READY_POLL_INTERVAL_MS = 80
_LOAD_GUARD_MS = 1500
_SKIP_SENTINEL = "__SPLASH_SKIP__"
_SPLASH_HTML_PATH = Path(__file__).resolve().parents[2] / "web" / "splash.html"


def _write_stderr(msg: str) -> None:
    if sys.stderr is not None:
        sys.stderr.write(msg)


def _ease_out_cubic(t: float) -> float:
    clamped = 0.0 if t <= 0.0 else (1.0 if t >= 1.0 else t)
    u = 1.0 - clamped
    return 1.0 - u * u * u


def _path_to_file_url(path: Path | None) -> str:
    if path is None:
        return ""
    try:
        candidate = Path(path)
        if not candidate.is_file():
            return ""
        return QUrl.fromLocalFile(str(candidate.resolve())).toString()
    except OSError:
        return ""


def _safe_js_json(payload: dict[str, object]) -> str:
    return json.dumps(payload, ensure_ascii=False).replace("</", "<\\/")


def _build_config_payload(ctx: SplashContext) -> dict[str, object]:
    return {
        "theme": ctx.theme,
        "animationPreset": ctx.animation_preset,
        "subtitleEffect": ctx.subtitle_effect,
        "brandTitle": ctx.brand_title,
        "subtitle": ctx.subtitle,
        "heroFadeInMs": max(0, int(ctx.hero_fade_in_ms)),
        "logoUrl": _path_to_file_url(ctx.logo_svg_path),
        "heroUrl": _path_to_file_url(ctx.hero_image_path),
        "stickerUrl": _path_to_file_url(ctx.sticker_image_path),
        "stickerLabel": ctx.sticker_label,
        "stickerCaption": ctx.sticker_caption,
        "standalone": False,
    }


class WebSplashWindow(QMainWindow):
    """Frameless fullscreen QtWebEngine shell hosting web/splash.html."""

    def __init__(self, ctx: SplashContext, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.ctx = ctx
        self._bg_hex = "#080B1A" if ctx.theme == "dark" else "#FAF8FF"
        self._bg_color = QColor(self._bg_hex)

        self._config_payload = _build_config_payload(ctx)
        self._config_json = _safe_js_json(self._config_payload)
        preload_payload = dict(self._config_payload)
        preload_payload["deferPlay"] = True
        self._preload_json = _safe_js_json(preload_payload)

        self.setWindowTitle(ctx.brand_title or "Antigravity")
        self.setWindowFlags(Qt.FramelessWindowHint | Qt.WindowStaysOnTopHint | Qt.Tool)
        self.setAttribute(Qt.WA_QuitOnClose, True)
        self.setFocusPolicy(Qt.StrongFocus)
        self.setAutoFillBackground(True)
        palette = self.palette()
        palette.setColor(QPalette.Window, self._bg_color)
        self.setPalette(palette)
        self.setStyleSheet(f"QMainWindow {{ background-color: {self._bg_hex}; }}")

        screen = QGuiApplication.screenAt(QCursor.pos()) or QApplication.primaryScreen()
        if screen is not None:
            self.setGeometry(screen.geometry())
        else:
            self.setGeometry(0, 0, 1920, 1080)

        self._started = False
        self._finished = False
        self._phase = "loading"
        self._fade_out_start_ms = 0
        self._fade_out_duration_ms = max(0, int(ctx.fade_out_ms))
        self._fade_out_start_opacity = 1.0
        self._last_ready_poll_ms = -_READY_POLL_INTERVAL_MS
        self._screenshot_taken = False
        self._current_opacity = 0.0
        self.setWindowOpacity(0.0)

        self._elapsed_timer = QElapsedTimer()
        self._frame_timer = QTimer(self)
        self._frame_timer.setTimerType(Qt.PreciseTimer)
        self._frame_timer.setInterval(_FRAME_INTERVAL_MS)
        self._frame_timer.timeout.connect(self._on_tick)

        self._load_guard_timer = QTimer(self)
        self._load_guard_timer.setSingleShot(True)
        self._load_guard_timer.setInterval(_LOAD_GUARD_MS)
        self._load_guard_timer.timeout.connect(self._on_load_guard_timeout)

        self._chime: ChimePlayer | None = None
        if ctx.audio_wav_path is not None:
            self._chime = ChimePlayer(ctx.audio_wav_path, ctx.sound_volume, parent=self)

        self.view = QWebEngineView(self)
        self.view.setContentsMargins(0, 0, 0, 0)
        self.view.setContextMenuPolicy(Qt.NoContextMenu)
        self.view.setFocusPolicy(Qt.StrongFocus)
        page = self.view.page()
        page.setBackgroundColor(self._bg_color)

        settings = self.view.settings()
        settings.setAttribute(QWebEngineSettings.LocalContentCanAccessFileUrls, True)
        if hasattr(QWebEngineSettings, "ShowScrollBars"):
            settings.setAttribute(QWebEngineSettings.ShowScrollBars, False)

        # Inject embedded config at DocumentCreation so standalone chrome never flashes.
        preload_script = QWebEngineScript()
        preload_script.setName("antigravity_splash_preload")
        preload_script.setInjectionPoint(QWebEngineScript.DocumentCreation)
        preload_script.setWorldId(QWebEngineScript.MainWorld)
        preload_script.setRunsOnSubFrames(False)
        preload_script.setSourceCode(
            "window.__SPLASH_EMBEDDED__ = true;"
            f"window.__SPLASH_CONFIG__ = {self._preload_json};"
        )
        page.scripts().insert(preload_script)

        self.setCentralWidget(self.view)
        if self.centralWidget() is not None:
            self.centralWidget().setContentsMargins(0, 0, 0, 0)

        self._filtered_proxies: set[int] = set()
        self.installEventFilter(self)
        self.view.installEventFilter(self)
        self._attach_focus_proxy_filter()

        self.view.titleChanged.connect(self._on_title_changed)
        self.view.loadFinished.connect(self._on_load_finished)

        self._load_guard_timer.start()
        if _SPLASH_HTML_PATH.is_file():
            self.view.load(QUrl.fromLocalFile(str(_SPLASH_HTML_PATH.resolve())))
        else:
            _write_stderr(f"[web_qt] splash HTML missing: {_SPLASH_HTML_PATH}\n")
            self._begin_presentation()

    def _attach_focus_proxy_filter(self) -> None:
        proxy = self.view.focusProxy()
        if proxy is not None and id(proxy) not in self._filtered_proxies:
            proxy.installEventFilter(self)
            self._filtered_proxies.add(id(proxy))

    def _inject_live_config(self) -> None:
        if self._finished:
            return
        js = (
            f"window.__SPLASH_CONFIG__ = {self._config_json};"
            "if (typeof window.initSplash === 'function') {"
            "  var __root = document.getElementById('splash-root');"
            "  var __playing = Boolean("
            "    window.__SPLASH_PLAYING__ && __root && __root.classList.contains('is-playing')"
            "  );"
            "  if (!__playing) { window.initSplash(window.__SPLASH_CONFIG__); }"
            "}"
        )
        self.view.page().runJavaScript(js)

    def _on_load_finished(self, _ok: bool) -> None:
        self._load_guard_timer.stop()
        self._attach_focus_proxy_filter()
        if not self._started:
            self._begin_presentation()
        else:
            self._inject_live_config()

    def _on_load_guard_timeout(self) -> None:
        self._attach_focus_proxy_filter()
        if not self._started:
            self._begin_presentation()

    def _begin_presentation(self) -> None:
        if self._started or self._finished:
            return
        self._started = True
        self._phase = "active"
        self._load_guard_timer.stop()

        self._inject_live_config()

        self._elapsed_timer.start()
        if self._chime is not None:
            self._chime.play()

        if self.ctx.fade_in_ms <= 0:
            self._current_opacity = 1.0
            self.setWindowOpacity(1.0)
        self._frame_timer.start()
        self.raise_()
        self.activateWindow()
        self.view.setFocus(Qt.ActiveWindowFocusReason)

    def _on_title_changed(self, title: str) -> None:
        if title == _SKIP_SENTINEL:
            self._begin_fade_out(min(180, max(0, self.ctx.fade_out_ms)))

    def eventFilter(self, obj, event) -> bool:  # noqa: N802 - Qt override
        if event is not None:
            ev_type = event.type()
            if obj is self.view and ev_type == QEvent.ChildAdded:
                QTimer.singleShot(0, self._attach_focus_proxy_filter)
            elif ev_type == QEvent.KeyPress and isinstance(event, QKeyEvent):
                if event.key() == Qt.Key_Escape:
                    event.accept()
                    self._begin_fade_out(min(180, max(0, self.ctx.fade_out_ms)))
                    return True
        return super().eventFilter(obj, event)

    def keyPressEvent(self, event: QKeyEvent) -> None:  # noqa: N802 - Qt override
        if event.key() == Qt.Key_Escape:
            event.accept()
            self._begin_fade_out(min(180, max(0, self.ctx.fade_out_ms)))
            return
        super().keyPressEvent(event)

    def showEvent(self, event) -> None:  # noqa: N802 - Qt override
        super().showEvent(event)
        self._attach_focus_proxy_filter()
        self.raise_()
        self.activateWindow()
        self.view.setFocus(Qt.ActiveWindowFocusReason)

    def closeEvent(self, event) -> None:  # noqa: N802 - Qt override
        was_finished = self._finished
        self._finished = True
        self._phase = "closed"
        self._load_guard_timer.stop()
        self._frame_timer.stop()
        if self._chime is not None:
            self._chime.stop()
        super().closeEvent(event)
        if not was_finished:
            app = QApplication.instance()
            if app is not None:
                app.quit()

    def _begin_fade_out(self, duration_ms: int) -> None:
        if self._finished or self._phase == "fading_out":
            return
        if not self._started or duration_ms <= 0:
            self._finish()
            return
        self._phase = "fading_out"
        self._fade_out_start_ms = self._elapsed_timer.elapsed()
        self._fade_out_duration_ms = max(1, int(duration_ms))
        self._fade_out_start_opacity = self._current_opacity

    def _finish(self) -> None:
        if self._finished:
            return
        self._finished = True
        self._phase = "closed"
        self._load_guard_timer.stop()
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

    def _capture_screenshot(self) -> bool:
        if self._screenshot_taken or self.ctx.screenshot_path is None:
            return True
        self._screenshot_taken = True
        target = Path(self.ctx.screenshot_path)
        try:
            target.parent.mkdir(parents=True, exist_ok=True)
            pixmap = self.grab()
            if pixmap.isNull():
                _write_stderr(f"[web_qt] screenshot grab returned null pixmap: {target}\n")
                return False
            saved = pixmap.save(str(target), "PNG")
            if not saved:
                _write_stderr(f"[web_qt] failed to save screenshot: {target}\n")
            return bool(saved)
        except Exception as exc:
            _write_stderr(f"[web_qt] screenshot error: {exc}\n")
            return False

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

            if self.ctx.screenshot_path is not None:
                if (
                    not self._screenshot_taken
                    and opacity >= 1.0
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


def run_web_splash(ctx: SplashContext) -> int:
    """Initialize QtWebEngine if needed, display the fullscreen web splash, and return 0."""
    app = QApplication.instance()
    if app is None:
        QApplication.setAttribute(Qt.AA_EnableHighDpiScaling, True)
        QApplication.setAttribute(Qt.AA_UseHighDpiPixmaps, True)
        QApplication.setAttribute(Qt.AA_ShareOpenGLContexts, True)
        try:
            QGuiApplication.setHighDpiScaleFactorRoundingPolicy(
                Qt.HighDpiScaleFactorRoundingPolicy.PassThrough
            )
        except AttributeError:
            pass
        app = QApplication([])

    window = WebSplashWindow(ctx)
    window.show()
    app.exec_()
    return 0
