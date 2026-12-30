from __future__ import annotations

import ctypes
import json
import math
import os
import random
import shlex
import shutil
import struct
import subprocess
import tempfile
from collections.abc import Mapping
from dataclasses import asdict, dataclass, field
from datetime import datetime
from pathlib import Path
from typing import Any, Literal

AnimationPreset = Literal["starlight", "meteor", "sakura", "minimal"]
SubtitleEffect = Literal["fade_up", "typewriter", "shimmer"]
VALID_ANIMATION_PRESETS: tuple[AnimationPreset, ...] = ("starlight", "meteor", "sakura", "minimal")
VALID_SUBTITLE_EFFECTS: tuple[SubtitleEffect, ...] = ("fade_up", "typewriter", "shimmer")

_VALID_RENDERERS = ("native", "web")
_VALID_THEMES = ("light", "dark", "auto", "random")


def _default_quotes() -> dict[str, list[str]]:
    return {
        "light": [
            "Where logic meets starlight.",
            "Blossoms of code, guided by starlight.",
            "Weightless ideas, bright as dawn.",
        ],
        "dark": [
            "Beyond gravity, coded in starlight.",
            "Drift among stars, build the extraordinary.",
            "Where quiet code lights up the cosmos.",
        ],
    }


def _default_sticker_captions() -> list[str]:
    return [
        "正在唤醒双子星...",
        "今日也要写出优雅代码",
        "引力校准中，准备起飞",
        "Debug 守护已就绪",
    ]


@dataclass
class AppConfig:
    """Configuration for the Antigravity startup animation launcher."""

    renderer: Literal["native", "web"] = "native"
    theme: Literal["light", "dark", "auto", "random"] = "auto"
    min_duration_ms: int = 2800
    max_duration_ms: int = 4200
    fade_in_ms: int = 350
    fade_out_ms: int = 450
    hero_fade_in_ms: int = 1000
    sound_enabled: bool = True
    sound_volume: float = 0.45
    sticker_enabled: bool = True
    antigravity_exe: str = ""
    antigravity_args: list[str] = field(default_factory=list)
    inherit_shortcut_args: bool = True
    brand_title: str = "Antigravity"
    quotes: dict[str, list[str]] = field(default_factory=_default_quotes)
    sticker_captions: list[str] = field(default_factory=_default_sticker_captions)
    animation_preset: AnimationPreset = "starlight"
    subtitle_effect: SubtitleEffect = "fade_up"


@dataclass(frozen=True)
class ShortcutInfo:
    """Parsed metadata from a Windows .lnk shortcut file."""

    target_path: Path | None
    args: list[str]
    working_dir: Path | None
    raw_arguments: str = ""


@dataclass(frozen=True)
class LaunchTarget:
    """Resolved Antigravity executable, inherited/merged arguments, and working directory."""

    exe_path: Path
    args: list[str]
    cwd: Path | None = None


def _coerce_int(value: Any, default: int) -> int:
    if isinstance(value, bool):
        return default
    try:
        return int(value)
    except (TypeError, ValueError, OverflowError):
        return default


def _coerce_float(value: Any, default: float) -> float:
    if isinstance(value, bool):
        return default
    try:
        parsed = float(value)
    except (TypeError, ValueError):
        return default
    return parsed if math.isfinite(parsed) else default


def _non_empty_str_list(value: Any, fallback: list[str]) -> list[str]:
    if not isinstance(value, list):
        return list(fallback)
    cleaned = [item.strip() for item in value if isinstance(item, str) and item.strip()]
    return cleaned if cleaned else list(fallback)


def _optional_str_list(value: Any) -> list[str]:
    if not isinstance(value, list):
        return []
    return [item.strip() for item in value if isinstance(item, str) and item.strip()]


def _normalize_raw_config(raw: Mapping[str, Any]) -> AppConfig:
    """Normalize a raw config mapping against AppConfig defaults and bounds."""
    defaults = AppConfig()

    renderer_raw = raw.get("renderer")
    renderer: Literal["native", "web"] = (
        renderer_raw if renderer_raw in _VALID_RENDERERS else defaults.renderer
    )

    theme_raw = raw.get("theme")
    theme: Literal["light", "dark", "auto", "random"] = (
        theme_raw if theme_raw in _VALID_THEMES else defaults.theme
    )

    animation_raw = raw.get("animation_preset")
    animation_preset: AnimationPreset = (
        animation_raw if animation_raw in VALID_ANIMATION_PRESETS else defaults.animation_preset
    )

    subtitle_effect_raw = raw.get("subtitle_effect")
    subtitle_effect: SubtitleEffect = (
        subtitle_effect_raw
        if subtitle_effect_raw in VALID_SUBTITLE_EFFECTS
        else defaults.subtitle_effect
    )

    min_duration_ms = max(300, _coerce_int(raw.get("min_duration_ms"), defaults.min_duration_ms))
    max_duration_ms = max(
        min_duration_ms, _coerce_int(raw.get("max_duration_ms"), defaults.max_duration_ms)
    )
    fade_in_ms = max(0, min(2000, _coerce_int(raw.get("fade_in_ms"), defaults.fade_in_ms)))
    fade_out_ms = max(0, min(2000, _coerce_int(raw.get("fade_out_ms"), defaults.fade_out_ms)))
    hero_fade_in_ms = max(
        0, min(3000, _coerce_int(raw.get("hero_fade_in_ms"), defaults.hero_fade_in_ms))
    )
    sound_volume = max(0.0, min(1.0, _coerce_float(raw.get("sound_volume"), defaults.sound_volume)))

    sound_enabled_raw = raw.get("sound_enabled")
    sound_enabled = (
        sound_enabled_raw if isinstance(sound_enabled_raw, bool) else defaults.sound_enabled
    )

    sticker_enabled_raw = raw.get("sticker_enabled")
    sticker_enabled = (
        sticker_enabled_raw if isinstance(sticker_enabled_raw, bool) else defaults.sticker_enabled
    )

    exe_raw = raw.get("antigravity_exe")
    antigravity_exe = exe_raw.strip() if isinstance(exe_raw, str) else defaults.antigravity_exe

    antigravity_args = _optional_str_list(raw.get("antigravity_args"))

    inherit_raw = raw.get("inherit_shortcut_args")
    inherit_shortcut_args = (
        inherit_raw if isinstance(inherit_raw, bool) else defaults.inherit_shortcut_args
    )

    title_raw = raw.get("brand_title")
    brand_title = (
        title_raw.strip()
        if isinstance(title_raw, str) and title_raw.strip()
        else defaults.brand_title
    )

    raw_quotes = raw.get("quotes")
    if isinstance(raw_quotes, dict):
        quotes = {
            "light": _non_empty_str_list(raw_quotes.get("light"), defaults.quotes["light"]),
            "dark": _non_empty_str_list(raw_quotes.get("dark"), defaults.quotes["dark"]),
        }
    else:
        quotes = defaults.quotes

    sticker_captions = _non_empty_str_list(raw.get("sticker_captions"), defaults.sticker_captions)

    return AppConfig(
        renderer=renderer,
        theme=theme,
        min_duration_ms=min_duration_ms,
        max_duration_ms=max_duration_ms,
        fade_in_ms=fade_in_ms,
        fade_out_ms=fade_out_ms,
        hero_fade_in_ms=hero_fade_in_ms,
        sound_enabled=sound_enabled,
        sound_volume=sound_volume,
        sticker_enabled=sticker_enabled,
        antigravity_exe=antigravity_exe,
        antigravity_args=antigravity_args,
        inherit_shortcut_args=inherit_shortcut_args,
        brand_title=brand_title,
        quotes=quotes,
        sticker_captions=sticker_captions,
        animation_preset=animation_preset,
        subtitle_effect=subtitle_effect,
    )


def load_config(config_path: Path) -> AppConfig:
    """Load JSON configuration from disk, merging partials and clamping bounds."""
    try:
        raw_text = config_path.read_text(encoding="utf-8")
        raw = json.loads(raw_text)
    except (OSError, UnicodeDecodeError, json.JSONDecodeError):
        return AppConfig()

    if not isinstance(raw, dict):
        return AppConfig()

    return _normalize_raw_config(raw)


def save_config(config_path: Path, config: AppConfig) -> None:
    """Atomically write normalized configuration to disk while preserving unknown keys."""
    config_path.parent.mkdir(parents=True, exist_ok=True)

    payload: dict[str, Any] = {}
    if config_path.is_file():
        try:
            existing = json.loads(config_path.read_text(encoding="utf-8"))
            if isinstance(existing, dict):
                payload = dict(existing)
        except (OSError, UnicodeDecodeError, json.JSONDecodeError):
            payload = {}

    normalized = _normalize_raw_config(asdict(config))
    payload.update(asdict(normalized))
    serialized = json.dumps(payload, ensure_ascii=False, indent=2) + "\n"

    tmp_path: Path | None = None
    try:
        with tempfile.NamedTemporaryFile(
            dir=config_path.parent,
            delete=False,
            mode="w",
            encoding="utf-8",
            suffix=".tmp",
        ) as tmp_file:
            tmp_path = Path(tmp_file.name)
            tmp_file.write(serialized)
            tmp_file.flush()
        os.replace(tmp_path, config_path)
    except Exception:
        if tmp_path is not None:
            tmp_path.unlink(missing_ok=True)
        raise


def resolve_theme(
    mode: str,
    hour: int | None = None,
    rng: random.Random | None = None,
) -> Literal["light", "dark"]:
    """Resolve theme mode ('light', 'dark', 'auto', 'random') to 'light' or 'dark'."""
    if mode == "light":
        return "light"
    if mode == "dark":
        return "dark"
    if mode == "random":
        chooser = rng or random
        return chooser.choice(["light", "dark"])

    current_hour = datetime.now().hour if hour is None else hour
    return "light" if 6 <= current_hour < 19 else "dark"


def split_windows_args(raw_args: str) -> list[str]:
    """Split a Windows command-line argument string using Win32 CommandLineToArgvW."""
    text = raw_args.strip()
    if not text:
        return []

    if os.name == "nt":
        try:
            shell32 = ctypes.WinDLL("shell32", use_last_error=True)
            kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
            shell32.CommandLineToArgvW.argtypes = [
                ctypes.c_wchar_p,
                ctypes.POINTER(ctypes.c_int),
            ]
            shell32.CommandLineToArgvW.restype = ctypes.POINTER(ctypes.c_wchar_p)
            kernel32.LocalFree.argtypes = [ctypes.c_void_p]
            kernel32.LocalFree.restype = ctypes.c_void_p

            argc = ctypes.c_int(0)
            # Prepend a dummy argv[0] so Windows CommandLineToArgvW parses arg[1:] identically
            # to a real process command line (including leading switches/quotes).
            argv_ptr = shell32.CommandLineToArgvW(f"__dummy__ {text}", ctypes.byref(argc))
            if argv_ptr:
                try:
                    return [argv_ptr[i] for i in range(1, argc.value) if argv_ptr[i]]
                finally:
                    kernel32.LocalFree(argv_ptr)
        except Exception:
            pass

    try:
        tokens = shlex.split(text, posix=False)
    except ValueError:
        return text.split()
    cleaned: list[str] = []
    for tok in tokens:
        if len(tok) >= 2 and tok[0] == '"' and tok[-1] == '"':
            tok = tok[1:-1]
        if tok:
            cleaned.append(tok)
    return cleaned


def _read_cstr_ascii(data: bytes, offset: int, limit: int) -> str:
    if offset <= 0 or offset >= limit:
        return ""
    end = data.find(b"\x00", offset, limit)
    if end == -1:
        end = limit
    return data[offset:end].decode("mbcs", errors="replace")


def _read_cstr_utf16le(data: bytes, offset: int, limit: int) -> str:
    if offset <= 0 or offset + 2 > limit:
        return ""
    pos = offset
    while pos + 2 <= limit:
        if data[pos] == 0 and data[pos + 1] == 0:
            break
        pos += 2
    return data[offset:pos].decode("utf-16-le", errors="replace")


def _extract_link_info_local_path(data: bytes, start: int, size: int) -> str:
    """Extract LocalBasePath (+ CommonPathSuffix) from an MS-SHLLINK LinkInfo block."""
    end = start + size
    if size < 28 or end > len(data):
        return ""
    header_size, flags = struct.unpack_from("<II", data, start + 4)
    if not (flags & 0x01):  # VolumeIDAndLocalBasePath
        return ""

    base = ""
    suffix = ""
    if header_size >= 36 and start + 36 <= end:
        local_u_off, common_u_off = struct.unpack_from("<II", data, start + 28)
        base = _read_cstr_utf16le(data, start + local_u_off, end)
        suffix = _read_cstr_utf16le(data, start + common_u_off, end)
    if not base:
        local_off = struct.unpack_from("<I", data, start + 16)[0]
        common_off = struct.unpack_from("<I", data, start + 24)[0]
        base = _read_cstr_ascii(data, start + local_off, end)
        suffix = _read_cstr_ascii(data, start + common_off, end)

    if not base:
        return ""
    if suffix:
        return str(Path(base) / suffix)
    return base


def parse_windows_shortcut(lnk_path: Path) -> ShortcutInfo | None:
    """Parse a Windows .lnk (MS-SHLLINK) binary in pure Python without spawning a shell."""
    if not lnk_path.is_file():
        return None
    try:
        data = lnk_path.read_bytes()
    except OSError:
        return None

    if len(data) < 76 or struct.unpack_from("<I", data, 0)[0] != 0x4C:
        return None

    flags = struct.unpack_from("<I", data, 20)[0]
    pos = 76
    local_base_path = ""

    try:
        if flags & 0x01:  # HasLinkTargetIDList
            if pos + 2 > len(data):
                return None
            idlist_size = struct.unpack_from("<H", data, pos)[0]
            pos += 2 + idlist_size
            if pos > len(data):
                return None

        if flags & 0x02:  # HasLinkInfo
            if pos + 4 > len(data):
                return None
            linkinfo_size = struct.unpack_from("<I", data, pos)[0]
            if linkinfo_size < 4 or pos + linkinfo_size > len(data):
                return None
            local_base_path = _extract_link_info_local_path(data, pos, linkinfo_size)
            pos += linkinfo_size

        is_unicode = bool(flags & 0x80)
        strings: dict[str, str] = {}
        for bit, name in (
            (0x04, "description"),
            (0x08, "relative_path"),
            (0x10, "working_dir"),
            (0x20, "arguments"),
            (0x40, "icon_location"),
        ):
            if not (flags & bit):
                continue
            if pos + 2 > len(data):
                break
            count = struct.unpack_from("<H", data, pos)[0]
            pos += 2
            byte_len = count * 2 if is_unicode else count
            if pos + byte_len > len(data):
                break
            raw = data[pos : pos + byte_len]
            pos += byte_len
            strings[name] = raw.decode("utf-16-le" if is_unicode else "mbcs", errors="replace")
    except struct.error:
        return None

    target_path: Path | None = None
    if local_base_path:
        target_path = Path(local_base_path)
    elif strings.get("relative_path"):
        rel = strings["relative_path"]
        try:
            target_path = (lnk_path.parent / rel).resolve()
        except OSError:
            target_path = lnk_path.parent / rel

    working_dir = Path(strings["working_dir"]) if strings.get("working_dir") else None
    raw_arguments = strings.get("arguments", "")
    args = split_windows_args(raw_arguments)
    return ShortcutInfo(
        target_path=target_path,
        args=args,
        working_dir=working_dir,
        raw_arguments=raw_arguments,
    )


def _is_self_launcher_shortcut(info: ShortcutInfo) -> bool:
    """Return True if a shortcut points to our own launch.pyw wrapper (preventing recursion)."""
    if info.target_path is not None and "launch.pyw" in str(info.target_path).lower():
        return True
    if "launch.pyw" in info.raw_arguments.lower():
        return True
    return any("launch.pyw" in arg.lower() for arg in info.args)


def _official_shortcut_candidates() -> list[Path]:
    """Return standard Windows shortcut paths for Antigravity in priority order."""
    candidates: list[Path] = []
    appdata = os.environ.get("APPDATA", "").strip()
    userprofile = os.environ.get("USERPROFILE", "").strip()

    if appdata:
        candidates.append(
            Path(appdata)
            / "Microsoft"
            / "Windows"
            / "Start Menu"
            / "Programs"
            / "Antigravity.lnk"
        )
    if userprofile:
        candidates.append(Path(userprofile) / "Desktop" / "Antigravity.lnk")
    if appdata:
        candidates.append(
            Path(appdata)
            / "Microsoft"
            / "Internet Explorer"
            / "Quick Launch"
            / "User Pinned"
            / "TaskBar"
            / "Antigravity.lnk"
        )
    return candidates


def merge_launch_args(*arg_lists: list[str]) -> list[str]:
    """Merge launch argument lists in priority order (later --key=val overrides earlier)."""
    merged: list[str] = []
    flag_index: dict[str, int] = {}

    for arg_list in arg_lists:
        for raw_arg in arg_list:
            arg = raw_arg.strip()
            if not arg:
                continue
            if arg.startswith("--") and "=" in arg:
                key = arg.split("=", 1)[0].lower()
                if key in flag_index:
                    merged[flag_index[key]] = arg
                else:
                    flag_index[key] = len(merged)
                    merged.append(arg)
            else:
                if arg not in merged:
                    merged.append(arg)

    return merged


def _resolve_shortcut_target(lnk_path: Path) -> Path | None:
    """Resolve a Windows .lnk shortcut target read-only (binary parser + WScript.Shell fallback)."""
    if not lnk_path.is_file():
        return None
    parsed = parse_windows_shortcut(lnk_path)
    if parsed is not None and not _is_self_launcher_shortcut(parsed):
        if parsed.target_path is not None and parsed.target_path.is_file():
            return parsed.target_path

    escaped = str(lnk_path).replace("'", "''")
    script = f"(New-Object -ComObject WScript.Shell).CreateShortcut('{escaped}').TargetPath"
    creationflags = getattr(subprocess, "CREATE_NO_WINDOW", 0)
    try:
        proc = subprocess.run(
            ["powershell", "-NoProfile", "-Command", script],
            capture_output=True,
            text=True,
            timeout=3,
            creationflags=creationflags,
        )
    except Exception:
        return None
    if proc.returncode != 0:
        return None
    target = proc.stdout.strip()
    if not target or "launch.pyw" in target.lower():
        return None
    candidate = Path(target)
    return candidate if candidate.is_file() else None


def discover_antigravity_exe(configured: str = "") -> Path | None:
    """Read-only discovery of Antigravity.exe without modifying the installation."""
    if configured and configured.strip():
        candidate = Path(configured.strip())
        if candidate.is_file():
            return candidate

    local_appdata = os.environ.get("LOCALAPPDATA", "").strip()
    if local_appdata:
        candidate = Path(local_appdata) / "Programs" / "antigravity" / "Antigravity.exe"
        if candidate.is_file():
            return candidate

    appdata = os.environ.get("APPDATA", "").strip()
    if appdata:
        lnk_path = (
            Path(appdata)
            / "Microsoft"
            / "Windows"
            / "Start Menu"
            / "Programs"
            / "Antigravity.lnk"
        )
        shortcut_target = _resolve_shortcut_target(lnk_path)
        if shortcut_target is not None:
            return shortcut_target

    which_hit = shutil.which("Antigravity.exe")
    if which_hit:
        candidate = Path(which_hit)
        if candidate.is_file():
            return candidate

    return None


def _find_official_shortcut_info() -> ShortcutInfo | None:
    """Inspect existing official Antigravity.lnk shortcuts and return the first valid non-self one."""
    for lnk_path in _official_shortcut_candidates():
        info = parse_windows_shortcut(lnk_path)
        if info is None or _is_self_launcher_shortcut(info):
            continue
        if info.target_path is not None and info.target_path.is_file():
            return info
    return None


def discover_antigravity_launch_target(
    configured: str = "",
    inherit_shortcut_args: bool = True,
) -> LaunchTarget | None:
    """Resolve executable, inherited shortcut args (e.g. --remote-debugging-port=0), and cwd."""
    shortcut_info = _find_official_shortcut_info()

    if configured and configured.strip():
        candidate = Path(configured.strip())
        if candidate.is_file():
            inherited_args: list[str] = []
            if (
                inherit_shortcut_args
                and shortcut_info is not None
                and shortcut_info.target_path is not None
                and shortcut_info.target_path.name.lower() == candidate.name.lower()
            ):
                inherited_args = list(shortcut_info.args)
            return LaunchTarget(exe_path=candidate, args=inherited_args, cwd=candidate.parent)

    if shortcut_info is not None and shortcut_info.target_path is not None:
        cwd = (
            shortcut_info.working_dir
            if shortcut_info.working_dir is not None and shortcut_info.working_dir.is_dir()
            else shortcut_info.target_path.parent
        )
        args = list(shortcut_info.args) if inherit_shortcut_args else []
        return LaunchTarget(exe_path=shortcut_info.target_path, args=args, cwd=cwd)

    exe = discover_antigravity_exe("")
    if exe is None:
        return None
    return LaunchTarget(exe_path=exe, args=[], cwd=exe.parent)
