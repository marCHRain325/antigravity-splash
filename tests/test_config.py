from __future__ import annotations

import json
import random
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from src.core.config import (
    VALID_ANIMATION_PRESETS,
    VALID_SUBTITLE_EFFECTS,
    AppConfig,
    LaunchTarget,
    discover_antigravity_exe,
    discover_antigravity_launch_target,
    load_config,
    merge_launch_args,
    parse_windows_shortcut,
    resolve_theme,
    save_config,
)


class TestAppConfigDefaults(unittest.TestCase):
    def test_defaults_and_fresh_mutable_copies(self) -> None:
        cfg1 = AppConfig()
        cfg2 = AppConfig()

        self.assertEqual(cfg1.renderer, "native")
        self.assertEqual(cfg1.theme, "auto")
        self.assertEqual(cfg1.animation_preset, "starlight")
        self.assertEqual(cfg1.subtitle_effect, "fade_up")
        self.assertEqual(VALID_ANIMATION_PRESETS, ("starlight", "meteor", "sakura", "minimal"))
        self.assertEqual(VALID_SUBTITLE_EFFECTS, ("fade_up", "typewriter", "shimmer"))
        self.assertEqual(cfg1.min_duration_ms, 2800)
        self.assertEqual(cfg1.max_duration_ms, 4200)
        self.assertEqual(cfg1.fade_in_ms, 350)
        self.assertEqual(cfg1.fade_out_ms, 450)
        self.assertEqual(cfg1.hero_fade_in_ms, 1000)
        self.assertTrue(cfg1.sound_enabled)
        self.assertAlmostEqual(cfg1.sound_volume, 0.45)
        self.assertTrue(cfg1.sticker_enabled)
        self.assertEqual(cfg1.antigravity_exe, "")
        self.assertEqual(cfg1.brand_title, "Antigravity")
        self.assertEqual(len(cfg1.quotes["light"]), 3)
        self.assertEqual(len(cfg1.quotes["dark"]), 3)
        self.assertEqual(len(cfg1.sticker_captions), 4)

        cfg1.quotes["light"].append("extra")
        cfg1.sticker_captions.append("extra caption")
        self.assertEqual(len(cfg2.quotes["light"]), 3)
        self.assertEqual(len(cfg2.sticker_captions), 4)


class TestLoadConfig(unittest.TestCase):
    def test_missing_file_returns_defaults(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            cfg = load_config(Path(tmp) / "does-not-exist.json")
            self.assertEqual(cfg, AppConfig())

    def test_corrupt_json_returns_defaults(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "config.json"
            path.write_text("{not valid json", encoding="utf-8")
            cfg = load_config(path)
            self.assertEqual(cfg, AppConfig())

    def test_non_dict_json_returns_defaults(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "config.json"
            path.write_text('["not", "a", "dict"]', encoding="utf-8")
            cfg = load_config(path)
            self.assertEqual(cfg, AppConfig())

    def test_partial_merge_and_invalid_enum_fallback(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "config.json"
            path.write_text(
                json.dumps(
                    {
                        "renderer": "invalid_renderer",
                        "theme": "sunset",
                        "brand_title": "Gemini Studio",
                        "sound_enabled": False,
                        "quotes": {
                            "light": ["Light Only"],
                            "dark": [],
                        },
                        "sticker_captions": ["", "  "],
                    }
                ),
                encoding="utf-8",
            )
            cfg = load_config(path)
            defaults = AppConfig()
            self.assertEqual(cfg.renderer, "native")
            self.assertEqual(cfg.theme, "auto")
            self.assertEqual(cfg.brand_title, "Gemini Studio")
            self.assertFalse(cfg.sound_enabled)
            self.assertEqual(cfg.min_duration_ms, defaults.min_duration_ms)
            self.assertEqual(cfg.quotes["light"], ["Light Only"])
            self.assertEqual(cfg.quotes["dark"], defaults.quotes["dark"])
            self.assertEqual(cfg.sticker_captions, defaults.sticker_captions)

    def test_numeric_bounds_normalization(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "config.json"
            path.write_text(
                json.dumps(
                    {
                        "renderer": "web",
                        "theme": "dark",
                        "min_duration_ms": 100,
                        "max_duration_ms": 50,
                        "fade_in_ms": -20,
                        "fade_out_ms": 5000,
                        "hero_fade_in_ms": -50,
                        "sound_volume": 2.5,
                    }
                ),
                encoding="utf-8",
            )
            cfg = load_config(path)
            self.assertEqual(cfg.renderer, "web")
            self.assertEqual(cfg.theme, "dark")
            self.assertEqual(cfg.min_duration_ms, 300)
            self.assertEqual(cfg.max_duration_ms, 300)
            self.assertEqual(cfg.fade_in_ms, 0)
            self.assertEqual(cfg.fade_out_ms, 2000)
            self.assertEqual(cfg.hero_fade_in_ms, 0)
            self.assertEqual(cfg.sound_volume, 1.0)

    def test_max_duration_clamped_to_min_duration_and_volume_floor(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "config.json"
            path.write_text(
                json.dumps(
                    {
                        "min_duration_ms": 5000,
                        "max_duration_ms": 1000,
                        "sound_volume": -0.3,
                    }
                ),
                encoding="utf-8",
            )
            cfg = load_config(path)
            self.assertEqual(cfg.min_duration_ms, 5000)
            self.assertEqual(cfg.max_duration_ms, 5000)
            self.assertEqual(cfg.sound_volume, 0.0)

    def test_bad_numeric_types_fall_back_gracefully(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "config.json"
            path.write_text(
                json.dumps(
                    {
                        "min_duration_ms": "abc",
                        "max_duration_ms": None,
                        "sound_volume": "loud",
                    }
                ),
                encoding="utf-8",
            )
            cfg = load_config(path)
            defaults = AppConfig()
            self.assertEqual(cfg.min_duration_ms, defaults.min_duration_ms)
            self.assertEqual(cfg.max_duration_ms, defaults.max_duration_ms)
            self.assertEqual(cfg.sound_volume, defaults.sound_volume)

    def test_animation_preset_and_subtitle_effect_validation(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "config.json"
            for preset in VALID_ANIMATION_PRESETS:
                for effect in VALID_SUBTITLE_EFFECTS:
                    path.write_text(
                        json.dumps({"animation_preset": preset, "subtitle_effect": effect}),
                        encoding="utf-8",
                    )
                    cfg = load_config(path)
                    self.assertEqual(cfg.animation_preset, preset)
                    self.assertEqual(cfg.subtitle_effect, effect)

            path.write_text(
                json.dumps({"animation_preset": "warp", "subtitle_effect": "bounce"}),
                encoding="utf-8",
            )
            cfg = load_config(path)
            self.assertEqual(cfg.animation_preset, "starlight")
            self.assertEqual(cfg.subtitle_effect, "fade_up")

    def test_hero_fade_in_ms_bounds_and_fallback(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "config.json"

            # Explicit 0ms means instant (no hero fade-in)
            path.write_text(json.dumps({"hero_fade_in_ms": 0}), encoding="utf-8")
            self.assertEqual(load_config(path).hero_fade_in_ms, 0)

            # Upper bound clamped to 3000ms
            path.write_text(json.dumps({"hero_fade_in_ms": 9999}), encoding="utf-8")
            self.assertEqual(load_config(path).hero_fade_in_ms, 3000)

            # Invalid types fall back to default (1000ms)
            for bad in ("fast", None, True):
                path.write_text(json.dumps({"hero_fade_in_ms": bad}), encoding="utf-8")
                self.assertEqual(load_config(path).hero_fade_in_ms, 1000)

    def test_backward_compatibility_missing_preset_fields_and_repo_config(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            legacy_path = Path(tmp) / "legacy.json"
            legacy_path.write_text(
                json.dumps({"renderer": "web", "theme": "dark", "brand_title": "Legacy"}),
                encoding="utf-8",
            )
            legacy_cfg = load_config(legacy_path)
            self.assertEqual(legacy_cfg.animation_preset, "starlight")
            self.assertEqual(legacy_cfg.subtitle_effect, "fade_up")
            self.assertEqual(legacy_cfg.hero_fade_in_ms, 1000)

        repo_config = Path(__file__).resolve().parent.parent / "config.json"
        raw_repo = json.loads(repo_config.read_text(encoding="utf-8"))
        self.assertIn(raw_repo.get("animation_preset"), VALID_ANIMATION_PRESETS)
        self.assertIn(raw_repo.get("subtitle_effect"), VALID_SUBTITLE_EFFECTS)
        self.assertIsInstance(raw_repo.get("hero_fade_in_ms"), int)
        self.assertGreaterEqual(raw_repo.get("hero_fade_in_ms"), 0)
        self.assertLessEqual(raw_repo.get("hero_fade_in_ms"), 3000)


class TestSaveConfig(unittest.TestCase):
    def test_save_config_creates_parent_and_round_trips(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            target = Path(tmp) / "nested" / "dir" / "config.json"
            cfg = AppConfig(
                renderer="web",
                theme="dark",
                animation_preset="sakura",
                subtitle_effect="shimmer",
                min_duration_ms=3000,
                max_duration_ms=4500,
                fade_in_ms=400,
                fade_out_ms=500,
                hero_fade_in_ms=1600,
                sound_enabled=False,
                sound_volume=0.7,
                sticker_enabled=False,
                brand_title="Custom Brand",
            )
            save_config(target, cfg)
            self.assertTrue(target.is_file())
            text = target.read_text(encoding="utf-8")
            self.assertTrue(text.endswith("\n"))
            reloaded = load_config(target)
            self.assertEqual(reloaded, cfg)

    def test_save_config_preserves_unknown_keys_and_normalizes_bounds(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            target = Path(tmp) / "config.json"
            target.write_text(
                json.dumps(
                    {
                        "custom_extra": {"keep": True, "count": 3},
                        "renderer": "web",
                    }
                ),
                encoding="utf-8",
            )
            dirty = AppConfig(
                renderer="invalid",  # type: ignore[arg-type]
                theme="neon",  # type: ignore[arg-type]
                animation_preset="warp",  # type: ignore[arg-type]
                subtitle_effect="glitch",  # type: ignore[arg-type]
                min_duration_ms=50,
                max_duration_ms=20,
                fade_in_ms=-10,
                fade_out_ms=9999,
                hero_fade_in_ms=8888,
                sound_volume=3.5,
                brand_title="   ",
                quotes={"light": [], "dark": []},
                sticker_captions=[""],
            )
            save_config(target, dirty)

            saved_raw = json.loads(target.read_text(encoding="utf-8"))
            self.assertEqual(saved_raw["custom_extra"], {"keep": True, "count": 3})
            self.assertEqual(saved_raw["renderer"], "native")
            self.assertEqual(saved_raw["theme"], "auto")
            self.assertEqual(saved_raw["animation_preset"], "starlight")
            self.assertEqual(saved_raw["subtitle_effect"], "fade_up")
            self.assertEqual(saved_raw["min_duration_ms"], 300)
            self.assertEqual(saved_raw["max_duration_ms"], 300)
            self.assertEqual(saved_raw["fade_in_ms"], 0)
            self.assertEqual(saved_raw["fade_out_ms"], 2000)
            self.assertEqual(saved_raw["hero_fade_in_ms"], 3000)
            self.assertEqual(saved_raw["sound_volume"], 1.0)
            self.assertEqual(saved_raw["brand_title"], "Antigravity")
            self.assertTrue(len(saved_raw["quotes"]["light"]) > 0)
            self.assertTrue(len(saved_raw["quotes"]["dark"]) > 0)
            self.assertTrue(len(saved_raw["sticker_captions"]) > 0)

    def test_save_config_handles_corrupt_existing_file(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            target = Path(tmp) / "config.json"
            target.write_text("{corrupt json", encoding="utf-8")
            cfg = AppConfig(animation_preset="meteor", subtitle_effect="typewriter")
            save_config(target, cfg)
            self.assertEqual(load_config(target), cfg)

    def test_save_config_atomic_replace_cleans_up_temp_on_failure(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            target = Path(tmp) / "config.json"
            original_content = '{"brand_title": "Original"}\n'
            target.write_text(original_content, encoding="utf-8")

            with mock.patch("src.core.config.os.replace", side_effect=OSError("disk full")):
                with self.assertRaises(OSError):
                    save_config(target, AppConfig(brand_title="Updated"))

            self.assertEqual(target.read_text(encoding="utf-8"), original_content)
            remaining = [p.name for p in Path(tmp).iterdir()]
            self.assertEqual(remaining, ["config.json"])


class TestResolveTheme(unittest.TestCase):
    def test_explicit_light_and_dark(self) -> None:
        self.assertEqual(resolve_theme("light", hour=2), "light")
        self.assertEqual(resolve_theme("dark", hour=12), "dark")

    def test_auto_day_night_boundaries(self) -> None:
        self.assertEqual(resolve_theme("auto", hour=5), "dark")
        self.assertEqual(resolve_theme("auto", hour=6), "light")
        self.assertEqual(resolve_theme("auto", hour=18), "light")
        self.assertEqual(resolve_theme("auto", hour=19), "dark")
        self.assertEqual(resolve_theme("unknown", hour=6), "light")
        self.assertEqual(resolve_theme("unknown", hour=23), "dark")

    def test_random_theme_with_rng(self) -> None:
        rng = random.Random(42)
        results = {resolve_theme("random", rng=rng) for _ in range(10)}
        self.assertEqual(results, {"light", "dark"})


class TestDiscoverAntigravityExe(unittest.TestCase):
    def test_prefers_valid_configured_path(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            exe = Path(tmp) / "Antigravity.exe"
            exe.write_bytes(b"")
            found = discover_antigravity_exe(str(exe))
            self.assertEqual(found, exe)

    def test_ignores_nonexistent_configured_and_checks_fallbacks(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            local_app = Path(tmp) / "LocalApp"
            candidate = local_app / "Programs" / "antigravity" / "Antigravity.exe"
            candidate.parent.mkdir(parents=True)
            candidate.write_bytes(b"")

            with mock.patch.dict("os.environ", {"LOCALAPPDATA": str(local_app), "APPDATA": str(tmp)}, clear=False):
                with mock.patch("shutil.which", return_value=None):
                    found = discover_antigravity_exe(str(Path(tmp) / "missing.exe"))
                    self.assertEqual(found, candidate)

    def test_returns_none_when_nowhere_found(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            with mock.patch.dict("os.environ", {"LOCALAPPDATA": str(tmp), "APPDATA": str(tmp)}, clear=False):
                with mock.patch("shutil.which", return_value=None):
                    found = discover_antigravity_exe(str(Path(tmp) / "missing.exe"))
                    self.assertIsNone(found)

    def test_shutil_which_fallback(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            exe = Path(tmp) / "Antigravity.exe"
            exe.write_bytes(b"")
            with mock.patch.dict("os.environ", {"LOCALAPPDATA": str(tmp), "APPDATA": str(tmp)}, clear=False):
                with mock.patch("shutil.which", return_value=str(exe)):
                    found = discover_antigravity_exe("")
                    self.assertEqual(found, exe)

    def test_start_menu_shortcut_fallback(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            exe = root / "Antigravity.exe"
            exe.write_bytes(b"")
            lnk = root / "Microsoft" / "Windows" / "Start Menu" / "Programs" / "Antigravity.lnk"
            lnk.parent.mkdir(parents=True)
            lnk.write_bytes(b"lnk")

            fake_proc = mock.Mock(returncode=0, stdout=f"{exe}\n")
            with mock.patch.dict("os.environ", {"LOCALAPPDATA": str(root), "APPDATA": str(root)}, clear=False):
                with mock.patch("subprocess.run", return_value=fake_proc) as run_mock:
                    with mock.patch("shutil.which", return_value=None):
                        found = discover_antigravity_exe("")
                        self.assertEqual(found, exe)
                        run_mock.assert_called_once()


def _build_synthetic_lnk(
    *,
    local_base_path: str = "",
    working_dir: str = "",
    arguments: str = "",
    relative_path: str = "",
) -> bytes:
    """Build a minimal valid MS-SHLLINK (.lnk) binary for unit testing."""
    import struct

    flags = 0x80  # IsUnicode
    body = bytearray()

    if local_base_path:
        flags |= 0x02  # HasLinkInfo
        # Minimal LinkInfo with VolumeIDAndLocalBasePath (0x01) + ASCII LocalBasePath
        local_bytes = local_base_path.encode("mbcs", errors="replace") + b"\x00"
        common_suffix = b"\x00"
        volume_id = struct.pack("<IIII", 16, 3, 0, 16) + b"\x00"
        link_info_header_size = 28
        vol_offset = link_info_header_size
        local_offset = vol_offset + len(volume_id)
        common_offset = local_offset + len(local_bytes)
        link_info_size = common_offset + len(common_suffix)
        link_info = (
            struct.pack(
                "<IIIIIII",
                link_info_size,
                link_info_header_size,
                0x01,  # VolumeIDAndLocalBasePath
                vol_offset,
                local_offset,
                0,
                common_offset,
            )
            + volume_id
            + local_bytes
            + common_suffix
        )
        body.extend(link_info)

    def _pack_unicode_str(text: str) -> bytes:
        encoded = text.encode("utf-16-le")
        return struct.pack("<H", len(text)) + encoded

    if relative_path:
        flags |= 0x08
        body.extend(_pack_unicode_str(relative_path))
    if working_dir:
        flags |= 0x10
        body.extend(_pack_unicode_str(working_dir))
    if arguments:
        flags |= 0x20
        body.extend(_pack_unicode_str(arguments))

    header = bytearray(76)
    struct.pack_into("<I", header, 0, 0x4C)
    struct.pack_into("<I", header, 20, flags)
    return bytes(header) + bytes(body)


class TestShortcutInheritanceAndArgs(unittest.TestCase):
    def test_parse_windows_shortcut_extracts_target_cwd_and_args(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            exe = root / "Antigravity.exe"
            exe.write_bytes(b"MZ")
            lnk = root / "Antigravity.lnk"
            lnk.write_bytes(
                _build_synthetic_lnk(
                    local_base_path=str(exe),
                    working_dir=str(root),
                    arguments='--remote-debugging-port=0 --proxy-server="http://127.0.0.1:7890"',
                )
            )
            info = parse_windows_shortcut(lnk)
            self.assertIsNotNone(info)
            assert info is not None
            self.assertEqual(info.target_path, exe)
            self.assertEqual(info.working_dir, root)
            self.assertEqual(
                info.args,
                ["--remote-debugging-port=0", "--proxy-server=http://127.0.0.1:7890"],
            )

    def test_parse_windows_shortcut_rejects_corrupt_binary(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            bad = Path(tmp) / "bad.lnk"
            bad.write_bytes(b"not a valid lnk file")
            self.assertIsNone(parse_windows_shortcut(bad))

    def test_discover_launch_target_inherits_official_shortcut_args(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            exe = root / "Programs" / "antigravity" / "Antigravity.exe"
            exe.parent.mkdir(parents=True)
            exe.write_bytes(b"MZ")

            start_menu_lnk = (
                root / "AppData" / "Microsoft" / "Windows" / "Start Menu" / "Programs" / "Antigravity.lnk"
            )
            start_menu_lnk.parent.mkdir(parents=True)
            start_menu_lnk.write_bytes(
                _build_synthetic_lnk(
                    local_base_path=str(exe),
                    working_dir=str(exe.parent),
                    arguments="--remote-debugging-port=0",
                )
            )

            env = {
                "LOCALAPPDATA": str(root),
                "APPDATA": str(root / "AppData"),
                "USERPROFILE": str(root / "User"),
            }
            with mock.patch.dict("os.environ", env, clear=False):
                target = discover_antigravity_launch_target()
                self.assertEqual(
                    target,
                    LaunchTarget(exe_path=exe, args=["--remote-debugging-port=0"], cwd=exe.parent),
                )

                no_inherit = discover_antigravity_launch_target(inherit_shortcut_args=False)
                self.assertIsNotNone(no_inherit)
                assert no_inherit is not None
                self.assertEqual(no_inherit.exe_path, exe)
                self.assertEqual(no_inherit.args, [])

    def test_discover_launch_target_skips_self_referencing_launch_pyw_shortcut(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            exe = root / "Programs" / "antigravity" / "Antigravity.exe"
            exe.parent.mkdir(parents=True)
            exe.write_bytes(b"MZ")
            pyw = root / "pythonw.exe"
            pyw.write_bytes(b"MZ")

            # Start Menu points to our own launch.pyw -> MUST be skipped!
            start_menu_lnk = (
                root / "AppData" / "Microsoft" / "Windows" / "Start Menu" / "Programs" / "Antigravity.lnk"
            )
            start_menu_lnk.parent.mkdir(parents=True)
            start_menu_lnk.write_bytes(
                _build_synthetic_lnk(
                    local_base_path=str(pyw),
                    arguments='"C:\\Projects\\antigravity-splash\\launch.pyw" --engine native',
                )
            )

            # Desktop has real shortcut with debug flag -> should be picked up!
            desktop_lnk = root / "User" / "Desktop" / "Antigravity.lnk"
            desktop_lnk.parent.mkdir(parents=True)
            desktop_lnk.write_bytes(
                _build_synthetic_lnk(
                    local_base_path=str(exe),
                    working_dir=str(exe.parent),
                    arguments="--remote-debugging-port=0",
                )
            )

            env = {
                "LOCALAPPDATA": str(root),
                "APPDATA": str(root / "AppData"),
                "USERPROFILE": str(root / "User"),
            }
            with mock.patch.dict("os.environ", env, clear=False):
                target = discover_antigravity_launch_target()
                self.assertIsNotNone(target)
                assert target is not None
                self.assertEqual(target.exe_path, exe)
                self.assertEqual(target.args, ["--remote-debugging-port=0"])

    def test_merge_launch_args_dedupes_and_overrides_key_value_flags(self) -> None:
        merged = merge_launch_args(
            ["--remote-debugging-port=0", "--enable-features=Foo"],
            ["--remote-debugging-port=9222", "--enable-features=Foo"],
            ["D:/workspace"],
        )
        self.assertEqual(
            merged,
            ["--remote-debugging-port=9222", "--enable-features=Foo", "D:/workspace"],
        )

    def test_load_config_reads_antigravity_args_and_inherit_shortcut_args(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp) / "config.json"
            p.write_text(
                json.dumps(
                    {
                        "antigravity_args": ["--remote-debugging-port=0", "  ", 123],
                        "inherit_shortcut_args": False,
                    }
                ),
                encoding="utf-8",
            )
            cfg = load_config(p)
            self.assertEqual(cfg.antigravity_args, ["--remote-debugging-port=0"])
            self.assertFalse(cfg.inherit_shortcut_args)


if __name__ == "__main__":
    unittest.main()
