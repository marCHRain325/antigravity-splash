from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Callable, Literal

ThemeMode = Literal["light", "dark"]
AnimationPreset = Literal["starlight", "meteor", "sakura", "minimal"]
SubtitleEffect = Literal["fade_up", "typewriter", "shimmer"]


@dataclass(frozen=True)
class SplashContext:
    theme: ThemeMode
    brand_title: str
    subtitle: str
    logo_svg_path: Path | None
    hero_image_path: Path | None
    sticker_image_path: Path | None
    sticker_label: str
    sticker_caption: str
    audio_wav_path: Path | None
    sound_volume: float
    min_duration_ms: int
    max_duration_ms: int
    fade_in_ms: int
    fade_out_ms: int
    is_ready_callback: Callable[[], bool]
    screenshot_path: Path | None = None
    screenshot_at_ms: int = 1500
    animation_preset: AnimationPreset = "starlight"
    subtitle_effect: SubtitleEffect = "fade_up"
    hero_fade_in_ms: int = 1000
