from __future__ import annotations

import os
import subprocess
import tempfile
import unittest
import uuid
from pathlib import Path
from unittest import mock

from src.core.audio import ChimePlayer
from src.core.process import (
    SingleInstanceLock,
    WindowReadyWatcher,
    enumerate_antigravity_windows,
    launch_antigravity,
)


class TestSingleInstanceLock(unittest.TestCase):
    def test_first_acquire_succeeds_second_fails_release_allows_reacquire(self) -> None:
        mutex_name = f"Local\\TestAntigravitySplash_{uuid.uuid4().hex}"
        lock1 = SingleInstanceLock(mutex_name)
        lock2 = SingleInstanceLock(mutex_name)
        try:
            self.assertTrue(lock1.acquire())
            self.assertFalse(lock2.acquire())

            lock1.release()
            self.assertTrue(lock2.acquire())
        finally:
            lock2.release()
            lock1.release()

    def test_release_is_idempotent(self) -> None:
        mutex_name = f"Local\\TestAntigravitySplash_{uuid.uuid4().hex}"
        lock = SingleInstanceLock(mutex_name)
        lock.release()
        self.assertTrue(lock.acquire())
        lock.release()
        lock.release()

    def test_context_manager_acquires_and_releases(self) -> None:
        mutex_name = f"Local\\TestAntigravitySplash_{uuid.uuid4().hex}"
        with SingleInstanceLock(mutex_name) as acquired:
            self.assertTrue(acquired)
            second = SingleInstanceLock(mutex_name)
            try:
                self.assertFalse(second.acquire())
            finally:
                second.release()

        third = SingleInstanceLock(mutex_name)
        try:
            self.assertTrue(third.acquire())
        finally:
            third.release()

    def test_fail_open_when_create_mutex_returns_zero(self) -> None:
        fake_kernel32 = mock.Mock()
        fake_kernel32.CreateMutexW.return_value = 0
        with mock.patch("src.core.process.ctypes.WinDLL", return_value=fake_kernel32):
            lock = SingleInstanceLock("Local\\TestFailOpen")
            self.assertTrue(lock.acquire())
            lock.release()


class TestEnumerateAntigravityWindows(unittest.TestCase):
    def test_filters_visible_title_and_excluded_pid(self) -> None:
        # Simulate windows: (hwnd, visible, title, pid)
        fake_windows = [
            (101, True, "Antigravity - Workspace", 2001),
            (102, True, "my antigravity notes", 2002),
            (103, False, "Antigravity Hidden", 2003),
            (104, True, "Antigravity Splash", 9999),  # excluded pid
            (105, True, "Notepad", 2005),
        ]

        fake_user32 = mock.Mock()

        def fake_enum_windows(callback, lparam):
            for hwnd, *_ in fake_windows:
                if not callback(hwnd, lparam):
                    break
            return True

        window_map = {item[0]: item for item in fake_windows}

        def fake_is_visible(hwnd):
            return 1 if window_map[hwnd][1] else 0

        def fake_get_len(hwnd):
            return len(window_map[hwnd][2])

        def fake_get_text(hwnd, buf, max_count):
            text = window_map[hwnd][2][: max_count - 1]
            buf.value = text
            return len(text)

        def fake_get_pid(hwnd, pid_ptr):
            pid_ptr._obj.value = window_map[hwnd][3]
            return 1

        fake_user32.EnumWindows.side_effect = fake_enum_windows
        fake_user32.IsWindowVisible.side_effect = fake_is_visible
        fake_user32.GetWindowTextLengthW.side_effect = fake_get_len
        fake_user32.GetWindowTextW.side_effect = fake_get_text
        fake_user32.GetWindowThreadProcessId.side_effect = fake_get_pid

        fake_windll = mock.Mock(user32=fake_user32)
        with mock.patch("src.core.process.ctypes.windll", fake_windll, create=True):
            result = enumerate_antigravity_windows(
                title_substring="Antigravity",
                exclude_pids={9999},
            )

        self.assertEqual(result, {101, 102})

    def test_returns_empty_set_on_win32_error(self) -> None:
        fake_user32 = mock.Mock()
        fake_user32.EnumWindows.side_effect = OSError("user32 failure")
        fake_windll = mock.Mock(user32=fake_user32)
        with mock.patch("src.core.process.ctypes.windll", fake_windll, create=True):
            self.assertEqual(enumerate_antigravity_windows(), set())


class TestWindowReadyWatcher(unittest.TestCase):
    def test_detects_new_window_and_ignores_unchanged(self) -> None:
        snapshots = [set(), set(), {42}, {42, 77}]
        calls = iter(snapshots)
        watcher = WindowReadyWatcher(enumerator=lambda: next(calls))

        baseline = watcher.snapshot_existing_windows()
        self.assertEqual(baseline, set())
        self.assertFalse(watcher.already_running)
        self.assertFalse(watcher.is_ready())
        self.assertTrue(watcher.is_ready())

    def test_transitions_from_empty_baseline_to_ready_on_new_window(self) -> None:
        state = {"windows": set()}
        watcher = WindowReadyWatcher(enumerator=lambda: set(state["windows"]))
        watcher.snapshot_existing_windows()
        self.assertFalse(watcher.is_ready())
        state["windows"] = {555}
        self.assertTrue(watcher.is_ready())

    def test_already_running_returns_ready_immediately(self) -> None:
        enum_mock = mock.Mock(return_value={1234})
        watcher = WindowReadyWatcher(enumerator=enum_mock)
        baseline = watcher.snapshot_existing_windows()
        self.assertEqual(baseline, {1234})
        self.assertTrue(watcher.already_running)
        enum_mock.reset_mock()

        self.assertTrue(watcher.is_ready())
        enum_mock.assert_not_called()


class TestLaunchAntigravity(unittest.TestCase):
    def test_returns_none_when_exe_missing(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            missing = Path(tmp) / "Antigravity.exe"
            with mock.patch("src.core.process.subprocess.Popen") as popen_mock:
                result = launch_antigravity(missing)
            self.assertIsNone(result)
            popen_mock.assert_not_called()

    def test_launches_detached_process_with_expected_args(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            exe_path = Path(tmp) / "Antigravity.exe"
            exe_path.write_bytes(b"MZ")
            fake_proc = mock.Mock()

            with mock.patch("src.core.process.subprocess.Popen", return_value=fake_proc) as popen_mock:
                result = launch_antigravity(exe_path, extra_args=["--new-window", "--test"])

            self.assertIs(result, fake_proc)
            expected_flags = (
                getattr(subprocess, "DETACHED_PROCESS", 0x00000008)
                | getattr(subprocess, "CREATE_NEW_PROCESS_GROUP", 0x00000200)
            )
            popen_mock.assert_called_once_with(
                [str(exe_path), "--new-window", "--test"],
                cwd=str(exe_path.parent),
                stdin=subprocess.DEVNULL,
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
                close_fds=True,
                creationflags=expected_flags,
            )

    def test_returns_none_on_os_error(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            exe_path = Path(tmp) / "Antigravity.exe"
            exe_path.write_bytes(b"MZ")

            with mock.patch("src.core.process.subprocess.Popen", side_effect=OSError("boom")):
                self.assertIsNone(launch_antigravity(exe_path))

    def test_scrubs_electron_run_as_node_and_respects_custom_cwd(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            exe_path = root / "Antigravity.exe"
            exe_path.write_bytes(b"MZ")
            custom_cwd = root / "workdir"
            custom_cwd.mkdir()

            with mock.patch.dict("os.environ", {"ELECTRON_RUN_AS_NODE": "1"}, clear=False):
                with mock.patch("src.core.process.subprocess.Popen") as popen_mock:
                    launch_antigravity(
                        exe_path,
                        extra_args=["--remote-debugging-port=0"],
                        cwd=custom_cwd,
                    )

            popen_mock.assert_called_once()
            _, kwargs = popen_mock.call_args
            self.assertEqual(kwargs["cwd"], str(custom_cwd))
            child_env = kwargs.get("env")
            self.assertIsNotNone(child_env)
            assert child_env is not None
            self.assertFalse(any(k.upper() == "ELECTRON_RUN_AS_NODE" for k in child_env))


class TestChimePlayer(unittest.TestCase):
    def test_returns_false_for_none_missing_or_zero_volume(self) -> None:
        self.assertFalse(ChimePlayer(None, volume=0.5).play())

        with tempfile.TemporaryDirectory() as tmp:
            missing = Path(tmp) / "missing.wav"
            self.assertFalse(ChimePlayer(missing, volume=0.5).play())

            wav = Path(tmp) / "chime.wav"
            wav.write_bytes(b"RIFF")
            player_zero = ChimePlayer(wav, volume=0.0)
            self.assertEqual(player_zero.volume, 0.0)
            self.assertFalse(player_zero.play())

            player_negative = ChimePlayer(wav, volume=-1.0)
            self.assertEqual(player_negative.volume, 0.0)
            self.assertFalse(player_negative.play())

            player_over = ChimePlayer(wav, volume=2.5)
            self.assertEqual(player_over.volume, 1.0)

    def test_winsound_fallback_and_failure_safety(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            wav = Path(tmp) / "chime.wav"
            wav.write_bytes(b"RIFF")
            player = ChimePlayer(wav, volume=0.45)

            with (
                mock.patch("src.core.audio.QCoreApplication.instance", return_value=None),
                mock.patch("src.core.audio.winsound.PlaySound") as play_mock,
            ):
                self.assertTrue(player.play())
                play_mock.assert_called_once()
                args, _ = play_mock.call_args
                self.assertEqual(args[0], str(wav))

                player.stop()
                self.assertEqual(play_mock.call_count, 2)

            with (
                mock.patch("src.core.audio.QCoreApplication.instance", return_value=None),
                mock.patch("src.core.audio.winsound.PlaySound", side_effect=RuntimeError("no audio device")),
            ):
                self.assertFalse(player.play())
                player.stop()

    def test_qt_sound_effect_used_when_qt_app_exists(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            wav = Path(tmp) / "chime.wav"
            wav.write_bytes(b"RIFF")
            fake_parent = object()
            fake_effect = mock.Mock()
            player = ChimePlayer(wav, volume=0.6, parent=fake_parent)

            with (
                mock.patch("src.core.audio.QCoreApplication.instance", return_value=object()),
                mock.patch("src.core.audio.QSoundEffect", return_value=fake_effect) as qse_cls,
            ):
                self.assertTrue(player.play())
                qse_cls.assert_called_once_with(fake_parent)
                fake_effect.setSource.assert_called_once()
                source_url = fake_effect.setSource.call_args[0][0]
                self.assertEqual(Path(source_url.toLocalFile()), wav.resolve())
                fake_effect.setVolume.assert_called_once_with(0.6)
                fake_effect.play.assert_called_once_with()

                player.stop()
                fake_effect.stop.assert_called_once_with()

    def test_qt_failure_falls_back_to_winsound_and_never_raises(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            wav = Path(tmp) / "chime.wav"
            wav.write_bytes(b"RIFF")
            player = ChimePlayer(wav, volume=0.45)

            with (
                mock.patch("src.core.audio.QCoreApplication.instance", return_value=object()),
                mock.patch("src.core.audio.QSoundEffect", side_effect=RuntimeError("qt audio broken")),
                mock.patch("src.core.audio.winsound.PlaySound", side_effect=OSError("winsound broken")),
            ):
                self.assertFalse(player.play())

    def test_winsound_fallback_when_qt_multimedia_absent(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            wav = Path(tmp) / "chime.wav"
            wav.write_bytes(b"RIFF")
            player = ChimePlayer(wav, volume=0.45)

            with (
                mock.patch("src.core.audio.QSoundEffect", None),
                mock.patch("src.core.audio.QCoreApplication.instance", return_value=object()),
                mock.patch("src.core.audio.winsound.PlaySound") as play_mock,
            ):
                self.assertTrue(player.play())
                play_mock.assert_called_once()
                self.assertEqual(play_mock.call_args[0][0], str(wav))
                player.stop()
                self.assertEqual(play_mock.call_count, 2)


if __name__ == "__main__":
    unittest.main()
