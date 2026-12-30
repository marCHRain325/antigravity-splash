from __future__ import annotations

import json
import random
from dataclasses import dataclass
from pathlib import Path
from typing import Literal

from src.core.config import AppConfig

_HERO_EXTENSIONS = (".png", ".webp", ".jpg", ".jpeg")
_CUSTOM_STICKER_EXTENSIONS = {".png", ".webp", ".jpg"}
_BUILTIN_STICKER_EXTENSIONS = {".png", ".webp"}


@dataclass(frozen=True)
class ResolvedAssets:
    """Resolved asset paths and copy strings for a single startup splash run."""

    logo_svg_path: Path | None
    hero_image_path: Path | None
    sticker_image_path: Path | None
    sticker_label: str
    sticker_caption: str
    subtitle: str
    audio_wav_path: Path | None


def _resolve_logo(assets_dir: Path) -> Path | None:
    for candidate in (
        assets_dir / "custom" / "logo.svg",
        assets_dir / "logo" / "antigravity-gemini.svg",
    ):
        if candidate.is_file():
            return candidate
    return None


def _resolve_hero(assets_dir: Path, theme: Literal["light", "dark"]) -> Path | None:
    patterns = (
        assets_dir / "custom" / f"hero_{theme}",
        assets_dir / "custom" / "hero",
        assets_dir / "heroes" / f"hero_{theme}",
    )
    for stem_path in patterns:
        for ext in _HERO_EXTENSIONS:
            candidate = stem_path.with_suffix(ext)
            if candidate.is_file():
                return candidate
    return None


def _list_image_files(directory: Path, allowed_exts: set[str]) -> list[Path]:
    if not directory.is_dir():
        return []
    try:
        return sorted(
            p for p in directory.iterdir() if p.is_file() and p.suffix.lower() in allowed_exts
        )
    except OSError:
        return []


def _resolve_sticker(
    assets_dir: Path,
    chooser: random.Random | object,
) -> tuple[Path | None, str]:
    custom_dir = assets_dir / "custom" / "stickers"
    custom_files = _list_image_files(custom_dir, _CUSTOM_STICKER_EXTENSIONS)
    if custom_files:
        chosen = chooser.choice(custom_files)
        return chosen, chosen.stem

    stickers_dir = assets_dir / "stickers"
    manifest_path = stickers_dir / "manifest.json"
    if manifest_path.is_file():
        try:
            data = json.loads(manifest_path.read_text(encoding="utf-8"))
        except (OSError, UnicodeDecodeError, json.JSONDecodeError):
            data = None

        if isinstance(data, dict) and isinstance(data.get("stickers"), list):
            candidates: list[tuple[Path, str]] = []
            for entry in data["stickers"]:
                if not isinstance(entry, dict):
                    continue
                filename = entry.get("file")
                if not isinstance(filename, str) or not filename.strip():
                    continue
                file_path = stickers_dir / filename.strip()
                if file_path.is_file():
                    raw_label = entry.get("label")
                    label = (
                        raw_label.strip()
                        if isinstance(raw_label, str) and raw_label.strip()
                        else file_path.stem
                    )
                    candidates.append((file_path, label))
            if candidates:
                return chooser.choice(candidates)

    fallback_files = _list_image_files(stickers_dir, _BUILTIN_STICKER_EXTENSIONS)
    if fallback_files:
        chosen = chooser.choice(fallback_files)
        return chosen, chosen.stem

    return None, ""


def _resolve_audio(assets_dir: Path) -> Path | None:
    for candidate in (
        assets_dir / "custom" / "chime.wav",
        assets_dir / "audio" / "starlight-chime.wav",
    ):
        if candidate.is_file():
            return candidate
    return None


def resolve_assets(
    project_root: Path,
    theme: Literal["light", "dark"],
    config: AppConfig,
    rng: random.Random | None = None,
) -> ResolvedAssets:
    """Resolve visual, copy, and audio assets with custom overrides and safe fallbacks."""
    chooser = rng if rng is not None else random
    assets_dir = project_root / "assets"

    logo_svg_path = _resolve_logo(assets_dir)
    hero_image_path = _resolve_hero(assets_dir, theme)

    if config.sticker_enabled:
        sticker_image_path, sticker_label = _resolve_sticker(assets_dir, chooser)
        sticker_caption = (
            chooser.choice(config.sticker_captions)
            if sticker_image_path is not None and config.sticker_captions
            else ""
        )
    else:
        sticker_image_path, sticker_label, sticker_caption = None, "", ""

    theme_quotes = config.quotes.get(theme) or AppConfig().quotes.get(theme, [])
    subtitle = chooser.choice(theme_quotes) if theme_quotes else ""

    audio_wav_path = _resolve_audio(assets_dir) if config.sound_enabled else None

    return ResolvedAssets(
        logo_svg_path=logo_svg_path,
        hero_image_path=hero_image_path,
        sticker_image_path=sticker_image_path,
        sticker_label=sticker_label,
        sticker_caption=sticker_caption,
        subtitle=subtitle,
        audio_wav_path=audio_wav_path,
    )
