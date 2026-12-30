from __future__ import annotations

import argparse
import ctypes
import sys
from dataclasses import replace
from pathlib import Path
from typing import Callable

from src.core.assets import resolve_assets
from src.core.config import (
    VALID_ANIMATION_PRESETS,
    VALID_SUBTITLE_EFFECTS,
    discover_antigravity_launch_target,
    load_config,
    merge_launch_args,
    resolve_theme,
)
from src.core.process import SingleInstanceLock, WindowReadyWatcher, launch_antigravity
from src.renderers.base import SplashContext

PROJECT_ROOT = Path(__file__).resolve().parent.parent


def build_parser() -> argparse.ArgumentParser:
    """Build the command-line argument parser for the Antigravity splash launcher."""
    parser = argparse.ArgumentParser(
        prog="antigravity-splash",
        description="Launch Antigravity with a customizable Gemini startup splash.",
    )
    parser.add_argument(
        "--engine",
        choices=("native", "web"),
        default=None,
        help="Override splash rendering engine (native or web).",
    )
    parser.add_argument(
        "--theme",
        choices=("light", "dark", "auto", "random"),
        default=None,
        help="Override splash theme mode.",
    )
    parser.add_argument(
        "--animation",
        choices=VALID_ANIMATION_PRESETS,
        default=None,
        help="Override splash animation preset.",
    )
    parser.add_argument(
        "--subtitle-effect",
        choices=VALID_SUBTITLE_EFFECTS,
        default=None,
        help="Override splash subtitle text effect.",
    )
    parser.add_argument(
        "--subtitle",
        type=str,
        default=None,
        help="Override splash subtitle text if non-empty.",
    )
    parser.add_argument(
        "--brand-title",
        type=str,
        default=None,
        help="Override splash brand title if non-empty.",
    )
    parser.add_argument(
        "--hero-fade-in",
        type=int,
        default=None,
        metavar="MS",
        help="Override hero illustration fade-in duration in milliseconds (0-3000).",
    )
    parser.add_argument(
        "--preview",
        action="store_true",
        help="Play splash only without launching Antigravity.exe or acquiring the mutex.",
    )
    parser.add_argument(
        "--no-sound",
        action="store_true",
        help="Disable startup chime audio for this run.",
    )
    parser.add_argument(
        "--no-sticker",
        action="store_true",
        help="Disable the corner sticker pill for this run.",
    )
    parser.add_argument(
        "--config",
        type=Path,
        default=PROJECT_ROOT / "config.json",
        help="Path to config JSON file (defaults to <project>/config.json).",
    )
    parser.add_argument(
        "--screenshot",
        type=Path,
        default=None,
        help="Optional PNG output path for automated visual verification.",
    )
    parser.add_argument(
        "--screenshot-at",
        type=int,
        default=1400,
        help="Milliseconds after splash start to capture --screenshot (default: 1400).",
    )
    parser.add_argument(
        "--pass-arg",
        action="append",
        default=[],
        metavar="ARG",
        help="Forward an argument to Antigravity.exe (repeatable).",
    )
    return parser


def _show_info_messagebox(message: str, title: str = "Antigravity 启动器提示") -> None:
    """Show a non-crashing Win32 informational dialog with explicit ctypes signatures."""
    try:
        windll = getattr(ctypes, "windll", None)
        user32 = getattr(windll, "user32", None)
        if user32 is not None:
            msg_box = user32.MessageBoxW
            msg_box.argtypes = (
                ctypes.c_void_p,
                ctypes.c_wchar_p,
                ctypes.c_wchar_p,
                ctypes.c_uint,
            )
            msg_box.restype = ctypes.c_int
            msg_box(0, message, title, 0x00000040)
    except Exception:
        pass


def _show_missing_exe_notice(config_path: Path) -> None:
    """Show a non-crashing Win32 notice when Antigravity.exe cannot be located."""
    message = (
        "未能自动定位 Antigravity.exe。\n\n"
        f"请在配置文件中设置 \"antigravity_exe\" 字段为实际可执行文件路径：\n{config_path}"
    )
    _show_info_messagebox(message)


def _show_launch_failed_notice(exe_path: Path, config_path: Path) -> None:
    """Show a non-crashing Win32 notice when launching Antigravity.exe fails."""
    message = (
        f"无法启动 Antigravity.exe：\n{exe_path}\n\n"
        "请检查文件权限、杀毒软件拦截情况，或确认配置文件中的 \"antigravity_exe\" 路径是否正确：\n"
        f"{config_path}"
    )
    _show_info_messagebox(message)


def _run_selected_engine(engine: str, ctx: SplashContext) -> int:
    """Import and invoke only the requested renderer to avoid unused QtWebEngine overhead."""
    if engine == "web":
        from src.renderers.web_qt import run_web_splash

        return run_web_splash(ctx)

    from src.renderers.native_qt import run_native_splash

    return run_native_splash(ctx)


def _normalize_pass_args(raw_argv: list[str]) -> list[str]:
    """Rewrite `--pass-arg <val>` into `--pass-arg=<val>` so `-`-prefixed values pass argparse."""
    normalized: list[str] = []
    idx = 0
    while idx < len(raw_argv):
        token = raw_argv[idx]
        if token == "--":
            normalized.extend(raw_argv[idx:])
            break
        if token == "--pass-arg" and idx + 1 < len(raw_argv):
            normalized.append(f"--pass-arg={raw_argv[idx + 1]}")
            idx += 2
            continue
        normalized.append(token)
        idx += 1
    return normalized


def main(argv: list[str] | None = None) -> int:
    """CLI entrypoint orchestrating config, single-instance lock, launch, and splash UI."""
    parser = build_parser()
    raw_argv = list(sys.argv[1:] if argv is None else argv)
    args, unknown_args = parser.parse_known_args(_normalize_pass_args(raw_argv))
    if "--" in unknown_args:
        sep_idx = unknown_args.index("--")
        unknown_args = [*unknown_args[:sep_idx], *unknown_args[sep_idx + 1 :]]
    passthrough_args = [*args.pass_arg, *unknown_args]

    config_path: Path = args.config
    config = load_config(config_path)

    lock = None if args.preview else SingleInstanceLock()
    try:
        if lock is not None and not lock.acquire():
            return 0
        engine = args.engine or config.renderer
        theme = resolve_theme(args.theme or config.theme)
        animation_preset = args.animation or config.animation_preset
        subtitle_effect = args.subtitle_effect or config.subtitle_effect
        brand_title = (
            args.brand_title.strip()
            if (args.brand_title and args.brand_title.strip())
            else config.brand_title
        )
        effective_cfg = replace(
            config,
            sound_enabled=False if args.no_sound else config.sound_enabled,
            sticker_enabled=False if args.no_sticker else config.sticker_enabled,
        )
        assets = resolve_assets(PROJECT_ROOT, theme, effective_cfg)
        subtitle = (
            args.subtitle.strip()
            if (args.subtitle and args.subtitle.strip())
            else assets.subtitle
        )
        audio_wav_path = None if args.no_sound else assets.audio_wav_path

        missing_exe = False
        launch_failed_exe: Path | None = None
        is_ready_cb: Callable[[], bool]
        if args.preview:
            is_ready_cb = lambda: True
        else:
            launch_target = discover_antigravity_launch_target(
                config.antigravity_exe,
                inherit_shortcut_args=config.inherit_shortcut_args,
            )
            if launch_target is not None:
                watcher = WindowReadyWatcher()
                watcher.snapshot_existing_windows()
                launch_args = merge_launch_args(
                    launch_target.args,
                    config.antigravity_args,
                    passthrough_args,
                )
                proc = launch_antigravity(
                    launch_target.exe_path,
                    extra_args=launch_args,
                    cwd=launch_target.cwd,
                )
                if proc is None:
                    launch_failed_exe = launch_target.exe_path
                    is_ready_cb = lambda: True
                else:
                    is_ready_cb = watcher.is_ready
            else:
                missing_exe = True
                is_ready_cb = lambda: True

        hero_fade_in_ms = (
            max(0, min(3000, args.hero_fade_in))
            if args.hero_fade_in is not None
            else config.hero_fade_in_ms
        )
        ctx = SplashContext(
            theme=theme,
            brand_title=brand_title,
            subtitle=subtitle,
            logo_svg_path=assets.logo_svg_path,
            hero_image_path=assets.hero_image_path,
            sticker_image_path=assets.sticker_image_path,
            sticker_label=assets.sticker_label,
            sticker_caption=assets.sticker_caption,
            audio_wav_path=audio_wav_path,
            sound_volume=config.sound_volume,
            min_duration_ms=config.min_duration_ms,
            max_duration_ms=config.max_duration_ms,
            fade_in_ms=config.fade_in_ms,
            fade_out_ms=config.fade_out_ms,
            is_ready_callback=is_ready_cb,
            screenshot_path=args.screenshot,
            screenshot_at_ms=max(0, args.screenshot_at),
            animation_preset=animation_preset,
            subtitle_effect=subtitle_effect,
            hero_fade_in_ms=hero_fade_in_ms,
        )

        _run_selected_engine(engine, ctx)

        if not args.preview:
            if missing_exe:
                _show_missing_exe_notice(config_path)
            elif launch_failed_exe is not None:
                _show_launch_failed_notice(launch_failed_exe, config_path)

        return 0
    finally:
        if lock is not None:
            lock.release()


if __name__ == "__main__":
    raise SystemExit(main())
