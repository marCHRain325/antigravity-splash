from __future__ import annotations

from typing import Any

from src.renderers.base import SplashContext, ThemeMode

__all__ = [
    "SplashContext",
    "ThemeMode",
    "NativeSplashWindow",
    "run_native_splash",
    "WebSplashWindow",
    "run_web_splash",
]


def __getattr__(name: str) -> Any:
    if name in {"NativeSplashWindow", "run_native_splash"}:
        from src.renderers import native_qt

        return getattr(native_qt, name)
    if name in {"WebSplashWindow", "run_web_splash"}:
        from src.renderers import web_qt

        return getattr(web_qt, name)
    raise AttributeError(f"module {__name__!r} has no attribute {name!r}")
