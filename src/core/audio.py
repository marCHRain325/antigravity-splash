from __future__ import annotations

import math
from pathlib import Path
from typing import Any

from PyQt5.QtCore import QCoreApplication, QUrl

try:
    from PyQt5.QtMultimedia import QSoundEffect
except ImportError:  # pragma: no cover - optional QtMultimedia fallback
    QSoundEffect = None  # type: ignore[assignment,misc]

try:
    import winsound
except ImportError:  # pragma: no cover - non-Windows fallback
    winsound = None  # type: ignore[assignment]


def _clamp_volume(volume: float) -> float:
    if isinstance(volume, bool):
        return 0.45
    try:
        parsed = float(volume)
    except (TypeError, ValueError):
        return 0.45
    if not math.isfinite(parsed):
        return 0.0
    return max(0.0, min(1.0, parsed))


class ChimePlayer:
    """Non-blocking startup chime player using QSoundEffect with winsound fallback."""

    def __init__(
        self,
        wav_path: Path | None,
        volume: float = 0.45,
        parent: Any | None = None,
    ) -> None:
        self.wav_path: Path | None = Path(wav_path) if wav_path is not None else None
        self.volume: float = _clamp_volume(volume)
        self._parent = parent
        self._effect: Any | None = None
        self._used_winsound: bool = False

    def play(self) -> bool:
        """Play the chime asynchronously, silently returning False on missing file or error."""
        if self.wav_path is None or self.volume <= 0.0 or not self.wav_path.is_file():
            return False

        if QSoundEffect is not None and QCoreApplication.instance() is not None:
            try:
                effect = QSoundEffect(self._parent)
                effect.setSource(QUrl.fromLocalFile(str(self.wav_path.resolve())))
                effect.setVolume(self.volume)
                effect.play()
                self._effect = effect
                self._used_winsound = False
                return True
            except Exception:
                self._effect = None

        if winsound is not None:
            try:
                flags = winsound.SND_FILENAME | winsound.SND_ASYNC | winsound.SND_NODEFAULT
                winsound.PlaySound(str(self.wav_path), flags)
                self._used_winsound = True
                return True
            except Exception:
                self._used_winsound = False
                return False

        return False

    def stop(self) -> None:
        """Safely stop active chime playback if running."""
        if self._effect is not None:
            try:
                self._effect.stop()
            except Exception:
                pass

        if self._used_winsound and winsound is not None:
            try:
                winsound.PlaySound(None, getattr(winsound, "SND_PURGE", 0))
            except Exception:
                pass
            finally:
                self._used_winsound = False
