from __future__ import annotations

import json
import re
import unittest
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent
PLUGIN_DIR = PROJECT_ROOT / "theme-plugin" / "antigravity-gemini-theme"
MAX_THEME_JSON_BYTES = 64 * 1024
MAX_WALLPAPER_BYTES = 4 * 1024 * 1024

HEX6_RE = re.compile(r"^#[0-9a-fA-F]{6}$")
HEX8_RE = re.compile(r"^#[0-9a-fA-F]{8}$")

CORE_SEEDS = (
    "background",
    "foreground",
    "primary",
    "primaryForeground",
    "codeForeground",
)

EXTRA_SEEDS = (
    "sidebar",
    "card",
    "homeGlow",
    "border",
    "cardBorder",
    "link",
    "success",
    "warning",
    "error",
    "sidebarStrong",
    "cardStrong",
    "borderStrong",
    "cardBorderStrong",
)

CONTRAST_3_SEEDS = ("codeForeground", "link", "success", "warning", "error")

REQUIRED_SYNTAX_TOKENS = (
    "comment",
    "punctuation",
    "property",
    "deleted",
    "inserted",
    "tag",
    "constant",
    "number",
    "string",
    "attrName",
    "builtin",
    "operator",
    "variable",
    "attrValue",
    "keyword",
    "function",
    "className",
    "regex",
)

RESERVED_LABELS = {
    "default",
    "light",
    "dark",
    "system",
    "auto",
    "custom",
    "antigravity",
    "default light",
    "default dark",
    "light+",
    "dark+",
    "classic",
    "high contrast",
}

THEME_SPECS = (
    ("gemini-starlight-light", "light", "assets/home-light.webp"),
    ("gemini-starlight-dark", "dark", "assets/home-dark.webp"),
)


def _hex_to_rgb(color: str) -> tuple[int, int, int]:
    clean = color.lstrip("#")
    return (int(clean[0:2], 16), int(clean[2:4], 16), int(clean[4:6], 16))


def _srgb_channel_to_linear(value: int) -> float:
    s = value / 255.0
    if s <= 0.04045:
        return s / 12.92
    return ((s + 0.055) / 1.055) ** 2.4


def _relative_luminance(color: str) -> float:
    r, g, b = _hex_to_rgb(color)
    return (
        0.2126 * _srgb_channel_to_linear(r)
        + 0.7152 * _srgb_channel_to_linear(g)
        + 0.0722 * _srgb_channel_to_linear(b)
    )


def contrast_ratio(fg: str, bg: str) -> float:
    l1 = _relative_luminance(fg)
    l2 = _relative_luminance(bg)
    lighter = max(l1, l2)
    darker = min(l1, l2)
    return (lighter + 0.05) / (darker + 0.05)


class TestThemePlugin(unittest.TestCase):
    def test_plugin_manifest(self) -> None:
        manifest_path = PLUGIN_DIR / "plugin.json"
        self.assertTrue(manifest_path.is_file(), f"Missing manifest: {manifest_path}")
        manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
        self.assertIsInstance(manifest, dict)
        self.assertEqual(manifest.get("name"), "antigravity-gemini-theme")
        description = manifest.get("description")
        self.assertIsInstance(description, str)
        self.assertTrue(description.strip())

    def test_paired_theme_files_schema_and_sizes(self) -> None:
        labels: set[str] = set()
        for theme_id, mode, expected_src in THEME_SPECS:
            with self.subTest(theme_id=theme_id):
                path = PLUGIN_DIR / "themes" / f"{theme_id}.json"
                self.assertTrue(path.is_file(), f"Missing theme file: {path}")
                size_bytes = path.stat().st_size
                self.assertLessEqual(
                    size_bytes,
                    MAX_THEME_JSON_BYTES,
                    f"{path.name} exceeds 64 KiB ({size_bytes} bytes)",
                )

                data = json.loads(path.read_text(encoding="utf-8"))
                self.assertIsInstance(data, dict)
                self.assertEqual(data.get("id"), theme_id)
                self.assertEqual(data.get("mode"), mode)

                label = data.get("label")
                self.assertEqual(label, "Gemini Starlight")
                self.assertNotIn(label.strip().lower(), RESERVED_LABELS)
                labels.add(label)

                seeds = data.get("seeds")
                self.assertIsInstance(seeds, dict)
                for key in CORE_SEEDS:
                    val = seeds.get(key)
                    self.assertIsInstance(val, str, f"Missing core seed {key}")
                    self.assertRegex(
                        val,
                        HEX6_RE,
                        f"Core seed {key}={val!r} must be opaque #rrggbb",
                    )

                for key in EXTRA_SEEDS:
                    val = seeds.get(key)
                    self.assertIsInstance(val, str, f"Missing extra seed {key}")
                    self.assertTrue(
                        HEX6_RE.match(val) or HEX8_RE.match(val),
                        f"Extra seed {key}={val!r} must be #rrggbb or #rrggbbaa",
                    )

                syntax = data.get("syntax")
                self.assertIsInstance(syntax, dict)
                for token in REQUIRED_SYNTAX_TOKENS:
                    val = syntax.get(token)
                    self.assertIsInstance(val, str, f"Missing syntax token {token}")
                    self.assertRegex(
                        val,
                        HEX6_RE,
                        f"Syntax token {token}={val!r} must be opaque #rrggbb",
                    )

                wallpapers = data.get("wallpapers")
                self.assertIsInstance(wallpapers, dict)
                home = wallpapers.get("home")
                self.assertIsInstance(home, dict)
                src = home.get("src")
                self.assertEqual(src, expected_src)
                self.assertFalse(Path(src).is_absolute(), "Wallpaper src must be relative")
                self.assertNotIn("..", Path(src).parts, "Wallpaper src must not traverse up")
                self.assertEqual(home.get("rendering"), "auto")
                opacity = home.get("opacity")
                self.assertIsInstance(opacity, (int, float))
                self.assertGreater(opacity, 0.0)
                self.assertLessEqual(opacity, 1.0)

                resolved = (PLUGIN_DIR / src).resolve()
                plugin_root = PLUGIN_DIR.resolve()
                self.assertTrue(
                    resolved.is_relative_to(plugin_root),
                    f"Wallpaper escapes plugin root: {resolved}",
                )
                self.assertTrue(resolved.is_file(), f"Missing wallpaper file: {resolved}")
                self.assertLessEqual(
                    resolved.stat().st_size,
                    MAX_WALLPAPER_BYTES,
                    f"Wallpaper exceeds 4 MiB: {resolved}",
                )

        self.assertEqual(labels, {"Gemini Starlight"})

    def test_wcag_aa_contrast_ratios(self) -> None:
        for theme_id, _mode, _src in THEME_SPECS:
            path = PLUGIN_DIR / "themes" / f"{theme_id}.json"
            self.assertTrue(path.is_file(), f"Missing theme file: {path}")
            data = json.loads(path.read_text(encoding="utf-8"))
            seeds = data["seeds"]
            syntax = data["syntax"]
            bg = seeds["background"]
            card = seeds["card"]

            for surface_name, surface_hex in (("background", bg), ("card", card)):
                with self.subTest(theme=theme_id, pair=f"foreground/{surface_name}"):
                    ratio = contrast_ratio(seeds["foreground"], surface_hex)
                    self.assertGreaterEqual(
                        ratio,
                        4.5,
                        f"{theme_id} foreground {seeds['foreground']} over {surface_name} {surface_hex} = {ratio:.2f}:1 (< 4.5)",
                    )

            with self.subTest(theme=theme_id, pair="primaryForeground/primary"):
                ratio = contrast_ratio(seeds["primaryForeground"], seeds["primary"])
                self.assertGreaterEqual(
                    ratio,
                    4.5,
                    f"{theme_id} primaryForeground {seeds['primaryForeground']} over primary {seeds['primary']} = {ratio:.2f}:1 (< 4.5)",
                )

            for key in CONTRAST_3_SEEDS:
                fg = seeds[key]
                for surface_name, surface_hex in (("background", bg), ("card", card)):
                    with self.subTest(theme=theme_id, pair=f"{key}/{surface_name}"):
                        ratio = contrast_ratio(fg, surface_hex)
                        self.assertGreaterEqual(
                            ratio,
                            3.0,
                            f"{theme_id} seed {key} {fg} over {surface_name} {surface_hex} = {ratio:.2f}:1 (< 3.0)",
                        )

            for token in REQUIRED_SYNTAX_TOKENS:
                fg = syntax[token]
                for surface_name, surface_hex in (("background", bg), ("card", card)):
                    with self.subTest(theme=theme_id, pair=f"syntax.{token}/{surface_name}"):
                        ratio = contrast_ratio(fg, surface_hex)
                        self.assertGreaterEqual(
                            ratio,
                            3.0,
                            f"{theme_id} syntax.{token} {fg} over {surface_name} {surface_hex} = {ratio:.2f}:1 (< 3.0)",
                        )


if __name__ == "__main__":
    unittest.main()
