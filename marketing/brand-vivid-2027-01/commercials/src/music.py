#!/usr/bin/env python3
"""Self-synthesized ambient beds. No third-party samples."""
from __future__ import annotations

import math
import wave
from pathlib import Path

import numpy as np

SR = 48000


def _env(n: int, fade: float = 1.2) -> np.ndarray:
    e = np.ones(n, dtype=np.float32)
    f = int(SR * fade)
    if f > 0:
        e[:f] = np.linspace(0, 1, f, dtype=np.float32)
        e[-f:] = np.linspace(1, 0, f, dtype=np.float32)
    return e


def synth_bed(duration: float, root: float, seed: int) -> np.ndarray:
    n = int(SR * duration)
    t = np.arange(n, dtype=np.float32) / SR
    rng = np.random.default_rng(seed)
    # low drones
    drone = 0.18 * np.sin(2 * math.pi * root * t)
    drone += 0.10 * np.sin(2 * math.pi * (root * 1.5) * t + 0.4)
    drone += 0.06 * np.sin(2 * math.pi * (root * 2.01) * t)
    # slow amplitude pulse
    pulse = 0.72 + 0.28 * np.sin(2 * math.pi * 0.07 * t + seed)
    # filtered noise
    noise = rng.normal(0, 1, n).astype(np.float32)
    # simple moving average lowpass
    k = 48
    kernel = np.ones(k, dtype=np.float32) / k
    noise = np.convolve(noise, kernel, mode="same") * 0.035
    # sparse high shimmer
    shimmer = 0.015 * np.sin(2 * math.pi * (root * 8) * t) * (0.5 + 0.5 * np.sin(2 * math.pi * 0.11 * t))
    mono = (drone * pulse + noise + shimmer).astype(np.float32)
    mono *= _env(n, 1.4)
    peak = np.max(np.abs(mono)) or 1.0
    mono = mono / peak * 0.18  # quiet bed, about -15 dBFS
    # slight stereo width
    delay = int(0.012 * SR)
    right = np.concatenate([np.zeros(delay, dtype=np.float32), mono[:-delay]])
    left = mono
    stereo = np.stack([left, right * 0.96], axis=1)
    return stereo


def write_wav(path: Path, stereo: np.ndarray) -> None:
    pcm = np.clip(stereo, -1, 1)
    pcm = (pcm * 32767.0).astype(np.int16)
    path.parent.mkdir(parents=True, exist_ok=True)
    with wave.open(str(path), "wb") as wf:
        wf.setnchannels(2)
        wf.setsampwidth(2)
        wf.setframerate(SR)
        wf.writeframes(pcm.tobytes())


ROOTS = {
    "01": 55.00,
    "02": 49.00,
    "03": 61.74,
    "04": 46.25,
    "05": 51.91,
    "06": 58.27,
    "07": 41.20,
    "08": 55.00,
    "09": 43.65,
}
