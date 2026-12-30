from __future__ import annotations

import subprocess
import sys
import tempfile
import types
import unittest
from pathlib import Path
from unittest import mock

from PIL import Image, ImageStat

PROJECT_ROOT = Path(__file__).resolve().parent.parent


def _mean_brightness(image_path: Path) -> float:
    with Image.open(image_path) as img:
        rgb = img.convert("RGB")
        stat = ImageStat.Stat(rgb)
        return sum(stat.mean) / 3.0


def _assert_valid_screenshot(testcase: unittest.TestCase, image_path: Path) -> None:
    testcase.assertTrue(image_path.is_file(), f"Screenshot not created: {image_path}")
    with Image.open(image_path) as img:
        width, height = img.size
        testcase.assertGreaterEqual(width, 800, f"Width too small: {width}")
        testcase.assertGreaterEqual(height, 450, f"Height too small: {height}")
        rgb = img.convert("RGB")
        extrema = rgb.getextrema()
        testcase.assertEqual(len(extrema), 3)
        for ch_idx, (lo, hi) in enumerate(extrema):
            testcase.assertLess(lo, hi, f"Channel {ch_idx} is blank/uniform ({lo} == {hi})")


class TestRendererSmoke(unittest.TestCase):
    def _run_preview_screenshot(
        self,
        entry_args: list[str],
        engine: str,
        theme: str,
        shot_path: Path,
        cwd: Path = PROJECT_ROOT,
    ) -> subprocess.CompletedProcess[str]:
        cmd = [
            sys.executable,
            *entry_args,
            "--engine",
            engine,
            "--theme",
            theme,
            "--preview",
            "--no-sound",
            "--screenshot",
            str(shot_path),
            "--screenshot-at",
            "1200",
        ]
        return subprocess.run(
            cmd,
            cwd=str(cwd),
            capture_output=True,
            text=True,
            timeout=30,
        )

    def _verify_engine_light_and_dark(self, engine: str) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            tmp_dir = Path(tmp)
            light_shot = tmp_dir / f"{engine}_light.png"
            dark_shot = tmp_dir / f"{engine}_dark.png"

            light_proc = self._run_preview_screenshot(["-m", "src.cli"], engine, "light", light_shot)
            self.assertEqual(
                light_proc.returncode,
                0,
                f"{engine} light failed ({light_proc.returncode}): {light_proc.stderr}",
            )
            _assert_valid_screenshot(self, light_shot)

            dark_proc = self._run_preview_screenshot(["-m", "src.cli"], engine, "dark", dark_shot)
            self.assertEqual(
                dark_proc.returncode,
                0,
                f"{engine} dark failed ({dark_proc.returncode}): {dark_proc.stderr}",
            )
            _assert_valid_screenshot(self, dark_shot)

            light_mean = _mean_brightness(light_shot)
            dark_mean = _mean_brightness(dark_shot)
            self.assertGreater(
                light_mean,
                dark_mean,
                f"{engine}: expected light brightness ({light_mean:.2f}) > dark ({dark_mean:.2f})",
            )

    def test_native_engine_light_and_dark_smoke(self) -> None:
        self._verify_engine_light_and_dark("native")

    def test_web_engine_light_and_dark_smoke(self) -> None:
        self._verify_engine_light_and_dark("web")

    def test_launch_pyw_from_foreign_cwd(self) -> None:
        launch_pyw = PROJECT_ROOT / "launch.pyw"
        self.assertTrue(launch_pyw.is_file(), f"Missing entrypoint: {launch_pyw}")
        with tempfile.TemporaryDirectory() as tmp:
            shot = Path(tmp) / "launch_pyw_light.png"
            proc = self._run_preview_screenshot(
                [str(launch_pyw)],
                "native",
                "light",
                shot,
                cwd=Path(tempfile.gettempdir()),
            )
            self.assertEqual(
                proc.returncode,
                0,
                f"launch.pyw failed ({proc.returncode}): {proc.stderr}",
            )
            _assert_valid_screenshot(self, shot)


class TestCliUnit(unittest.TestCase):
    def test_preview_skips_lock_and_does_not_launch_antigravity(self) -> None:
        from src import cli

        captured: list[object] = []

        def fake_native(ctx: object) -> int:
            captured.append(ctx)
            return 0

        with (
            mock.patch("src.cli.SingleInstanceLock") as mock_lock_cls,
            mock.patch("src.cli.discover_antigravity_launch_target") as mock_discover,
            mock.patch("src.cli.launch_antigravity") as mock_launch,
            mock.patch("src.renderers.native_qt.run_native_splash", side_effect=fake_native) as mock_native,
        ):
            rc = cli.main(
                ["--engine", "native", "--theme", "dark", "--preview", "--no-sound", "--no-sticker"]
            )

        self.assertEqual(rc, 0)
        mock_lock_cls.assert_not_called()
        mock_discover.assert_not_called()
        mock_launch.assert_not_called()
        mock_native.assert_called_once()
        ctx = captured[0]
        self.assertEqual(ctx.theme, "dark")
        self.assertIsNone(ctx.audio_wav_path)
        self.assertIsNone(ctx.sticker_image_path)
        self.assertTrue(ctx.is_ready_callback())

    def test_non_preview_exits_silently_when_lock_already_held(self) -> None:
        from src import cli

        lock_instance = mock.Mock()
        lock_instance.acquire.return_value = False

        with (
            mock.patch("src.cli.SingleInstanceLock", return_value=lock_instance),
            mock.patch("src.cli.discover_antigravity_launch_target", return_value=None) as mock_discover,
            mock.patch("src.cli.launch_antigravity") as mock_launch,
            mock.patch("src.renderers.native_qt.run_native_splash") as mock_native,
        ):
            rc = cli.main(["--engine", "native", "--theme", "light"])

        self.assertEqual(rc, 0)
        lock_instance.acquire.assert_called_once()
        lock_instance.release.assert_called_once()
        mock_discover.assert_not_called()
        mock_launch.assert_not_called()
        mock_native.assert_not_called()

    def test_non_preview_forwards_inherited_config_and_cli_args_and_releases_lock(self) -> None:
        from src import cli
        from src.core.config import AppConfig, LaunchTarget

        lock_instance = mock.Mock()
        lock_instance.acquire.return_value = True
        watcher_instance = mock.Mock()
        watcher_instance.is_ready.return_value = False
        fake_exe = Path("C:/Apps/Antigravity/Antigravity.exe")
        fake_cwd = Path("C:/Apps/Antigravity")
        fake_target = LaunchTarget(
            exe_path=fake_exe,
            args=["--remote-debugging-port=0"],
            cwd=fake_cwd,
        )
        fake_cfg = AppConfig(antigravity_args=["--enable-features=Demo"])

        fake_web_qt = types.ModuleType("src.renderers.web_qt")
        mock_web = mock.Mock(return_value=0)
        fake_web_qt.run_web_splash = mock_web  # type: ignore[attr-defined]

        with (
            mock.patch("src.cli.load_config", return_value=fake_cfg),
            mock.patch("src.cli.SingleInstanceLock", return_value=lock_instance),
            mock.patch("src.cli.discover_antigravity_launch_target", return_value=fake_target),
            mock.patch("src.cli.WindowReadyWatcher", return_value=watcher_instance),
            mock.patch("src.cli.launch_antigravity") as mock_launch,
            mock.patch.dict(sys.modules, {"src.renderers.web_qt": fake_web_qt}),
        ):
            rc = cli.main(
                [
                    "--engine",
                    "web",
                    "--theme",
                    "light",
                    "--pass-arg",
                    "--new-window",
                    "--",
                    "D:/workspace",
                ]
            )

        self.assertEqual(rc, 0)
        lock_instance.acquire.assert_called_once()
        watcher_instance.snapshot_existing_windows.assert_called_once()
        mock_launch.assert_called_once_with(
            fake_exe,
            extra_args=[
                "--remote-debugging-port=0",
                "--enable-features=Demo",
                "--new-window",
                "D:/workspace",
            ],
            cwd=fake_cwd,
        )
        mock_web.assert_called_once()
        ctx = mock_web.call_args.args[0]
        self.assertIs(ctx.is_ready_callback, watcher_instance.is_ready)
        lock_instance.release.assert_called_once()

    def test_non_preview_missing_exe_shows_notice_without_crashing(self) -> None:
        from src import cli

        lock_instance = mock.Mock()
        lock_instance.acquire.return_value = True

        with (
            mock.patch("src.cli.SingleInstanceLock", return_value=lock_instance),
            mock.patch("src.cli.discover_antigravity_launch_target", return_value=None),
            mock.patch("src.cli.launch_antigravity") as mock_launch,
            mock.patch("src.cli._show_missing_exe_notice") as mock_notice,
            mock.patch("src.renderers.native_qt.run_native_splash", return_value=0) as mock_native,
        ):
            rc = cli.main(["--engine", "native", "--theme", "light"])

        self.assertEqual(rc, 0)
        mock_launch.assert_not_called()
        mock_native.assert_called_once()
        mock_notice.assert_called_once()
        lock_instance.release.assert_called_once()

    def test_non_preview_launch_failure_sets_ready_and_shows_notice(self) -> None:
        from src import cli
        from src.core.config import LaunchTarget

        lock_instance = mock.Mock()
        lock_instance.acquire.return_value = True
        watcher_instance = mock.Mock()
        watcher_instance.is_ready.return_value = False
        fake_exe = Path("C:/Apps/Antigravity/Antigravity.exe")
        fake_config = PROJECT_ROOT / "config.json"

        with (
            mock.patch("src.cli.SingleInstanceLock", return_value=lock_instance),
            mock.patch(
                "src.cli.discover_antigravity_launch_target",
                return_value=LaunchTarget(exe_path=fake_exe, args=["--remote-debugging-port=0"], cwd=fake_exe.parent),
            ),
            mock.patch("src.cli.WindowReadyWatcher", return_value=watcher_instance),
            mock.patch("src.cli.launch_antigravity", return_value=None) as mock_launch,
            mock.patch("src.cli._show_launch_failed_notice") as mock_notice,
            mock.patch("src.renderers.native_qt.run_native_splash", return_value=0) as mock_native,
        ):
            rc = cli.main(["--engine", "native", "--theme", "light", "--config", str(fake_config)])

        self.assertEqual(rc, 0)
        mock_launch.assert_called_once_with(
            fake_exe, extra_args=["--remote-debugging-port=0"], cwd=fake_exe.parent
        )
        mock_native.assert_called_once()
        ctx = mock_native.call_args.args[0]
        self.assertTrue(ctx.is_ready_callback())
        watcher_instance.is_ready.assert_not_called()
        mock_notice.assert_called_once_with(fake_exe, fake_config)
        lock_instance.release.assert_called_once()

    def test_unknown_option_before_double_dash_strips_first_separator(self) -> None:
        from src import cli
        from src.core.config import LaunchTarget

        lock_instance = mock.Mock()
        lock_instance.acquire.return_value = True
        watcher_instance = mock.Mock()
        watcher_instance.is_ready.return_value = True
        fake_exe = Path("C:/Apps/Antigravity/Antigravity.exe")

        with (
            mock.patch("src.cli.SingleInstanceLock", return_value=lock_instance),
            mock.patch(
                "src.cli.discover_antigravity_launch_target",
                return_value=LaunchTarget(exe_path=fake_exe, args=[], cwd=fake_exe.parent),
            ),
            mock.patch("src.cli.WindowReadyWatcher", return_value=watcher_instance),
            mock.patch("src.cli.launch_antigravity", return_value=mock.Mock()) as mock_launch,
            mock.patch("src.renderers.native_qt.run_native_splash", return_value=0),
        ):
            rc = cli.main(
                ["--engine", "native", "--foo", "--", "D:/workspace", "--", "tail"]
            )

        self.assertEqual(rc, 0)
        mock_launch.assert_called_once_with(
            fake_exe, extra_args=["--foo", "D:/workspace", "--", "tail"], cwd=fake_exe.parent
        )

    def test_show_info_messagebox_sets_explicit_ctypes_signatures(self) -> None:
        import ctypes
        from src import cli

        fake_msg_box = mock.Mock(return_value=1)
        fake_user32 = mock.Mock(MessageBoxW=fake_msg_box)
        fake_windll = mock.Mock(user32=fake_user32)

        with mock.patch("src.cli.ctypes.windll", fake_windll, create=True):
            cli._show_info_messagebox("hello", "title")

        self.assertEqual(
            fake_msg_box.argtypes,
            (ctypes.c_void_p, ctypes.c_wchar_p, ctypes.c_wchar_p, ctypes.c_uint),
        )
        self.assertIs(fake_msg_box.restype, ctypes.c_int)
        fake_msg_box.assert_called_once_with(0, "hello", "title", 0x00000040)

    def test_importing_cli_does_not_load_qt_webengine(self) -> None:
        script = (
            "import sys, src.cli; "
            "assert 'PyQt5.QtWebEngineWidgets' not in sys.modules, 'QtWebEngineWidgets loaded eagerly'"
        )
        proc = subprocess.run(
            [sys.executable, "-c", script],
            cwd=str(PROJECT_ROOT),
            capture_output=True,
            text=True,
            timeout=15,
        )
        self.assertEqual(proc.returncode, 0, f"stderr: {proc.stderr}")

    def test_renderers_lazy_exports(self) -> None:
        script = (
            "import sys, src.renderers as r; "
            "assert 'SplashContext' in r.__all__ and 'ThemeMode' in r.__all__; "
            "assert 'NativeSplashWindow' in r.__all__ and 'WebSplashWindow' in r.__all__; "
            "assert 'src.renderers.native_qt' not in sys.modules; "
            "assert 'src.renderers.web_qt' not in sys.modules; "
            "assert 'PyQt5.QtWebEngineWidgets' not in sys.modules; "
            "\ntry:\n    getattr(r, 'NoSuchAttr')\n    raise AssertionError('expected AttributeError')\n"
            "except AttributeError:\n    pass\n"
            "assert callable(r.run_native_splash); "
            "assert 'src.renderers.native_qt' in sys.modules; "
            "assert 'PyQt5.QtWebEngineWidgets' not in sys.modules; "
            "assert callable(r.run_web_splash); "
            "assert 'src.renderers.web_qt' in sys.modules"
        )
        proc = subprocess.run(
            [sys.executable, "-c", script],
            cwd=str(PROJECT_ROOT),
            capture_output=True,
            text=True,
            timeout=15,
        )
        self.assertEqual(proc.returncode, 0, f"stderr: {proc.stderr}")

    def test_native_and_web_windows_quit_on_external_close(self) -> None:
        for module_name, cls_name, close_delay_ms in (
            ("src.renderers.native_qt", "NativeSplashWindow", 80),
            ("src.renderers.web_qt", "WebSplashWindow", 150),
        ):
            with self.subTest(window=cls_name):
                script = (
                    "import sys\n"
                    f"from {module_name} import {cls_name}\n"
                    "from PyQt5.QtCore import Qt, QTimer\n"
                    "from PyQt5.QtWidgets import QApplication\n"
                    "from src.renderers.base import SplashContext\n"
                    f"if {cls_name!r} == 'WebSplashWindow':\n"
                    "    from src.renderers.web_qt import _write_stderr\n"
                    "    orig = sys.stderr\n"
                    "    sys.stderr = None\n"
                    "    try:\n"
                    "        _write_stderr('safe when stderr is None\\n')\n"
                    "    finally:\n"
                    "        sys.stderr = orig\n"
                    "app = QApplication([])\n"
                    "ctx = SplashContext(\n"
                    "    theme='light', brand_title='Antigravity', subtitle='Test',\n"
                    "    logo_svg_path=None, hero_image_path=None, sticker_image_path=None,\n"
                    "    sticker_label='', sticker_caption='', audio_wav_path=None,\n"
                    "    sound_volume=0.0, min_duration_ms=60000, max_duration_ms=60000,\n"
                    "    fade_in_ms=0, fade_out_ms=200, is_ready_callback=lambda: False,\n"
                    ")\n"
                    f"win = {cls_name}(ctx)\n"
                    "assert win.testAttribute(Qt.WA_QuitOnClose) is True, 'WA_QuitOnClose must be True'\n"
                    "win.show()\n"
                    f"QTimer.singleShot({close_delay_ms}, win.close)\n"
                    "app.exec_()\n"
                    "assert win._finished is True, 'window should mark _finished on external close'\n"
                )
                proc = subprocess.run(
                    [sys.executable, "-c", script],
                    cwd=str(PROJECT_ROOT),
                    capture_output=True,
                    text=True,
                    timeout=15,
                )
                self.assertEqual(
                    proc.returncode,
                    0,
                    f"{cls_name} close test failed ({proc.returncode}): {proc.stderr}",
                )

    def test_sticker_badge_prefix_uses_gemini(self) -> None:
        native_src = (PROJECT_ROOT / "src" / "renderers" / "native_qt.py").read_text(encoding="utf-8")
        web_js = (PROJECT_ROOT / "web" / "splash.js").read_text(encoding="utf-8")
        self.assertIn("✦ Gemini · ", native_src)
        self.assertIn('"✦ Gemini"', native_src)
        self.assertNotIn("✦ 吉米奈", native_src)
        self.assertIn("✦ Gemini · ", web_js)
        self.assertIn('"✦ Gemini"', web_js)
        self.assertNotIn("✦ 吉米奈", web_js)

    def test_cli_overrides_animation_subtitle_effect_subtitle_and_brand_title(self) -> None:
        from src import cli

        captured: list[object] = []

        def fake_native(ctx: object) -> int:
            captured.append(ctx)
            return 0

        with mock.patch("src.renderers.native_qt.run_native_splash", side_effect=fake_native):
            rc = cli.main(
                [
                    "--engine",
                    "native",
                    "--theme",
                    "dark",
                    "--preview",
                    "--animation",
                    "meteor",
                    "--subtitle-effect",
                    "typewriter",
                    "--subtitle",
                    "  Custom Quote  ",
                    "--brand-title",
                    "  Star Studio  ",
                ]
            )

        self.assertEqual(rc, 0)
        ctx = captured[0]
        self.assertEqual(ctx.animation_preset, "meteor")
        self.assertEqual(ctx.subtitle_effect, "typewriter")
        self.assertEqual(ctx.subtitle, "Custom Quote")
        self.assertEqual(ctx.brand_title, "Star Studio")

    def test_cli_uses_config_presets_and_ignores_blank_text_overrides(self) -> None:
        from src import cli
        from src.core.config import AppConfig

        captured: list[object] = []

        def fake_native(ctx: object) -> int:
            captured.append(ctx)
            return 0

        fake_cfg = AppConfig(
            animation_preset="sakura",
            subtitle_effect="shimmer",
            brand_title="Config Brand",
        )
        with (
            mock.patch("src.cli.load_config", return_value=fake_cfg),
            mock.patch("src.renderers.native_qt.run_native_splash", side_effect=fake_native),
        ):
            rc = cli.main(
                [
                    "--engine",
                    "native",
                    "--theme",
                    "light",
                    "--preview",
                    "--subtitle",
                    "   ",
                    "--brand-title",
                    "  ",
                ]
            )

        self.assertEqual(rc, 0)
        ctx = captured[0]
        self.assertEqual(ctx.animation_preset, "sakura")
        self.assertEqual(ctx.subtitle_effect, "shimmer")
        self.assertEqual(ctx.brand_title, "Config Brand")
        self.assertTrue(bool(ctx.subtitle.strip()))

    def test_cli_passes_config_and_override_hero_fade_in_ms(self) -> None:
        from src import cli
        from src.core.config import AppConfig

        captured: list[object] = []

        def fake_native(ctx: object) -> int:
            captured.append(ctx)
            return 0

        fake_cfg = AppConfig(hero_fade_in_ms=1400)
        with (
            mock.patch("src.cli.load_config", return_value=fake_cfg),
            mock.patch("src.renderers.native_qt.run_native_splash", side_effect=fake_native),
        ):
            rc = cli.main(["--engine", "native", "--theme", "light", "--preview"])
        self.assertEqual(rc, 0)
        self.assertEqual(captured[-1].hero_fade_in_ms, 1400)

        with (
            mock.patch("src.cli.load_config", return_value=fake_cfg),
            mock.patch("src.renderers.native_qt.run_native_splash", side_effect=fake_native),
        ):
            rc = cli.main(
                ["--engine", "native", "--theme", "dark", "--preview", "--hero-fade-in", "0"]
            )
        self.assertEqual(rc, 0)
        self.assertEqual(captured[-1].hero_fade_in_ms, 0)

    def test_native_hero_fade_alpha_curve_starts_at_zero_and_supports_instant(self) -> None:
        from src.renderers.native_qt import _hero_fade_alpha

        self.assertAlmostEqual(_hero_fade_alpha(0.0, 0), 1.0)
        self.assertAlmostEqual(_hero_fade_alpha(0.0, 1000), 0.0)
        a_early = _hero_fade_alpha(0.25, 1000)
        a_mid = _hero_fade_alpha(0.5, 1000)
        a_late = _hero_fade_alpha(0.75, 1000)
        self.assertGreater(a_early, 0.0)
        self.assertLess(a_early, a_mid)
        self.assertAlmostEqual(a_mid, 0.5)
        self.assertGreater(a_late, a_mid)
        self.assertLess(a_late, 1.0)
        self.assertAlmostEqual(_hero_fade_alpha(1.0, 1000), 1.0)
        self.assertAlmostEqual(_hero_fade_alpha(2.0, 1000), 1.0)

    def test_web_payload_and_assets_wire_hero_fade_in_ms(self) -> None:
        script = (
            "from src.renderers.base import SplashContext\n"
            "from src.renderers.web_qt import _build_config_payload\n"
            "ctx = SplashContext(\n"
            "    theme='dark', brand_title='Antigravity', subtitle='Test',\n"
            "    logo_svg_path=None, hero_image_path=None, sticker_image_path=None,\n"
            "    sticker_label='', sticker_caption='', audio_wav_path=None,\n"
            "    sound_volume=0.0, min_duration_ms=2800, max_duration_ms=4200,\n"
            "    fade_in_ms=350, fade_out_ms=450, is_ready_callback=lambda: True,\n"
            "    hero_fade_in_ms=1350,\n"
            ")\n"
            "payload = _build_config_payload(ctx)\n"
            "assert payload.get('heroFadeInMs') == 1350, f'unexpected payload: {payload}'\n"
        )
        proc = subprocess.run(
            [sys.executable, "-c", script],
            cwd=str(PROJECT_ROOT),
            capture_output=True,
            text=True,
            timeout=15,
        )
        self.assertEqual(proc.returncode, 0, f"stderr: {proc.stderr}")

        web_css = (PROJECT_ROOT / "web" / "splash.css").read_text(encoding="utf-8")
        web_js = (PROJECT_ROOT / "web" / "splash.js").read_text(encoding="utf-8")
        self.assertIn("--hero-fade-in-ms", web_css)
        self.assertIn("data-hero-fade", web_css)
        self.assertIn("heroFadeInMs", web_js)
        self.assertIn("hero_fade_in_ms", web_js)


if __name__ == "__main__":
    unittest.main()
