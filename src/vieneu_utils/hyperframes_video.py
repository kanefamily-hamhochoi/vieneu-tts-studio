"""
HyperFrames HTML-to-MP4 Video Generator for VieNeu-TTS Studio.

Turns `(voice_wav_path, srt_path)` + visual/music settings into an editable
HyperFrames composition project (strictly compliant with the HyperFrames
composition & caption contract) and renders deterministic TikTok (9:16) or
YouTube (16:9) `.mp4` videos via the HyperFrames CLI + FFmpeg.
"""
from __future__ import annotations

import ctypes
import html
import json
import math
import os
import queue
import re
import shlex
import shutil
import subprocess
import tempfile
import threading
import time
import uuid
from dataclasses import dataclass
from pathlib import Path
from typing import Callable, Generator, List, Optional, Tuple

import numpy as np
import soundfile as sf


# Labels are kept short so they fit Gradio dropdowns at phone/tablet widths;
# the longer explanation lives in each dropdown's `info=` text.
ASPECT_PRESETS = {
    "📱 TikTok / Shorts 9:16": (1080, 1920, "portrait"),
    "📺 YouTube 16:9": (1920, 1080, "landscape"),
    "🟦 Vuông 1:1": (1080, 1080, "square"),
}

VISUAL_THEMES = {
    "🌙 Đêm trăng & Đom đóm": "moonlight",
    "🕯️ Ánh nến vàng ấm": "candlelight",
    "🌧️ Mưa đêm tĩnh lặng": "night_rain",
    "🌅 Bình minh an yên": "dawn_glow",
    "🖼️ Ảnh / Video nền của bạn": "custom_media",
}

CAPTION_STYLES = {
    "✨ Thẻ mờ chữ trắng": "card_warm",
    "🌟 Chữ vàng nổi bật": "amber_glow",
    "🧘 Serif thanh lịch": "serif_calm",
}

BGM_PRESETS = {
    "🎹 Nhạc Thiền 432Hz (tự tạo)": "synth_meditation",
    "🌧️ Mưa đêm + Chuông gió (tự tạo)": "synth_rain",
    "📂 File nhạc của bạn": "custom_bgm",
    "🔇 Không nhạc nền": "none",
}

RENDER_QUALITIES = {
    "⚡ Nhanh · Draft 24fps": ("draft", 24),
    "✨ Chuẩn đăng · 30fps": ("looks", 30),
    "💎 Tối đa · Master 30fps": ("delivery", 30),
}

PREVIEW_SECONDS = 5.0

# Render-time model: seconds ≈ overhead + video_seconds × factor. Defaults were measured on a
# Windows ARM64 laptop (draft: 8.4s video → 29–33s, 9.8s → 50s); `record_render_speed` refines
# them with an exponential moving average after every successful render in this process.
_RENDER_OVERHEAD_SEC = 12.0
_RENDER_FACTORS = {"draft": 3.8, "looks": 5.5, "delivery": 7.0}


def estimate_render_seconds(video_seconds: float, quality_flag: str) -> int:
    """Rough wall-clock estimate for rendering `video_seconds` of video at `quality_flag`."""
    factor = _RENDER_FACTORS.get(quality_flag, _RENDER_FACTORS["looks"])
    return int(round(_RENDER_OVERHEAD_SEC + max(0.0, video_seconds) * factor))


def record_render_speed(video_seconds: float, quality_flag: str, render_seconds: float) -> None:
    """Fold a measured render time into the estimate for this quality (EMA, alpha 0.5)."""
    if video_seconds <= 0.5 or render_seconds <= 0 or quality_flag not in _RENDER_FACTORS:
        return
    measured = max(0.5, (render_seconds - _RENDER_OVERHEAD_SEC) / video_seconds)
    _RENDER_FACTORS[quality_flag] = round(0.5 * _RENDER_FACTORS[quality_flag] + 0.5 * measured, 3)


def format_eta(seconds: float) -> str:
    seconds = int(max(0, seconds))
    return f"{seconds // 60} phút {seconds % 60:02d}s" if seconds >= 60 else f"{seconds}s"


DEFAULT_STALL_TIMEOUT_SEC = 180.0


def _get_ram_info_mb() -> Tuple[Optional[float], Optional[float]]:
    """Return `(total_ram_mb, avail_ram_mb)` on Windows/Linux, or `(None, None)` if unavailable."""
    try:
        if os.name == "nt":
            class _MEMORYSTATUSEX(ctypes.Structure):
                _fields_ = [
                    ("dwLength", ctypes.c_ulong),
                    ("dwMemoryLoad", ctypes.c_ulong),
                    ("ullTotalPhys", ctypes.c_ulonglong),
                    ("ullAvailPhys", ctypes.c_ulonglong),
                    ("ullTotalPageFile", ctypes.c_ulonglong),
                    ("ullAvailPageFile", ctypes.c_ulonglong),
                    ("ullTotalVirtual", ctypes.c_ulonglong),
                    ("ullAvailVirtual", ctypes.c_ulonglong),
                    ("sullAvailExtendedVirtual", ctypes.c_ulonglong),
                ]

            stat = _MEMORYSTATUSEX()
            stat.dwLength = ctypes.sizeof(_MEMORYSTATUSEX)
            if ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(stat)):
                return stat.ullTotalPhys / (1024 * 1024), stat.ullAvailPhys / (1024 * 1024)
        elif os.path.isfile("/proc/meminfo"):
            total_kb = avail_kb = None
            with open("/proc/meminfo", "r", encoding="utf-8", errors="ignore") as f:
                for ln in f:
                    if ln.startswith("MemTotal:"):
                        total_kb = float(ln.split()[1])
                    elif ln.startswith("MemAvailable:"):
                        avail_kb = float(ln.split()[1])
            if total_kb is not None:
                return total_kb / 1024.0, (avail_kb / 1024.0 if avail_kb is not None else None)
    except Exception:
        pass
    return None, None


def resolve_hyperframes_workers(
    cpu_count: Optional[int] = None,
    total_ram_mb: Optional[float] = None,
    avail_ram_mb: Optional[float] = None,
) -> str:
    """
    Pick optimal parallel Chrome workers for `hyperframes render`:
    - Honours `HYPERFRAMES_WORKERS` if set (`"auto"` or positive integer).
    - Scales up to `cores // 2` (e.g. 4 workers on 8-core laptops, max 6) while
      throttling down automatically when free RAM is low (~280 MB per headless Chrome).
    """
    env_val = os.environ.get("HYPERFRAMES_WORKERS", "").strip()
    if env_val:
        if env_val.lower() == "auto":
            return "auto"
        try:
            return str(max(1, min(12, int(env_val))))
        except ValueError:
            pass

    cores = cpu_count if cpu_count is not None else (os.cpu_count() or 2)
    cpu_cap = 1 if cores <= 2 else min(6, max(2, cores // 2))

    if total_ram_mb is None and avail_ram_mb is None:
        total_ram_mb, avail_ram_mb = _get_ram_info_mb()

    if total_ram_mb is not None and total_ram_mb <= 2500:
        return "1"

    if avail_ram_mb is not None:
        ram_cap = max(1, int((avail_ram_mb - 500.0) // 280.0))
        return str(max(1, min(cpu_cap, ram_cap)))

    return str(cpu_cap)


def compute_render_timeouts(
    total_dur: float,
    fps: int = 30,
    quality_flag: str = "looks",
) -> Tuple[float, float]:
    """
    Return `(stall_timeout_sec, max_wall_timeout_sec)`:
    - `stall_timeout_sec` (default 180s = 3 min): render is only aborted early if progress
      stops advancing completely for this long (never cuts off active long-video renders).
    - `max_wall_timeout_sec`: generous safety ceiling (>= 30 min or 4× estimated render time).
    """
    stall_raw = os.environ.get("HYPERFRAMES_STALL_TIMEOUT_SEC", "").strip()
    try:
        stall_sec = max(0.1, float(stall_raw)) if stall_raw else DEFAULT_STALL_TIMEOUT_SEC
    except ValueError:
        stall_sec = DEFAULT_STALL_TIMEOUT_SEC

    est = estimate_render_seconds(total_dur, quality_flag)
    default_wall = max(1800.0, est * 4.0, 600.0 + 18.0 * max(0.0, total_dur) * (max(1, fps) / 24.0))
    wall_raw = os.environ.get("HYPERFRAMES_MAX_TIMEOUT_SEC", "").strip()
    try:
        wall_sec = max(stall_sec, float(wall_raw)) if wall_raw else default_wall
    except ValueError:
        wall_sec = default_wall

    return stall_sec, wall_sec


@dataclass
class SrtCue:
    index: int
    start: float
    end: float
    text: str


_RE_SRT_TIME = re.compile(
    r"(\d{1,2}):(\d{2}):(\d{2})[,.](\d{1,3})\s*-->\s*(\d{1,2}):(\d{2}):(\d{2})[,.](\d{1,3})"
)


def _to_sec(h: str, m: str, s: str, ms: str) -> float:
    return int(h) * 3600 + int(m) * 60 + int(s) + int(ms.ljust(3, "0")[:3]) / 1000.0


def parse_srt_file(srt_path: str) -> List[SrtCue]:
    """Parse a standard UTF-8 `.srt` subtitle file into timed `SrtCue` entries."""
    if not srt_path or not os.path.exists(srt_path):
        return []
    raw = Path(srt_path).read_text(encoding="utf-8", errors="replace").strip()
    if not raw:
        return []

    blocks = re.split(r"\r?\n\s*\r?\n", raw)
    cues: List[SrtCue] = []
    for b_idx, block in enumerate(blocks, start=1):
        lines = [ln.strip() for ln in block.splitlines() if ln.strip()]
        if not lines:
            continue
        time_line_idx = -1
        m = None
        for i, ln in enumerate(lines):
            m = _RE_SRT_TIME.search(ln)
            if m:
                time_line_idx = i
                break
        if m is None:
            continue
        start_s = _to_sec(m.group(1), m.group(2), m.group(3), m.group(4))
        end_s = _to_sec(m.group(5), m.group(6), m.group(7), m.group(8))
        text_lines = lines[time_line_idx + 1 :]
        text = " ".join(text_lines).strip()
        if text and end_s > start_s:
            cues.append(SrtCue(index=len(cues) + 1, start=start_s, end=end_s, text=text))
    return cues


# ---------------------------------------------------------------------------
# Environment & CLI Discovery (Node + HyperFrames + FFmpeg)
# ---------------------------------------------------------------------------

def build_hyperframes_env() -> dict:
    """Return an OS environment dict with FFmpeg/FFprobe and Node guaranteed on PATH."""
    env = os.environ.copy()
    extra_dirs: List[str] = []

    if shutil.which("ffmpeg") is None:
        # Search WinGet packages on Windows
        local_appdata = os.environ.get("LOCALAPPDATA", "")
        winget_dir = os.path.join(local_appdata, "Microsoft", "WinGet", "Packages")
        if os.path.isdir(winget_dir):
            for root, _dirs, files in os.walk(winget_dir):
                if "ffmpeg.exe" in [f.lower() for f in files]:
                    extra_dirs.append(root)
                    break
        for candidate in (r"C:\ffmpeg\bin", r"C:\Program Files\ffmpeg\bin"):
            if os.path.isfile(os.path.join(candidate, "ffmpeg.exe")):
                extra_dirs.append(candidate)

    if extra_dirs:
        env["PATH"] = os.pathsep.join(extra_dirs + [env.get("PATH", "")])
    return env


def resolve_hyperframes_cmd() -> List[str]:
    """
    Resolve the HyperFrames CLI command. Order:
    `$HYPERFRAMES_CMD` override -> `hyperframes` on PATH -> local skill launcher -> `npx hyperframes`.
    """
    override = os.environ.get("HYPERFRAMES_CMD", "").strip()
    if override:
        return shlex.split(override, posix=(os.name != "nt"))

    hf_bin = shutil.which("hyperframes")
    if hf_bin:
        return [hf_bin]

    skill_launcher = os.path.join(
        os.path.expanduser("~"), ".gemini", "config", "skills", "hyperframes", "scripts", "plugin-cli.mjs"
    )
    node_bin = shutil.which("node") or "node"
    if os.path.isfile(skill_launcher):
        return [node_bin, skill_launcher]

    npx_bin = shutil.which("npx") or "npx"
    return [npx_bin, "hyperframes"]


def check_hyperframes_ready() -> Tuple[bool, str]:
    """Cheap preflight: verify Node, FFmpeg and a HyperFrames launcher are reachable."""
    env = build_hyperframes_env()
    path = env.get("PATH", "")
    missing: List[str] = []
    if shutil.which("node", path=path) is None:
        missing.append("Node.js")
    if shutil.which("ffmpeg", path=path) is None:
        missing.append("FFmpeg")
    cmd = resolve_hyperframes_cmd()
    # The `npx hyperframes` fallback would download the CLI on every render (and fails
    # offline), so only an installed launcher counts as ready.
    is_npx_fallback = len(cmd) >= 2 and cmd[1] == "hyperframes" and "npx" in os.path.basename(cmd[0]).lower()
    if is_npx_fallback or not (os.path.isfile(cmd[0]) or shutil.which(cmd[0], path=path)):
        missing.append("HyperFrames CLI")
    browser_path = os.environ.get("HYPERFRAMES_BROWSER_PATH", "").strip()
    if browser_path and not os.path.isfile(browser_path):
        missing.append(f"Chrome/Chromium ({browser_path})")
    if missing:
        return False, (
            "⚠️ Máy chủ thiếu " + ", ".join(missing) + " nên chưa thể xuất Video MP4. "
            "Cài Node.js + `npm i -g hyperframes` + FFmpeg rồi khởi động lại Studio."
        )
    return True, "🟢 HyperFrames sẵn sàng (Node.js · FFmpeg · CLI)."


def _kill_process_tree(proc: subprocess.Popen) -> None:
    """Terminate a render process and its headless-Chrome children."""
    if proc.poll() is not None:
        return
    try:
        if os.name == "nt":
            subprocess.run(["taskkill", "/T", "/F", "/PID", str(proc.pid)], capture_output=True, timeout=10)
        else:
            proc.terminate()
        proc.wait(timeout=5)
    except Exception:
        try:
            proc.kill()
        except Exception:
            pass


# ---------------------------------------------------------------------------
# Procedural Royalty-Free Ambient BGM Synthesizer (Pure NumPy, Zero Copyright!)
# ---------------------------------------------------------------------------

def _osc(freq_hz: float, t_f64: np.ndarray, phase: float = 0.0) -> np.ndarray:
    """SIMD-friendly phase-wrapped sine oscillator (avoids slow scalar fmod & ARM64 float32 NaN)."""
    x = freq_hz * t_f64 + (phase * (0.5 / math.pi))
    x -= np.floor(x)
    return np.sin((2.0 * math.pi * x).astype(np.float32))


def _tile_seamless(tile: np.ndarray, total_samples: int) -> np.ndarray:
    """Repeat a periodic `tile` buffer to `total_samples` in O(N) memcpy speed."""
    if len(tile) >= total_samples:
        return tile[:total_samples].copy()
    reps = (total_samples + len(tile) - 1) // len(tile)
    return np.tile(tile, reps)[:total_samples]


def synthesize_ambient_bgm(duration_sec: float, mode: str = "synth_meditation", sr: int = 44100) -> Tuple[np.ndarray, int]:
    """
    Generate a soothing, 100% copyright-free ambient soundtrack in pure NumPy.
    Uses a 20-second exact-harmonic seamless loop tile so synthesizing even a
    10-minute video takes < 0.2s (instead of ~130s) with zero NaN and zero loop seam.
    """
    dur = max(3.0, float(duration_sec))
    n = int(round(dur * sr))
    loop_sec = 20.0
    tile_dur = min(dur, loop_sec)
    tile_n = int(round(tile_dur * sr))
    t64 = np.linspace(0.0, tile_dur, tile_n, endpoint=False, dtype=np.float64)
    rng = np.random.default_rng(42)

    def _qfreq(f: float) -> float:
        # Quantize to exact integer harmonic of `loop_sec` when tiling so endpoints match in phase & slope
        if dur <= loop_sec:
            return f
        return max(1.0, round(f * loop_sec)) / loop_sec

    if mode == "synth_rain":
        # Circularly seamless filtered rain noise + soft warm harmonic bed
        kernel_len = 32
        white = rng.standard_normal(tile_n + kernel_len).astype(np.float32) * 0.14
        # Wrap head/tail of white noise so convolution is circularly continuous across tile boundary
        white[-kernel_len:] = white[:kernel_len]
        kernel = np.hanning(kernel_len).astype(np.float32)
        kernel /= np.sum(kernel)
        rain_tile = np.convolve(white, kernel, mode="valid")[:tile_n]
        lfo_r = 1.0 / loop_sec if dur > loop_sec else 0.09  # 1 cycle per 20s = 0.05 Hz
        rain_tile *= (0.78 + 0.22 * _osc(lfo_r, t64))
        pad_tile = (
            0.09 * _osc(_qfreq(256.87), t64)
            + 0.06 * _osc(_qfreq(384.87), t64)
            + 0.04 * _osc(_qfreq(576.65), t64) * (0.5 + 0.5 * _osc(lfo_r, t64))
        ).astype(np.float32)
        mix = _tile_seamless(rain_tile + pad_tile, n)
    else:
        # Warm 432Hz Meditation Pad: F3, C4, G4, A4, E5 with exact-period breathing LFOs
        voices = [
            (171.44, 0.24, 0.05, 0.0),
            (256.87, 0.20, 0.10, 1.1),
            (384.87, 0.14, 0.05, 2.3),
            (432.00, 0.11, 0.10, 0.7),
            (647.27, 0.05, 0.05, 1.9),
        ]
        detune = (1.0 / loop_sec) * 7.0 if dur > loop_sec else 0.35  # 0.35 Hz exact harmonic of 20s!
        tile_mix = np.zeros(tile_n, dtype=np.float32)
        for freq, amp, lfo_hz, phase in voices:
            qf = _qfreq(freq)
            qlfo = (max(1, round(lfo_hz * loop_sec)) / loop_sec) if dur > loop_sec else lfo_hz
            lfo = 0.62 + 0.38 * _osc(qlfo, t64, phase)
            tone = 0.5 * _osc(qf, t64) + 0.5 * _osc(qf + detune, t64, 0.4)
            tile_mix += (amp * lfo * tone).astype(np.float32)
        mix = _tile_seamless(tile_mix, n)

    # Smooth 2s fade-in and 3s fade-out
    fade_in = min(int(2.0 * sr), n // 3)
    fade_out = min(int(3.0 * sr), n // 3)
    if fade_in > 1:
        mix[:fade_in] *= np.linspace(0.0, 1.0, fade_in, dtype=np.float32)
    if fade_out > 1:
        mix[-fade_out:] *= np.linspace(1.0, 0.0, fade_out, dtype=np.float32)

    peak = float(np.max(np.abs(mix)))
    if peak > 1e-6:
        mix *= (0.75 / peak)
    return mix, sr


# ---------------------------------------------------------------------------
# HyperFrames HTML Scene Builders (100% Contract-Compliant & Deterministic)
# ---------------------------------------------------------------------------

def _build_background_scene_html(
    width: int,
    height: int,
    total_dur: float,
    theme_key: str,
    title_text: str,
    subtitle_badge: str,
    custom_media_rel: Optional[str],
    custom_is_video: bool,
) -> str:
    """Build `compositions/scene-bg.html` wrapped in `<template>` with `#root` styling."""
    is_portrait = height > width
    title_top = 240 if is_portrait else 110
    title_size = 44 if is_portrait else 42
    badge_size = 22 if is_portrait else 20
    safe_pad = 115 if is_portrait else 200

    palettes = {
        "moonlight": ("#060919", "#111b3a", "#1e1b4b", "#fde68a", "#93c5fd"),
        "candlelight": ("#140a05", "#2c1408", "#451a03", "#fcd34d", "#fdba74"),
        "night_rain": ("#07101c", "#0f2338", "#1e3a5f", "#bae6fd", "#7dd3fc"),
        "dawn_glow": ("#180c1e", "#3b1838", "#6b2747", "#fecdd3", "#fde68a"),
        "custom_media": ("#080c16", "#111827", "#1e293b", "#f8fafc", "#cbd5e1"),
    }
    c1, c2, c3, accent1, accent2 = palettes.get(theme_key, palettes["moonlight"])

    # Deterministic decorative particles (pre-computed in Python so zero Math.random in JS!)
    rng = np.random.default_rng(108)
    particles_html: List[str] = []
    particles_js: List[str] = []
    n_particles = 22 if theme_key != "night_rain" else 28

    for p_i in range(n_particles):
        px = round(float(rng.uniform(6.0, 94.0)), 2)
        py = round(float(rng.uniform(8.0, 88.0)), 2)
        size = int(rng.integers(5, 14))
        opacity_peak = round(float(rng.uniform(0.28, 0.78)), 2)
        drift_y = round(float(rng.uniform(-90.0, -28.0)), 1)
        drift_x = round(float(rng.uniform(-35.0, 35.0)), 1)

        if theme_key == "night_rain":
            # Soft rain streak
            particles_html.append(
                f'<div id="bg-pt-{p_i}" data-layout-ignore="true" style="'
                f"position:absolute; left:{px}%; top:{py}%; width:2px; height:{size * 5}px; "
                f"background:linear-gradient(180deg, transparent, {accent1}); opacity:0.22; border-radius:2px;"
                f'"></div>'
            )
            cycle = round(float(rng.uniform(1.8, 3.2)), 2)
            n_cycles = max(1, int(total_dur / cycle))
            for cyc in range(n_cycles):
                t0 = round(cyc * cycle, 2)
                dur_c = min(cycle, max(0.2, total_dur - t0))
                particles_js.append(
                    f'tl.fromTo("#bg-pt-{p_i}", {{ y: -120, x: 0, opacity: 0.08 }}, '
                    f'{{ y: 260, x: -28, opacity: {opacity_peak}, duration: {dur_c:.2f}, ease: "none" }}, {t0});'
                )
        else:
            # Soft glowing firefly / light orb
            particles_html.append(
                f'<div id="bg-pt-{p_i}" data-layout-ignore="true" style="'
                f"position:absolute; left:{px}%; top:{py}%; width:{size}px; height:{size}px; "
                f"border-radius:50%; background:{accent1}; box-shadow:0 0 {size * 2}px {accent1}; opacity:0.25;"
                f'"></div>'
            )
            seg_dur = round(max(3.5, total_dur / 3.0), 2)
            particles_js.append(
                f'tl.fromTo("#bg-pt-{p_i}", {{ x: 0, y: 0, opacity: 0.15, scale: 0.85 }}, '
                f'{{ x: {drift_x}, y: {drift_y}, opacity: {opacity_peak}, scale: 1.25, duration: {seg_dur}, ease: "sine.inOut" }}, 0);'
            )
            if total_dur > seg_dur:
                particles_js.append(
                    f'tl.to("#bg-pt-{p_i}", {{ x: {-drift_x * 0.6:.1f}, y: {drift_y * 1.6:.1f}, opacity: 0.22, scale: 0.9, duration: {max(0.5, total_dur - seg_dur):.2f}, ease: "sine.inOut" }}, {seg_dur});'
                )

    media_layer_html = ""
    media_layer_js = ""
    if theme_key == "custom_media" and custom_media_rel:
        if custom_is_video:
            media_layer_html = (
                f'<video id="bg-user-vid" class="clip" src="{html.escape(custom_media_rel)}" '
                f'data-start="0" data-duration="{total_dur:.3f}" data-track-index="0" muted playsinline '
                f'style="position:absolute; left:0; top:0; width:{width}px; height:{height}px; object-fit:cover; z-index:1;"></video>'
            )
        else:
            media_layer_html = (
                f'<div id="bg-user-img-wrap" data-layout-allow-overflow="true" '
                f'style="position:absolute; inset:0; overflow:hidden; z-index:1;">'
                f'<img id="bg-user-img" src="{html.escape(custom_media_rel)}" alt="" '
                f'style="width:100%; height:100%; object-fit:cover;" />'
                f'</div>'
            )
            media_layer_js = (
                f'tl.fromTo("#bg-user-img", {{ scale: 1.0 }}, {{ scale: 1.09, duration: {total_dur:.2f}, ease: "sine.inOut" }}, 0);'
            )

    orb_html = (
        f'<div id="bg-aura-1" data-layout-ignore="true" style="'
        f"position:absolute; left:50%; top:{'30%' if is_portrait else '38%'}; width:{int(width * 0.68)}px; height:{int(width * 0.68)}px; "
        f"margin-left:-{int(width * 0.34)}px; margin-top:-{int(width * 0.34)}px; border-radius:50%; "
        f"background:radial-gradient(circle, {accent1}29 0%, {accent2}12 42%, transparent 72%); z-index:2;"
        f'"></div>'
    )

    header_block = ""
    header_js = ""
    clean_title = (title_text or "").strip()
    clean_badge = (subtitle_badge or "").strip()
    if clean_title or clean_badge:
        badge_el = (
            f'<div id="bg-badge" style="display:inline-block; padding:8px 22px; border-radius:999px; '
            f'background:rgba(255,255,255,0.10); border:1px solid rgba(255,255,255,0.22); '
            f'color:{accent1}; font-family:\'Nunito\', sans-serif; font-size:{badge_size}px; font-weight:700; '
            f'letter-spacing:0.06em; text-transform:uppercase; margin-bottom:16px;">{html.escape(clean_badge)}</div>'
            if clean_badge else ""
        )
        title_el = (
            f'<div id="bg-heading" style="color:#f8fafc; font-family:\'Playfair Display\', serif; '
            f'font-size:{title_size}px; font-weight:700; line-height:1.28; '
            f'text-shadow:0 4px 24px rgba(0,0,0,0.65);">{html.escape(clean_title)}</div>'
            if clean_title else ""
        )
        header_block = (
            f'<div id="bg-header-clip" class="clip" data-start="0.15" data-duration="{max(0.5, total_dur - 0.25):.3f}" '
            f'style="position:absolute; left:{safe_pad}px; right:{safe_pad}px; top:{title_top}px; text-align:center; z-index:5;">'
            f'<div id="bg-header-inner">{badge_el}{title_el}</div>'
            f'</div>'
        )
        header_js = (
            f'tl.fromTo("#bg-header-inner", {{ opacity: 0, y: -18 }}, {{ opacity: 1, y: 0, duration: 0.9, ease: "power2.out" }}, 0.15);\n'
            f'tl.to("#bg-header-inner", {{ opacity: 0, duration: 0.8, ease: "power2.in" }}, {max(1.2, total_dur - 1.2):.2f});'
        )

    # Progress bar along safe bottom area
    prog_bottom = 610 if is_portrait else 44
    progress_html = (
        f'<div id="bg-prog-track" data-layout-ignore="true" style="'
        f'position:absolute; left:{safe_pad}px; right:{safe_pad}px; bottom:{prog_bottom}px; height:4px; '
        f'background:rgba(255,255,255,0.14); border-radius:4px; overflow:hidden; z-index:5;">'
        f'<div id="bg-prog-fill" style="width:100%; height:100%; background:linear-gradient(90deg, {accent2}, {accent1}); transform-origin:left center;"></div>'
        f'</div>'
    )

    # Breathing aura cycles every ~7 seconds (matching calm breathing pace!)
    breath_js_lines: List[str] = []
    breath_period = 7.0
    n_breaths = max(1, int(math.ceil(total_dur / breath_period)))
    for b_i in range(n_breaths):
        bt0 = round(b_i * breath_period, 2)
        half = round(min(3.5, max(0.3, (total_dur - bt0) * 0.5)), 2)
        if bt0 + half <= total_dur:
            breath_js_lines.append(
                f'tl.fromTo("#bg-aura-1", {{ scale: 0.90, opacity: 0.55 }}, {{ scale: 1.16, opacity: 0.95, duration: {half}, ease: "sine.inOut" }}, {bt0});'
            )
        if bt0 + 2 * half <= total_dur + 0.05:
            breath_js_lines.append(
                f'tl.to("#bg-aura-1", {{ scale: 0.90, opacity: 0.55, duration: {half}, ease: "sine.inOut" }}, {round(bt0 + half, 2)});'
            )

    particles_markup = "\n      ".join(particles_html)
    particles_anim = "\n      ".join(particles_js)
    breath_anim = "\n      ".join(breath_js_lines)

    return f"""<template>
  <style>
    #root {{
      position: absolute;
      inset: 0;
      overflow: hidden;
    }}
  </style>
  <div id="root" data-composition-id="scene-bg" data-width="{width}" data-height="{height}">
    <div id="bg-gradient-canvas" data-layout-ignore="true" style="position:absolute; inset:0; background:radial-gradient(ellipse at 50% 28%, {c3} 0%, {c2} 48%, {c1} 100%); z-index:0;"></div>
    {media_layer_html}
    <div id="bg-scrim" data-layout-ignore="true" style="position:absolute; inset:0; background:linear-gradient(180deg, rgba(4,7,18,0.48) 0%, rgba(4,7,18,0.28) 45%, rgba(4,7,18,0.72) 100%); z-index:2;"></div>
    {orb_html}
    <div id="bg-particles" data-layout-allow-overflow="true" data-layout-ignore="true" style="position:absolute; inset:0; z-index:3;">
      {particles_markup}
    </div>
    {header_block}
    {progress_html}
  </div>
  <script>
    const tl = gsap.timeline({{ paused: true }});
    {media_layer_js}
    {breath_anim}
    {particles_anim}
    {header_js}
    tl.fromTo("#bg-prog-fill", {{ scaleX: 0 }}, {{ scaleX: 1, duration: {total_dur:.3f}, ease: "none" }}, 0);
    window.__timelines = window.__timelines || {{}};
    window.__timelines["scene-bg"] = tl;
  </script>
</template>
"""


def _build_captions_scene_html(
    width: int,
    height: int,
    total_dur: float,
    cues: List[SrtCue],
    caption_style_key: str,
    voice_offset: float = 0.4,
) -> str:
    """
    Build `compositions/captions.html` strictly adhering to HyperFrames `captions.md`:
    - Portrait 1080×1920: bottom >= 672px (we place at bottom: 685px) inside 80% safe box.
    - Landscape 1920×1080: bottom: 110px inside 80% safe box.
    - One group visible at a time, animated on inner wrapper + hard visibility flip at end.
    """
    is_portrait = height > width
    bottom_px = 685 if is_portrait else (120 if width > height else 160)
    horiz_pad = int(width * 0.11)  # safely inside 80% title-safe box
    font_px = 44 if is_portrait else 42

    if caption_style_key == "amber_glow":
        font_family = "'Montserrat', sans-serif"
        font_weight = "700"
        text_color = "#fef08a"
        box_bg = "rgba(12, 16, 30, 0.78)"
        box_border = "1px solid rgba(250, 204, 21, 0.35)"
    elif caption_style_key == "serif_calm":
        font_family = "'Playfair Display', serif"
        font_weight = "600"
        text_color = "#f8fafc"
        box_bg = "rgba(10, 14, 26, 0.68)"
        box_border = "1px solid rgba(255, 255, 255, 0.16)"
    else:
        font_family = "'Nunito', sans-serif"
        font_weight = "700"
        text_color = "#ffffff"
        box_bg = "rgba(10, 15, 28, 0.76)"
        box_border = "1px solid rgba(255, 255, 255, 0.18)"

    cue_divs: List[str] = []
    cue_js: List[str] = []
    # Cues closer than this are treated as one continuous sentence flow: the caption
    # switches instantly (hard cut) instead of fading out/in, so it never "blinks".
    hard_cut_gap = 0.30
    prev_hard_cut = False

    for idx, cue in enumerate(cues):
        c_start = round(max(0.15, cue.start + voice_offset), 3)
        c_end = round(min(total_dur - 0.08, cue.end + voice_offset), 3)
        hard_cut_next = False
        # Prevent overlap with the next cue so two groups never appear simultaneously
        if idx + 1 < len(cues):
            next_start = round(max(0.15, cues[idx + 1].start + voice_offset), 3)
            if next_start - c_end < hard_cut_gap:
                c_end = next_start
                hard_cut_next = True

        dur = round(c_end - c_start, 3)
        if dur <= 0.15:
            prev_hard_cut = False
            continue

        cid = f"cap-grp-{idx}"
        inner_id = f"cap-in-{idx}"
        escaped = html.escape(cue.text)

        cue_divs.append(
            f'<div id="{cid}" class="clip" data-start="{c_start:.3f}" data-duration="{dur:.3f}" '
            f'data-track-index="0" style="position:absolute; left:{horiz_pad}px; right:{horiz_pad}px; '
            f'bottom:{bottom_px}px; text-align:center; overflow:visible; z-index:10;">'
            f'<div id="{inner_id}" style="display:inline-block; max-width:100%; padding:18px 30px; '
            f'border-radius:20px; background:{box_bg}; border:{box_border}; '
            f'box-shadow:0 10px 30px rgba(0,0,0,0.45); color:{text_color}; '
            f'font-family:{font_family}; font-size:{font_px}px; font-weight:{font_weight}; '
            f'line-height:1.42; letter-spacing:0.01em;">{escaped}</div>'
            f'</div>'
        )

        fade_in_d = round(min(0.22, dur * 0.28), 3)
        fade_out_d = round(min(0.16, dur * 0.22), 3)
        fade_out_t = round(max(c_start + fade_in_d, c_end - fade_out_d), 3)
        js_lines: List[str] = []
        if prev_hard_cut:
            js_lines.append(f'tl.set("#{inner_id}", {{ opacity: 1, y: 0 }}, {c_start:.3f});')
        else:
            js_lines.append(
                f'tl.fromTo("#{inner_id}", {{ opacity: 0, y: 14 }}, {{ opacity: 1, y: 0, duration: {fade_in_d}, ease: "power2.out" }}, {c_start:.3f});'
            )
        if not hard_cut_next:
            js_lines.append(
                f'tl.to("#{inner_id}", {{ opacity: 0, duration: {fade_out_d}, ease: "power2.in" }}, {fade_out_t:.3f});'
            )
        js_lines.append(f'tl.set("#{inner_id}", {{ opacity: 0, visibility: "hidden" }}, {c_end:.3f});')
        cue_js.append("\n    ".join(js_lines))
        prev_hard_cut = hard_cut_next

    cues_markup = "\n    ".join(cue_divs)
    cues_anim = "\n    ".join(cue_js)
    no_tl_attr = ' data-no-timeline="true"' if not cue_js else ""
    tl_script = (
        f"""<script>
    const tl = gsap.timeline({{ paused: true }});
    {cues_anim}
    window.__timelines = window.__timelines || {{}};
    window.__timelines["captions"] = tl;
  </script>"""
        if cue_js
        else ""
    )

    return f"""<template>
  <style>
    #root {{
      position: absolute;
      inset: 0;
      overflow: visible;
    }}
  </style>
  <div id="root" data-composition-id="captions" data-width="{width}" data-height="{height}"{no_tl_attr}>
    {cues_markup}
  </div>
  {tl_script}
</template>
"""


def _build_root_index_html(
    width: int,
    height: int,
    total_dur: float,
    has_bgm: bool,
    bgm_rel: str,
    bgm_volume: float,
    voice_offset: float = 0.4,
    fps: int = 30,
) -> str:
    """Build `index.html` mounting `scene-bg`, `captions`, `voiceover`, and optional `bgm`."""
    bgm_tag = (
        f'<audio id="bgm" class="clip" src="{html.escape(bgm_rel)}" '
        f'data-start="0" data-duration="{total_dur:.3f}" data-volume="{bgm_volume:.3f}" '
        f'data-fade-in="1.5" data-fade-out="2.5" data-track-index="3"></audio>'
        if has_bgm
        else ""
    )

    return f"""<!doctype html>
<html lang="vi">
  <head>
    <meta charset="UTF-8" />
    <meta name="viewport" content="width={width}, height={height}" />
    <script src="https://cdn.jsdelivr.net/npm/gsap@3.15.0/dist/gsap.min.js"></script>
    <link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Montserrat:wght@600;700&family=Nunito:wght@600;700&family=Playfair+Display:wght@600;700&display=swap" />
    <style>
      * {{
        margin: 0;
        padding: 0;
        box-sizing: border-box;
      }}
      html,
      body {{
        margin: 0;
        width: {width}px;
        height: {height}px;
        overflow: hidden;
        background: #060919;
      }}
      #root {{
        position: relative;
        width: 100%;
        height: 100%;
      }}
    </style>
  </head>
  <body>
    <div
      id="root"
      data-composition-id="main"
      data-start="0"
      data-duration="{total_dur:.3f}"
      data-fps="{int(fps)}"
      data-width="{width}"
      data-height="{height}"
      data-no-timeline="true"
    >
      <div
        id="scene-bg"
        data-composition-id="scene-bg"
        data-composition-src="compositions/scene-bg.html"
        data-track-kind="graphics"
        data-start="0"
        data-duration="{total_dur:.3f}"
        data-track-index="0"
        data-width="{width}"
        data-height="{height}"
        style="position:absolute; inset:0; z-index:1;"
      ></div>

      <div
        id="captions"
        data-composition-id="captions"
        data-composition-src="compositions/captions.html"
        data-track-kind="captions"
        data-start="0"
        data-duration="{total_dur:.3f}"
        data-track-index="1"
        data-width="{width}"
        data-height="{height}"
        style="position:absolute; inset:0; z-index:2;"
      ></div>

      <audio
        id="voiceover"
        class="clip"
        src="assets/voice.wav"
        data-start="{voice_offset:.3f}"
        data-volume="1.0"
        data-track-index="2"
      ></audio>

      {bgm_tag}
    </div>
  </body>
</html>
"""


# ---------------------------------------------------------------------------
# Public Pipeline: Scaffold + Lint + Render MP4
# ---------------------------------------------------------------------------

def render_hyperframes_mp4(
    voice_wav_path: str,
    srt_path: Optional[str],
    aspect_label: str = "📱 TikTok / Shorts 9:16",
    theme_label: str = "🌙 Đêm trăng & Đom đóm",
    caption_style_label: str = "✨ Thẻ mờ chữ trắng",
    bgm_label: str = "🎹 Nhạc Thiền 432Hz (tự tạo)",
    bgm_volume_pct: float = 14.0,
    custom_bgm_path: Optional[str] = None,
    custom_bg_media_path: Optional[str] = None,
    title_text: str = "",
    subtitle_badge: str = "",
    quality_label: str = "✨ Chuẩn đăng · 30fps",
    output_dir: Optional[str] = None,
    stop_check: Optional[Callable[[], bool]] = None,
    preview_seconds: Optional[float] = None,
) -> Generator[Tuple[Optional[str], str, Optional[str]], None, None]:
    """
    Generator yielding `(mp4_path_or_None, status_message, project_dir)` as it builds
    and renders a complete HyperFrames MP4 video.

    `preview_seconds` renders only the first N seconds at Draft quality (voice is trimmed
    too) so users can check the look in a fraction of the full render time.
    """
    if not voice_wav_path or not os.path.exists(voice_wav_path):
        yield None, "❌ Không tìm thấy file giọng đọc (.wav) để tạo video.", None
        return

    width, height, _orient = ASPECT_PRESETS.get(aspect_label, (1080, 1920, "portrait"))
    theme_key = VISUAL_THEMES.get(theme_label, "moonlight")
    cap_style_key = CAPTION_STYLES.get(caption_style_label, "card_warm")
    bgm_mode = BGM_PRESETS.get(bgm_label, "synth_meditation")
    quality_flag, fps = RENDER_QUALITIES.get(quality_label, ("looks", 30))
    is_preview = bool(preview_seconds and preview_seconds > 0)
    if is_preview:
        quality_flag, fps = "draft", 24

    info = sf.info(voice_wav_path)
    voice_dur = float(info.duration)
    voice_offset = 0.40
    tail_sec = 2.00
    total_dur = round(voice_offset + voice_dur + tail_sec, 3)
    if is_preview:
        total_dur = round(min(total_dur, float(preview_seconds)), 3)
        voice_dur = max(0.1, min(voice_dur, total_dur - voice_offset))

    base_out_dir = output_dir or os.path.join(tempfile.gettempdir(), "vieneu_tts_outputs")
    os.makedirs(base_out_dir, exist_ok=True)
    proj_id = f"hf_video_{int(time.time())}_{uuid.uuid4().hex[:6]}"
    proj_dir = os.path.join(base_out_dir, proj_id)

    env = build_hyperframes_env()
    hf_cmd = resolve_hyperframes_cmd()

    yield None, f"🎬 Đang khởi tạo dự án HyperFrames ({width}×{height}, thời lượng {total_dur:.1f}s)...", proj_dir

    # Step 1: Scaffold HyperFrames project
    init_proc = subprocess.run(
        hf_cmd + ["init", proj_dir, "--skip-skills"],
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        env=env,
        timeout=60,
    )
    if init_proc.returncode != 0:
        err_tail = (init_proc.stderr or init_proc.stdout or "")[-400:]
        if not os.path.isdir(proj_dir):
            yield None, f"❌ Không thể khởi tạo HyperFrames: {err_tail}", None
            return
        # Partial scaffold: we overwrite all composition files below, so continue but surface it.
        yield None, f"⚠️ HyperFrames init báo lỗi (mã {init_proc.returncode}), vẫn tiếp tục dựng: {err_tail[-160:]}", proj_dir

    assets_dir = os.path.join(proj_dir, "assets")
    comp_dir = os.path.join(proj_dir, "compositions")
    os.makedirs(assets_dir, exist_ok=True)
    os.makedirs(comp_dir, exist_ok=True)

    # Copy voiceover WAV (trimmed in preview mode so the audio track matches the short video)
    voice_dst = os.path.join(assets_dir, "voice.wav")
    if is_preview:
        wav_data, wav_sr = sf.read(voice_wav_path, frames=int(round(voice_dur * info.samplerate)), always_2d=False)
        sf.write(voice_dst, wav_data, wav_sr, subtype="PCM_16")
    else:
        shutil.copy2(voice_wav_path, voice_dst)

    # Prepare optional custom background media
    custom_media_rel = None
    custom_is_video = False
    if custom_bg_media_path and os.path.exists(custom_bg_media_path):
        ext = os.path.splitext(custom_bg_media_path)[1].lower() or ".jpg"
        custom_is_video = ext in (".mp4", ".webm", ".mov")
        media_name = f"user_bg{ext}"
        shutil.copy2(custom_bg_media_path, os.path.join(assets_dir, media_name))
        custom_media_rel = f"assets/{media_name}"
        theme_key = "custom_media"

    # Prepare optional BGM
    has_bgm = False
    bgm_rel = "assets/bgm.wav"
    bgm_vol = max(0.0, min(1.0, float(bgm_volume_pct) / 100.0))
    if bgm_mode == "custom_bgm" and custom_bgm_path and os.path.exists(custom_bgm_path):
        ext = os.path.splitext(custom_bgm_path)[1].lower() or ".mp3"
        bgm_name = f"bgm{ext}"
        shutil.copy2(custom_bgm_path, os.path.join(assets_dir, bgm_name))
        bgm_rel = f"assets/{bgm_name}"
        has_bgm = bgm_vol > 0.001
    elif bgm_mode in ("synth_meditation", "synth_rain") and bgm_vol > 0.001:
        yield None, "🎵 Đang tổng hợp nhạc nền Ambient 432Hz không bản quyền...", proj_dir
        bgm_wav, bgm_sr = synthesize_ambient_bgm(total_dur, mode=bgm_mode)
        sf.write(os.path.join(assets_dir, "bgm.wav"), bgm_wav, bgm_sr, subtype="PCM_16")
        has_bgm = True

    if stop_check and stop_check():
        yield None, "⏹️ Đã dừng quá trình tạo video.", proj_dir
        return

    # Parse SRT cues
    cues = parse_srt_file(srt_path) if srt_path else []
    yield None, f"📝 Đang dựng bố cục HTML/GSAP & gắn {len(cues)} câu phụ đề động...", proj_dir

    bg_html = _build_background_scene_html(
        width=width,
        height=height,
        total_dur=total_dur,
        theme_key=theme_key,
        title_text=title_text,
        subtitle_badge=subtitle_badge,
        custom_media_rel=custom_media_rel,
        custom_is_video=custom_is_video,
    )
    cap_html = _build_captions_scene_html(
        width=width,
        height=height,
        total_dur=total_dur,
        cues=cues,
        caption_style_key=cap_style_key,
        voice_offset=voice_offset,
    )
    root_html = _build_root_index_html(
        width=width,
        height=height,
        total_dur=total_dur,
        has_bgm=has_bgm,
        bgm_rel=bgm_rel,
        bgm_volume=bgm_vol,
        voice_offset=voice_offset,
        fps=fps,
    )

    Path(comp_dir, "scene-bg.html").write_text(bg_html, encoding="utf-8")
    Path(comp_dir, "captions.html").write_text(cap_html, encoding="utf-8")
    Path(proj_dir, "index.html").write_text(root_html, encoding="utf-8")

    # Update hyperframes.json dimensions/fps if present
    hf_json_path = Path(proj_dir, "hyperframes.json")
    if hf_json_path.exists():
        try:
            hf_cfg = json.loads(hf_json_path.read_text(encoding="utf-8"))
            hf_cfg["width"] = width
            hf_cfg["height"] = height
            hf_cfg["fps"] = fps
            hf_json_path.write_text(json.dumps(hf_cfg, indent=2), encoding="utf-8")
        except Exception:
            pass

    # Step 2: Run `hyperframes lint` to verify zero contract errors before rendering
    lint_proc = subprocess.run(
        hf_cmd + ["lint", "--json"],
        cwd=proj_dir,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        env=env,
        timeout=45,
    )
    if lint_proc.returncode != 0:
        err_out = (lint_proc.stdout or lint_proc.stderr or "")[-500:]
        yield None, f"⚠️ Phát hiện lỗi cấu trúc HTML khi lint: {err_out}", proj_dir
        return

    if stop_check and stop_check():
        yield None, "⏹️ Đã dừng quá trình tạo video.", proj_dir
        return

    # Step 3: Render to MP4 with live progress polling
    suffix = "_preview" if is_preview else ""
    mp4_filename = f"vieneu_video_{width}x{height}_{int(time.time())}{suffix}.mp4"
    mp4_out_path = os.path.abspath(os.path.join(base_out_dir, mp4_filename))

    workers_str = resolve_hyperframes_workers()
    stall_timeout, max_wall_timeout = compute_render_timeouts(total_dur, fps, quality_flag)

    render_args = hf_cmd + [
        "render",
        "--quality",
        quality_flag,
        "--fps",
        str(fps),
        "--workers",
        workers_str,
        "--output",
        mp4_out_path,
    ]

    t_render_start = time.time()
    eta0 = format_eta(estimate_render_seconds(total_dur, quality_flag))
    stall_lbl = format_eta(stall_timeout)
    wall_lbl = format_eta(max_wall_timeout)
    yield (
        None,
        f"🎥 Đang render MP4 ({width}×{height} @ {fps}fps · {quality_flag} · ⚡ {workers_str} luồng "
        f"· ước tính ~{eta0} · tự dừng nếu treo >{stall_lbl} / trần {wall_lbl})...",
        proj_dir,
    )

    proc = subprocess.Popen(
        render_args,
        cwd=proj_dir,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        text=True,
        encoding="utf-8",
        errors="replace",
        env=env,
    )

    # Read stdout on a daemon thread so the loop below can poll stop/stall timeout even
    # while the CLI is silent (readline() would otherwise block indefinitely).
    line_q: "queue.Queue[Optional[str]]" = queue.Queue()

    def _pump_stdout() -> None:
        try:
            if proc.stdout:
                for raw in proc.stdout:
                    line_q.put(raw)
        except Exception:
            pass
        finally:
            line_q.put(None)

    threading.Thread(target=_pump_stdout, name="hf-render-stdout", daemon=True).start()

    last_line = ""
    last_raw_seen = ""
    last_progress_sig = None
    last_progress_ts = t_render_start
    phase_names = {
        "compile": "Biên dịch bố cục & tải font tiếng Việt",
        "extract_video": "Chuẩn bị tài nguyên hình ảnh",
        "process_audio": "Trộn giọng đọc (-16 LUFS) & nhạc nền",
        "start_browsers": "Khởi động trình kết xuất đồ họa",
        "capture": "Kết xuất khung hình chuyển động",
        "encode": "Mã hóa video H.264 sắc nét",
        "assemble": "Đóng gói file MP4 hoàn chỉnh",
    }
    current_phase_vi = "Khởi tạo trình kết xuất"
    stream_done = False
    try:
        while not stream_done:
            if stop_check and stop_check():
                _kill_process_tree(proc)
                yield None, "⏹️ Đã dừng render video MP4.", proj_dir
                return
            now = time.time()
            elapsed_now = now - t_render_start
            if now - last_progress_ts > stall_timeout:
                _kill_process_tree(proc)
                yield (
                    None,
                    f"❌ Render MP4 bị treo (đứng im không tăng tiến độ quá {stall_lbl} ở bước '{current_phase_vi}') nên đã tự dừng.",
                    proj_dir,
                )
                return
            if elapsed_now > max_wall_timeout:
                _kill_process_tree(proc)
                yield (
                    None,
                    f"❌ Render MP4 vượt trần an toàn tối đa ({wall_lbl}) nên đã dừng.",
                    proj_dir,
                )
                return

            try:
                line = line_q.get(timeout=min(0.3, max(0.05, stall_timeout / 4.0)))
            except queue.Empty:
                continue
            if line is None:
                stream_done = True
                continue
            if line.strip():
                clean_ln = re.sub(r"\x1b\[[0-9;]*m", "", line).strip()
                if clean_ln.startswith("@hf-progress "):
                    try:
                        payload = json.loads(clean_ln[len("@hf-progress ") :].strip())
                        pct = int(payload.get("pct", 0))
                        code = payload.get("code", "")
                        done_f = payload.get("done")
                        tot_f = payload.get("total")
                        sig = (code, pct, done_f)
                        if sig != last_progress_sig:
                            last_progress_sig = sig
                            last_progress_ts = time.time()
                        elapsed = time.time() - t_render_start
                        eta_txt = ""
                        if pct >= 5 and elapsed > 2.0:
                            est_rem = max(1, int(round(elapsed * (100 - pct) / max(pct, 1))))
                            eta_txt = f" · Còn ~{format_eta(est_rem)}"
                        detail = f" ({done_f}/{tot_f} khung)" if (done_f is not None and tot_f and code == "capture") else ""
                        current_phase_vi = phase_names.get(code, "Đang xử lý")
                        yield (
                            None,
                            f"🎥 Đang xuất MP4: {pct}% — {current_phase_vi}{detail} "
                            f"· Đã chạy {format_eta(elapsed)}{eta_txt} "
                            f"(⚡ {workers_str} luồng · treo >{stall_lbl} mới dừng)",
                            proj_dir,
                        )
                    except Exception:
                        pass
                else:
                    if clean_ln != last_raw_seen:
                        last_raw_seen = clean_ln
                        last_progress_ts = time.time()
                    if (
                        not clean_ln.startswith("[INFO]")
                        and not clean_ln.startswith("[hyperframes]")
                        and not clean_ln.startswith("@hf-result")
                    ):
                        last_line = clean_ln

        try:
            proc.wait(timeout=30)
        except subprocess.TimeoutExpired:
            _kill_process_tree(proc)
    finally:
        # Also runs on GeneratorExit when the Gradio event is cancelled mid-render.
        _kill_process_tree(proc)
        if proc.stdout:
            try:
                proc.stdout.close()
            except Exception:
                pass

    if proc.returncode != 0 or not os.path.exists(mp4_out_path) or os.path.getsize(mp4_out_path) == 0:
        yield None, f"❌ Render MP4 thất bại (mã {proc.returncode}): {last_line}", proj_dir
        return

    render_dt = time.time() - t_render_start
    record_render_speed(total_dur, quality_flag, render_dt)
    size_mb = os.path.getsize(mp4_out_path) / (1024 * 1024)
    done_lbl = f"👀 Xem thử {total_dur:.0f}s đầu đã sẵn sàng" if is_preview else "✅ Xuất Video MP4 hoàn tất"
    yield (
        mp4_out_path,
        f"{done_lbl}! ({width}×{height} · {total_dur:.1f}s · {size_mb:.1f} MB · Render trong {render_dt:.1f}s)",
        proj_dir,
    )


def launch_hyperframes_preview(proj_dir: str, port: int = 3002) -> Tuple[bool, str]:
    """Start HyperFrames interactive timeline preview in background and return `(ok, url_or_error)`."""
    if not proj_dir or not os.path.isdir(proj_dir):
        return False, "⚠️ Chưa có dự án video nào vừa được tạo để mở trình chỉnh sửa."
    env = build_hyperframes_env()
    hf_cmd = resolve_hyperframes_cmd()
    try:
        subprocess.run(
            hf_cmd + ["preview", "--stop"],
            cwd=proj_dir,
            capture_output=True,
            text=True,
            env=env,
            timeout=15,
        )
    except Exception:
        pass
    try:
        proc = subprocess.run(
            hf_cmd + ["preview", "--background", "--port", str(port)],
            cwd=proj_dir,
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            env=env,
            timeout=30,
        )
        combined = (proc.stdout or "") + "\n" + (proc.stderr or "")
        m = re.search(r"http://localhost:\d+/#project/[^\s]+", combined)
        proj_name = os.path.basename(proj_dir.rstrip("\\/"))
        url = m.group(0) if m else f"http://localhost:{port}/#project/{proj_name}"
        return True, url
    except Exception as e:
        return False, f"❌ Không thể mở HyperFrames Preview: {e}"
