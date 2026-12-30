from __future__ import annotations

import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from PyQt5.QtWidgets import QApplication

from src.core.config import AppConfig, load_config, save_config


class _TestSettingsUiBase(unittest.TestCase):
    app: QApplication

    @classmethod
    def setUpClass(cls) -> None:
        existing = QApplication.instance()
        cls.app = existing if isinstance(existing, QApplication) else QApplication([])


class TestCustomHeroFileHelpers(unittest.TestCase):
    def test_install_custom_hero_replaces_old_extension_and_keeps_siblings(self) -> None:
        from src.settings_ui import install_custom_hero_file

        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            custom_dir = root / "assets" / "custom"
            stickers_dir = custom_dir / "stickers"
            stickers_dir.mkdir(parents=True)
            (custom_dir / ".gitkeep").write_text("", encoding="utf-8")
            (custom_dir / "hero_light.png").write_bytes(b"old-light")
            (custom_dir / "hero_dark.jpg").write_bytes(b"keep-dark")
            (stickers_dir / "sample.png").write_bytes(b"keep-sticker")

            src_file = root / "picked_hero.WEBP"
            src_file.write_bytes(b"new-webp-data")

            dest = install_custom_hero_file(root, "light", src_file)

            self.assertEqual(dest, custom_dir / "hero_light.webp")
            self.assertTrue(dest.is_file())
            self.assertEqual(dest.read_bytes(), b"new-webp-data")
            self.assertFalse((custom_dir / "hero_light.png").exists())
            self.assertTrue((custom_dir / "hero_dark.jpg").is_file())
            self.assertTrue((custom_dir / ".gitkeep").is_file())
            self.assertTrue((stickers_dir / "sample.png").is_file())

    def test_install_custom_hero_same_file_is_noop(self) -> None:
        from src.settings_ui import install_custom_hero_file

        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            custom_dir = root / "assets" / "custom"
            custom_dir.mkdir(parents=True)
            existing = custom_dir / "hero_dark.png"
            existing.write_bytes(b"same-bytes")

            dest = install_custom_hero_file(root, "dark", existing)

            self.assertEqual(dest.resolve(), existing.resolve())
            self.assertEqual(existing.read_bytes(), b"same-bytes")

    def test_install_custom_hero_rejects_missing_or_unsupported_extension(self) -> None:
        from src.settings_ui import install_custom_hero_file

        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            missing = root / "missing.png"
            with self.assertRaises(ValueError):
                install_custom_hero_file(root, "light", missing)

            bad = root / "hero.bmp"
            bad.write_bytes(b"bmp")
            with self.assertRaises(ValueError):
                install_custom_hero_file(root, "dark", bad)

    def test_clear_custom_hero_files_keeps_gitkeep_and_stickers(self) -> None:
        from src.settings_ui import clear_custom_hero_files

        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            custom_dir = root / "assets" / "custom"
            stickers_dir = custom_dir / "stickers"
            stickers_dir.mkdir(parents=True)
            (custom_dir / ".gitkeep").write_text("", encoding="utf-8")
            (custom_dir / "notes.txt").write_text("keep", encoding="utf-8")
            (stickers_dir / "sticker.png").write_bytes(b"keep")
            (custom_dir / "hero_light.png").write_bytes(b"rm1")
            (custom_dir / "hero_dark.webp").write_bytes(b"rm2")
            (custom_dir / "hero.jpg").write_bytes(b"rm3")

            deleted = clear_custom_hero_files(root)

            self.assertEqual(deleted, 3)
            self.assertFalse((custom_dir / "hero_light.png").exists())
            self.assertFalse((custom_dir / "hero_dark.webp").exists())
            self.assertFalse((custom_dir / "hero.jpg").exists())
            self.assertTrue((custom_dir / ".gitkeep").is_file())
            self.assertTrue((custom_dir / "notes.txt").is_file())
            self.assertTrue((stickers_dir / "sticker.png").is_file())


class TestSettingsWindow(_TestSettingsUiBase):
    def _make_custom_config(self) -> AppConfig:
        return AppConfig(
            renderer="web",
            theme="dark",
            animation_preset="sakura",
            subtitle_effect="shimmer",
            min_duration_ms=2200,
            max_duration_ms=5000,
            fade_in_ms=210,
            fade_out_ms=320,
            hero_fade_in_ms=1600,
            sound_enabled=False,
            sound_volume=0.72,
            sticker_enabled=False,
            antigravity_exe="C:/Custom/Antigravity.exe",
            antigravity_args=["--remote-debugging-port=9222", "--flag"],
            inherit_shortcut_args=False,
            brand_title="My Gravity",
            quotes={"light": ["Light line 1", "Light line 2"], "dark": ["Dark only"]},
            sticker_captions=["Cap 1", "Cap 2"],
        )

    def test_loads_existing_config_into_widgets(self) -> None:
        from src.settings_ui import SettingsWindow

        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            cfg_path = root / "config.json"
            expected = self._make_custom_config()
            save_config(cfg_path, expected)

            win = SettingsWindow(config_path=cfg_path, project_root=root)
            try:
                self.assertEqual(win.brand_title_edit.text(), "My Gravity")
                self.assertEqual(
                    win.light_quotes_edit.toPlainText().splitlines(),
                    ["Light line 1", "Light line 2"],
                )
                self.assertEqual(
                    win.dark_quotes_edit.toPlainText().splitlines(),
                    ["Dark only"],
                )
                self.assertEqual(
                    win.sticker_captions_edit.toPlainText().splitlines(),
                    ["Cap 1", "Cap 2"],
                )
                self.assertTrue(win.animation_buttons["sakura"].isChecked())
                self.assertTrue(win.subtitle_effect_buttons["shimmer"].isChecked())
                self.assertTrue(win.engine_buttons["web"].isChecked())
                self.assertTrue(win.theme_buttons["dark"].isChecked())
                self.assertEqual(win.min_duration_slider.value(), 2200)
                self.assertEqual(win.max_duration_slider.value(), 5000)
                self.assertEqual(win.hero_fade_in_slider.minimum(), 0)
                self.assertEqual(win.hero_fade_in_slider.value(), 1600)
                self.assertEqual(win.hero_fade_in_label.text(), "1.6 秒")
                self.assertFalse(win.sound_checkbox.isChecked())
                self.assertEqual(win.volume_slider.value(), 72)
                self.assertFalse(win.sticker_checkbox.isChecked())
                self.assertEqual(win.build_config(), expected)
            finally:
                win.close()
                win.deleteLater()

    def test_edit_build_config_syncs_bounds_and_preserves_non_ui_fields(self) -> None:
        from src.settings_ui import SettingsWindow

        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            cfg_path = root / "config.json"
            initial = self._make_custom_config()
            save_config(cfg_path, initial)

            win = SettingsWindow(config_path=cfg_path, project_root=root)
            try:
                win.brand_title_edit.setText("  Starlight IDE  ")
                win.light_quotes_edit.setPlainText("\nDawn line\n  \nSecond dawn\n")
                win.dark_quotes_edit.setPlainText("   \n")
                win.sticker_captions_edit.setPlainText("Ready\nGo!\n")
                win.animation_buttons["meteor"].click()
                win.subtitle_effect_buttons["typewriter"].click()
                win.engine_buttons["native"].click()
                win.theme_buttons["light"].click()
                win.max_duration_slider.setValue(3000)
                win.min_duration_slider.setValue(4100)
                win.hero_fade_in_slider.setValue(0)
                win.sound_checkbox.setChecked(True)
                win.volume_slider.setValue(55)
                win.sticker_checkbox.setChecked(True)

                built = win.build_config()
                defaults = AppConfig()

                self.assertEqual(win.max_duration_slider.value(), 4100)
                self.assertEqual(built.brand_title, "Starlight IDE")
                self.assertEqual(built.quotes["light"], ["Dawn line", "Second dawn"])
                self.assertEqual(built.quotes["dark"], defaults.quotes["dark"])
                self.assertEqual(built.sticker_captions, ["Ready", "Go!"])
                self.assertEqual(built.animation_preset, "meteor")
                self.assertEqual(built.subtitle_effect, "typewriter")
                self.assertEqual(built.renderer, "native")
                self.assertEqual(built.theme, "light")
                self.assertEqual(built.min_duration_ms, 4100)
                self.assertEqual(built.max_duration_ms, 4100)
                self.assertEqual(built.hero_fade_in_ms, 0)
                self.assertEqual(win.hero_fade_in_label.text(), "0.0 秒")
                self.assertTrue(built.sound_enabled)
                self.assertAlmostEqual(built.sound_volume, 0.55)
                self.assertTrue(built.sticker_enabled)

                self.assertEqual(built.antigravity_exe, initial.antigravity_exe)
                self.assertEqual(built.antigravity_args, initial.antigravity_args)
                self.assertEqual(built.inherit_shortcut_args, initial.inherit_shortcut_args)
                self.assertEqual(built.fade_in_ms, initial.fade_in_ms)
                self.assertEqual(built.fade_out_ms, initial.fade_out_ms)
            finally:
                win.close()
                win.deleteLater()

    def test_save_roundtrip_preserves_unknown_keys_and_handles_oserror(self) -> None:
        from src.settings_ui import SettingsWindow

        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            cfg_path = root / "config.json"
            cfg_path.write_text(
                json.dumps(
                    {
                        "brand_title": "Before",
                        "antigravity_exe": "D:/Apps/Antigravity.exe",
                        "custom_extra_key": "preserve-me",
                    }
                ),
                encoding="utf-8",
            )

            win = SettingsWindow(config_path=cfg_path, project_root=root)
            try:
                win.brand_title_edit.setText("After Save")
                win.animation_buttons["minimal"].click()
                win.subtitle_effect_buttons["shimmer"].click()

                self.assertTrue(win.save())
                self.assertIn("已保存", win.status_label.text())
                loaded = load_config(cfg_path)
                self.assertEqual(loaded, win.build_config())
                self.assertEqual(loaded.brand_title, "After Save")
                self.assertEqual(loaded.animation_preset, "minimal")
                self.assertEqual(loaded.subtitle_effect, "shimmer")

                raw = json.loads(cfg_path.read_text(encoding="utf-8"))
                self.assertEqual(raw.get("custom_extra_key"), "preserve-me")
                self.assertEqual(raw.get("antigravity_exe"), "D:/Apps/Antigravity.exe")

                with mock.patch("src.settings_ui.save_config", side_effect=OSError("disk full")):
                    self.assertFalse(win.save())
                    self.assertIn("disk full", win.status_label.text())
            finally:
                win.close()
                win.deleteLater()

    def test_reset_defaults_preserves_antigravity_path_and_args(self) -> None:
        from src.settings_ui import SettingsWindow

        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            cfg_path = root / "config.json"
            initial = self._make_custom_config()
            save_config(cfg_path, initial)

            win = SettingsWindow(config_path=cfg_path, project_root=root)
            try:
                win.reset_defaults()
                after = win.build_config()
                defaults = AppConfig()

                self.assertEqual(after.brand_title, defaults.brand_title)
                self.assertEqual(after.renderer, defaults.renderer)
                self.assertEqual(after.theme, defaults.theme)
                self.assertEqual(after.animation_preset, defaults.animation_preset)
                self.assertEqual(after.subtitle_effect, defaults.subtitle_effect)
                self.assertEqual(after.min_duration_ms, defaults.min_duration_ms)
                self.assertEqual(after.max_duration_ms, defaults.max_duration_ms)
                self.assertEqual(after.hero_fade_in_ms, defaults.hero_fade_in_ms)
                self.assertEqual(win.hero_fade_in_slider.value(), defaults.hero_fade_in_ms)
                self.assertEqual(after.sound_enabled, defaults.sound_enabled)
                self.assertAlmostEqual(after.sound_volume, defaults.sound_volume)
                self.assertEqual(after.sticker_enabled, defaults.sticker_enabled)
                self.assertEqual(after.quotes, defaults.quotes)
                self.assertEqual(after.sticker_captions, defaults.sticker_captions)

                self.assertEqual(after.antigravity_exe, initial.antigravity_exe)
                self.assertEqual(after.antigravity_args, initial.antigravity_args)
                self.assertEqual(after.inherit_shortcut_args, initial.inherit_shortcut_args)
            finally:
                win.close()
                win.deleteLater()

    def test_install_and_clear_hero_methods_update_status_label(self) -> None:
        from src.settings_ui import SettingsWindow

        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            cfg_path = root / "config.json"
            save_config(cfg_path, AppConfig())
            src = root / "my_light.png"
            src.write_bytes(b"png-bytes")

            win = SettingsWindow(config_path=cfg_path, project_root=root)
            try:
                self.assertIn("默认", win.hero_status_label.text())
                installed = win.install_custom_hero("light", src)
                self.assertEqual(installed, root / "assets" / "custom" / "hero_light.png")
                self.assertIn("亮色自定义", win.hero_status_label.text())

                removed = win.clear_custom_heroes()
                self.assertEqual(removed, 1)
                self.assertIn("默认", win.hero_status_label.text())
            finally:
                win.close()
                win.deleteLater()

    def test_launch_preview_writes_draft_temp_config_and_cleans_up_on_close(self) -> None:
        from src.settings_ui import SettingsWindow

        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            cfg_path = root / "config.json"
            save_config(cfg_path, AppConfig(brand_title="Saved Title"))

            win = SettingsWindow(config_path=cfg_path, project_root=root)
            captured_tmp: Path | None = None
            fake_proc = mock.MagicMock()

            with mock.patch("src.settings_ui.subprocess.Popen", return_value=fake_proc) as popen_mock:
                win.brand_title_edit.setText("Draft Preview")
                win.animation_buttons["meteor"].click()
                win.subtitle_effect_buttons["typewriter"].click()
                win.hero_fade_in_slider.setValue(2200)

                proc = win.launch_preview("dark")
                self.assertIs(proc, fake_proc)
                self.assertEqual(popen_mock.call_count, 1)

                args, kwargs = popen_mock.call_args
                cmd = args[0]
                self.assertEqual(cmd[:3], [sys.executable, "-m", "src.cli"])
                self.assertIn("--config", cmd)
                self.assertIn("--theme", cmd)
                self.assertIn("--preview", cmd)
                tmp_idx = cmd.index("--config") + 1
                theme_idx = cmd.index("--theme") + 1
                captured_tmp = Path(cmd[tmp_idx])
                self.assertEqual(cmd[theme_idx], "dark")
                self.assertEqual(kwargs.get("cwd"), str(root))
                if os.name == "nt":
                    expected_flags = getattr(subprocess, "CREATE_NO_WINDOW", 0)
                    self.assertEqual(kwargs.get("creationflags"), expected_flags)

                self.assertTrue(captured_tmp.is_file())
                draft_cfg = load_config(captured_tmp)
                self.assertEqual(draft_cfg.brand_title, "Draft Preview")
                self.assertEqual(draft_cfg.animation_preset, "meteor")
                self.assertEqual(draft_cfg.subtitle_effect, "typewriter")
                self.assertEqual(draft_cfg.hero_fade_in_ms, 2200)

                self.assertEqual(load_config(cfg_path).brand_title, "Saved Title")

            win.close()
            win.deleteLater()
            self.assertIsNotNone(captured_tmp)
            assert captured_tmp is not None
            self.assertFalse(captured_tmp.exists())

    def test_preview_temp_file_kept_while_running_and_deleted_when_finished(self) -> None:
        from src.settings_ui import SettingsWindow

        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            cfg_path = root / "config.json"
            save_config(cfg_path, AppConfig())

            win = SettingsWindow(config_path=cfg_path, project_root=root)
            captured_tmp: Path | None = None
            fake_proc = mock.MagicMock()
            fake_proc.poll.return_value = None

            try:
                with mock.patch("src.settings_ui.subprocess.Popen", return_value=fake_proc):
                    proc = win.launch_preview("light")
                    self.assertIs(proc, fake_proc)

                self.assertEqual(len(win._preview_sessions), 1)
                captured_tmp = win._preview_sessions[0][1]
                self.assertTrue(captured_tmp.is_file())

                # a) Child still running (poll() -> None): closeEvent leaves draft file intact.
                win.close()
                self.assertTrue(captured_tmp.is_file())
                self.assertEqual(len(win._preview_sessions), 1)

                # b) Child finished (poll() -> 0): cleanup unlinks draft file cleanly.
                fake_proc.poll.return_value = 0
                win._cleanup_preview_temp_files()
                self.assertFalse(captured_tmp.exists())
                self.assertEqual(win._preview_sessions, [])
                self.assertEqual(win._preview_temp_files, [])
            finally:
                if captured_tmp is not None:
                    captured_tmp.unlink(missing_ok=True)
                win.deleteLater()

    def test_sweep_stale_preview_temp_files_only_removes_expired_files(self) -> None:
        from src.settings_ui import SettingsWindow

        with tempfile.TemporaryDirectory() as tmp:
            temp_dir = Path(tmp)
            stale_file = temp_dir / "ag_splash_preview_stale.json"
            fresh_file = temp_dir / "ag_splash_preview_fresh.json"
            unrelated_file = temp_dir / "other_file.json"
            stale_file.write_text("{}", encoding="utf-8")
            fresh_file.write_text("{}", encoding="utf-8")
            unrelated_file.write_text("{}", encoding="utf-8")

            stale_mtime = stale_file.stat().st_mtime - 700.0
            os.utime(stale_file, (stale_mtime, stale_mtime))

            SettingsWindow._sweep_stale_preview_temp_files(
                max_age_seconds=600.0,
                temp_dir=temp_dir,
            )

            self.assertFalse(stale_file.exists())
            self.assertTrue(fresh_file.is_file())
            self.assertTrue(unrelated_file.is_file())

    def test_build_preview_command_shape(self) -> None:
        from src.settings_ui import SettingsWindow

        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            cfg_path = root / "config.json"
            tmp_cfg = root / "draft.json"
            win = SettingsWindow(config_path=cfg_path, project_root=root)
            try:
                cmd = win.build_preview_command("light", tmp_cfg)
                self.assertEqual(
                    cmd,
                    [
                        sys.executable,
                        "-m",
                        "src.cli",
                        "--config",
                        str(tmp_cfg),
                        "--theme",
                        "light",
                        "--preview",
                    ],
                )
            finally:
                win.close()
                win.deleteLater()

    def test_no_legacy_name_in_settings_ui_source(self) -> None:
        src = (Path(__file__).resolve().parent.parent / "src" / "settings_ui.py").read_text(
            encoding="utf-8"
        )
        self.assertNotIn("吉米奈", src)


if __name__ == "__main__":
    unittest.main()
