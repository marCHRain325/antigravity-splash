"""Synthesize a soft, dreamy ascending crystal-harp major9 chime WAV."""

from __future__ import annotations

import math
import struct
import wave
from pathlib import Path

SAMPLE_RATE = 44100
DURATION_SEC = 1.35
PEAK_LEVEL = 0.78

# Cmaj9 ascending crystal-harp voicing + gentle high sparkle
NOTES: tuple[tuple[float, float, float, float], ...] = (
    # (freq_hz, onset_sec, amplitude, decay_rate)
    (523.25, 0.000, 0.34, 3.2),   # C5
    (659.25, 0.085, 0.30, 3.4),   # E5
    (783.99, 0.175, 0.28, 3.6),   # G5
    (987.77, 0.270, 0.26, 3.8),   # B5
    (1174.66, 0.370, 0.25, 4.0),  # D6
    (1567.98, 0.475, 0.13, 4.6),  # G6 shimmer
)


def _raised_cosine_attack(t_local: float, attack_sec: float = 0.014) -> float:
    if t_local <= 0.0:
        return 0.0
    if t_local >= attack_sec:
        return 1.0
    return 0.5 * (1.0 - math.cos(math.pi * (t_local / attack_sec)))


def synthesize_chime(
    sample_rate: int = SAMPLE_RATE,
    duration_sec: float = DURATION_SEC,
) -> list[int]:
    total_frames = int(round(sample_rate * duration_sec))
    buffer = [0.0] * total_frames
    tail_fade_sec = 0.055

    for idx in range(total_frames):
        t = idx / sample_rate
        sample = 0.0
        for freq, onset, amp, decay in NOTES:
            if t < onset:
                continue
            dt = t - onset
            attack = _raised_cosine_attack(dt)
            env_fund = attack * math.exp(-decay * dt)
            env_oct = attack * math.exp(-(decay * 1.55) * dt)
            env_tri = attack * math.exp(-(decay * 2.2) * dt)

            tone = (
                math.sin(2.0 * math.pi * freq * dt) * env_fund
                + 0.18 * math.sin(2.0 * math.pi * (2.0 * freq) * dt) * env_oct
                + 0.045 * math.sin(2.0 * math.pi * (3.0 * freq) * dt) * env_tri
            )
            sample += amp * tone

        # Smooth cosine tail fade-out so the final sample settles cleanly to zero
        remaining = duration_sec - t
        if remaining < tail_fade_sec:
            fade = 0.5 * (1.0 - math.cos(math.pi * max(0.0, remaining) / tail_fade_sec))
            sample *= fade

        buffer[idx] = sample

    peak = max((abs(s) for s in buffer), default=1.0)
    scale = (32767.0 * PEAK_LEVEL) / peak if peak > 0.0 else 0.0
    return [max(-32767, min(32767, int(round(s * scale)))) for s in buffer]


def write_wav(output_path: Path, samples: list[int], sample_rate: int = SAMPLE_RATE) -> None:
    output_path.parent.mkdir(parents=True, exist_ok=True)
    raw_bytes = struct.pack(f"<{len(samples)}h", *samples)
    with wave.open(str(output_path), "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(sample_rate)
        wf.writeframes(raw_bytes)


def main() -> None:
    repo_root = Path(__file__).resolve().parent.parent
    out_path = repo_root / "assets" / "audio" / "starlight-chime.wav"
    samples = synthesize_chime()
    write_wav(out_path, samples)
    peak_val = max(abs(s) for s in samples)
    print(
        f"Generated {out_path} "
        f"({len(samples)} frames, {DURATION_SEC:.2f}s @ {SAMPLE_RATE} Hz, "
        f"16-bit mono, peak={peak_val}/32767)"
    )


if __name__ == "__main__":
    main()
