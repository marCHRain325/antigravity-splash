from __future__ import annotations

import json
import random
import tempfile
import unittest
from dataclasses import FrozenInstanceError
from pathlib import Path

from src.core.assets import ResolvedAssets, resolve_assets
from src.core.config import AppConfig


class TestResolvedAssets(unittest.TestCase):
    def test_frozen_dataclass(self) -> None:
        resolved = ResolvedAssets(
            logo_svg_path=None,
            hero_image_path=None,
            sticker_image_path=None,
            sticker_label="",
            sticker_caption="",
            subtitle="hello",
            audio_wav_path=None,
        )
        with self.assertRaises(FrozenInstanceError):
            resolved.subtitle = "changed"  # type: ignore[misc]


class TestResolveAssets(unittest.TestCase):
    def test_missing_assets_degrade_gracefully(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            cfg = AppConfig()
            resolved = resolve_assets(root, "light", cfg, rng=random.Random(1))
            self.assertIsNone(resolved.logo_svg_path)
            self.assertIsNone(resolved.hero_image_path)
            self.assertIsNone(resolved.sticker_image_path)
            self.assertEqual(resolved.sticker_label, "")
            self.assertEqual(resolved.sticker_caption, "")
            self.assertIn(resolved.subtitle, cfg.quotes["light"])
            self.assertIsNone(resolved.audio_wav_path)

    def test_logo_custom_override_and_default(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            default_logo = root / "assets" / "logo" / "antigravity-gemini.svg"
            default_logo.parent.mkdir(parents=True)
            default_logo.write_text("<svg/>", encoding="utf-8")

            cfg = AppConfig()
            self.assertEqual(resolve_assets(root, "light", cfg).logo_svg_path, default_logo)

            custom_logo = root / "assets" / "custom" / "logo.svg"
            custom_logo.parent.mkdir(parents=True)
            custom_logo.write_text("<svg>custom</svg>", encoding="utf-8")
            self.assertEqual(resolve_assets(root, "light", cfg).logo_svg_path, custom_logo)

    def test_hero_priority_order(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            cfg = AppConfig()
            heroes_dir = root / "assets" / "heroes"
            custom_dir = root / "assets" / "custom"
            heroes_dir.mkdir(parents=True)
            custom_dir.mkdir(parents=True)

            builtin_light = heroes_dir / "hero_light.png"
            builtin_light.write_bytes(b"png")
            self.assertEqual(resolve_assets(root, "light", cfg).hero_image_path, builtin_light)

            custom_generic = custom_dir / "hero.jpg"
            custom_generic.write_bytes(b"jpg")
            self.assertEqual(resolve_assets(root, "light", cfg).hero_image_path, custom_generic)

            custom_theme = custom_dir / "hero_light.webp"
            custom_theme.write_bytes(b"webp")
            self.assertEqual(resolve_assets(root, "light", cfg).hero_image_path, custom_theme)
            self.assertEqual(resolve_assets(root, "dark", cfg).hero_image_path, custom_generic)

    def test_sticker_manifest_and_disabled(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            stickers_dir = root / "assets" / "stickers"
            stickers_dir.mkdir(parents=True)

            existing = stickers_dir / "coding.png"
            existing.write_bytes(b"png")
            manifest = {
                "stickers": [
                    {"file": "missing.png", "label": "不存在"},
                    {"file": "coding.png", "label": "加班写码"},
                ]
            }
            (stickers_dir / "manifest.json").write_text(json.dumps(manifest), encoding="utf-8")

            cfg = AppConfig()
            resolved = resolve_assets(root, "dark", cfg, rng=random.Random(0))
            self.assertEqual(resolved.sticker_image_path, existing)
            self.assertEqual(resolved.sticker_label, "加班写码")
            self.assertIn(resolved.sticker_caption, cfg.sticker_captions)
            self.assertIn(resolved.subtitle, cfg.quotes["dark"])

            cfg_disabled = AppConfig(sticker_enabled=False)
            resolved_disabled = resolve_assets(root, "dark", cfg_disabled, rng=random.Random(0))
            self.assertIsNone(resolved_disabled.sticker_image_path)
            self.assertEqual(resolved_disabled.sticker_label, "")
            self.assertEqual(resolved_disabled.sticker_caption, "")

    def test_custom_stickers_override_and_corrupt_manifest_fallback(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            stickers_dir = root / "assets" / "stickers"
            stickers_dir.mkdir(parents=True)
            fallback_png = stickers_dir / "starry.png"
            fallback_png.write_bytes(b"png")
            (stickers_dir / "manifest.json").write_text("{broken", encoding="utf-8")

            cfg = AppConfig()
            resolved_fallback = resolve_assets(root, "light", cfg, rng=random.Random(0))
            self.assertEqual(resolved_fallback.sticker_image_path, fallback_png)
            self.assertEqual(resolved_fallback.sticker_label, "starry")

            custom_stickers = root / "assets" / "custom" / "stickers"
            custom_stickers.mkdir(parents=True)
            custom_sticker = custom_stickers / "my_mood.webp"
            custom_sticker.write_bytes(b"webp")
            resolved_custom = resolve_assets(root, "light", cfg, rng=random.Random(0))
            self.assertEqual(resolved_custom.sticker_image_path, custom_sticker)
            self.assertEqual(resolved_custom.sticker_label, "my_mood")

    def test_audio_resolution_and_sound_disabled(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            builtin_wav = root / "assets" / "audio" / "starlight-chime.wav"
            builtin_wav.parent.mkdir(parents=True)
            builtin_wav.write_bytes(b"RIFF")

            cfg = AppConfig()
            self.assertEqual(resolve_assets(root, "light", cfg).audio_wav_path, builtin_wav)

            custom_wav = root / "assets" / "custom" / "chime.wav"
            custom_wav.parent.mkdir(parents=True)
            custom_wav.write_bytes(b"RIFF2")
            self.assertEqual(resolve_assets(root, "light", cfg).audio_wav_path, custom_wav)

            cfg_muted = AppConfig(sound_enabled=False)
            self.assertIsNone(resolve_assets(root, "light", cfg_muted).audio_wav_path)


if __name__ == "__main__":
    unittest.main()
