"""
Audio production post-processing, smart pause script parsing, and SRT subtitle
generation for VieNeu-TTS Studio.

Solves real-world video/podcast production issues:
1. Smart pauses for `...` / `…`, section breaks `---` / `===` / `***`, paragraph
   breaks, and explicit `[nghỉ 2.5s]` / `[pause 1.5s]` tags (even when inline
   emotion tags `[cười]` / `[thở dài]` are present).
2. Broadcast/TikTok loudness normalization (ITU-R BS.1770-4 K-weighted LUFS via
   Parseval's theorem in pure NumPy) + gentle vocal compression + true-peak
   safety limiter at -1.5 dBFS (eliminating 0 dBFS hard-clipping distortion).
3. Exact script-matched `.srt` subtitle generation (avoiding ASR misrecognitions
   like "giữ/dữ", "chăm sóc/trăm sóc", "an yên/anh yên").
"""
from __future__ import annotations

import math
import re
from dataclasses import dataclass
from typing import List, Optional, Tuple

import numpy as np


# ---------------------------------------------------------------------------
# 1. Smart Script & Pause Parser
# ---------------------------------------------------------------------------

@dataclass
class ScriptSegment:
    """Either a spoken text chunk (`text` non-empty) or a pure pause (`pause_after` > 0)."""
    raw_text: str          # Original human-readable text for subtitles (without pause tags)
    tts_text: str          # Text to feed into VieNeu normalizer/phonemizer
    pause_after: float     # Silence duration (seconds) AFTER this segment


DEFAULT_LOUDNESS_PRESET = "📱 TikTok / YouTube (-16 LUFS)"

LOUDNESS_PRESETS = {
    "📱 TikTok / YouTube (-16 LUFS)": (-16.0, -1.5),
    "🎙️ Podcast / Spotify (-18 LUFS)": (-18.0, -1.5),
    "🛡️ Giữ gốc (Chống rè -1.5 dBTP)": (None, -1.5),
}

_LEGACY_LOUDNESS_ALIASES = {
    "📱 TikTok / YouTube (-16 LUFS · Chống rè -1.5 dBTP)": (-16.0, -1.5),
    "🎙️ Podcast / Spotify (-18 LUFS · Chống rè -1.5 dBTP)": (-18.0, -1.5),
    "🛡️ Giữ nguyên gốc (Chỉ chống rè -1.5 dBTP)": (None, -1.5),
}


def resolve_loudness_preset(loudness_mode: str) -> Tuple[Optional[float], float]:
    """Resolve short or legacy loudness preset label to `(target_lufs, ceiling_db)`."""
    if loudness_mode in LOUDNESS_PRESETS:
        return LOUDNESS_PRESETS[loudness_mode]
    if loudness_mode in _LEGACY_LOUDNESS_ALIASES:
        return _LEGACY_LOUDNESS_ALIASES[loudness_mode]
    return (-16.0, -1.5)

# Preset pause profiles: (sentence_s, ellipsis_s, paragraph_s, section_s)


def apply_pronunciation_overrides(text: str, rules_text: str) -> str:
    """
    Apply user-defined pronunciation replacements (`word = cách đọc` per line)
    for TTS synthesis ONLY (leaving raw subtitle text untouched!).
    """
    if not text or not rules_text or not rules_text.strip():
        return text
    out = text
    for raw_line in rules_text.splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#"):
            continue
        sep = "=" if "=" in line else ("->" if "->" in line else None)
        if not sep:
            continue
        src, dst = line.split(sep, 1)
        src, dst = src.strip(), dst.strip()
        if not src or not dst:
            continue
        # Whole-word / boundary-aware case-insensitive replacement
        pattern = re.compile(rf"(?<!\w){re.escape(src)}(?!\w)", re.IGNORECASE)
        out = pattern.sub(dst, out)
    return out
PAUSE_PROFILES = {
    "Tự nhiên (Mặc định)": (0.28, 0.85, 0.65, 1.60),
    "Tin tức / Nhịp nhanh": (0.18, 0.45, 0.40, 1.00),
    "Kể chuyện / Sâu lắng": (0.42, 1.20, 1.00, 2.00),
    "Thiền / Hít thở chậm": (0.65, 1.80, 1.50, 2.80),
}

# Explicit pause tags: [nghỉ 2.5s], [nghi 2s], [pause 1.5], [im lặng 3s], [thở 2.5s]
_RE_EXPLICIT_PAUSE = re.compile(
    r"\[\s*(?:nghỉ|nghi|pause|im\s*lặng|im\s*lang|break)\s*:?\s*(\d+(?:[.,]\d+)?)\s*(?:s|giây|giay|sec)?\s*\]",
    re.IGNORECASE,
)

# Standalone section divider line: ---, ===, ***, ___ (3 or more chars)
_RE_SECTION_LINE = re.compile(r"^\s*(?:[-=*_]\s*){3,}\s*$")

# Inline section divider inside a line: " ... --- ... "
_RE_INLINE_SECTION = re.compile(r"\s+(?:---+|_{3,}|\*{3,}|={3,})\s+")

# Ellipsis: "..." (2+ dots, excluding single period) or Unicode "…"
_RE_ELLIPSIS = re.compile(r"(?:\.{2,}|…+)")

# Emotion tags to strip from clean subtitle display (optional: keep or strip)
_RE_EMOTION_DISPLAY = re.compile(
    r"\[\s*(?:cười|cuoi|chuckle|thở dài|tho dai|sigh|hắng giọng|hang giong|clear throat)\s*\]|<\|emotion_\d+\|>",
    re.IGNORECASE,
)


def clean_subtitle_text(text: str) -> str:
    """Clean control tags from text so SRT subtitles read cleanly for viewers."""
    t = _RE_EXPLICIT_PAUSE.sub(" ", text)
    t = _RE_EMOTION_DISPLAY.sub("", t)
    t = re.sub(r"\s+", " ", t).strip()
    return t


def _split_preserving_sentences(text: str, max_chars: int, sentence_pause: float, minor_pause: float) -> List[Tuple[str, float]]:
    """Split a continuous phrase (no ellipsis/pause tags/newlines) into <= max_chars chunks."""
    from vieneu_utils.core_utils import split_text_into_chunks, _classify_gap

    text = text.strip()
    if not text:
        return []

    sub_chunks = split_text_into_chunks(text, max_chars=max_chars)
    out: List[Tuple[str, float]] = []
    for idx, ch in enumerate(sub_chunks):
        is_last = idx == len(sub_chunks) - 1
        if is_last:
            gap_s = sentence_pause
        else:
            gap_type = _classify_gap(ch)
            gap_s = sentence_pause if gap_type == "sentence" else minor_pause
        out.append((ch, gap_s))
    return out


def parse_script_with_smart_pauses(
    raw_text: str,
    max_chars: int = 220,
    sentence_pause: float = 0.28,
    ellipsis_pause: float = 0.85,
    paragraph_pause: float = 0.65,
    section_pause: float = 1.60,
    honor_ellipsis: bool = True,
) -> List[ScriptSegment]:
    """
    Parse raw Vietnamese script into ordered `ScriptSegment` items with accurate
    post-segment silence durations while preserving raw text for `.srt` subtitles
    and keeping inline emotion tags (`[cười]`, `[thở dài]`, `[hắng giọng]`).
    """
    if not raw_text or not raw_text.strip():
        return []

    minor_pause = min(0.08, sentence_pause * 0.3)
    segments: List[ScriptSegment] = []

    def _add_pause_to_prev(extra_sec: float) -> None:
        if extra_sec <= 0:
            return
        if segments:
            # Take the larger pause (or sum for explicit pauses) so pauses feel natural, not doubled awkwardly
            segments[-1].pause_after = round(segments[-1].pause_after + extra_sec, 3)

    def _set_min_pause_on_prev(min_sec: float) -> None:
        if segments and segments[-1].pause_after < min_sec:
            segments[-1].pause_after = round(min_sec, 3)

    lines = raw_text.replace("\r\n", "\n").replace("\r", "\n").split("\n")

    for line in lines:
        stripped = line.strip()
        if not stripped:
            # Blank line -> ensure at least paragraph_pause
            _set_min_pause_on_prev(paragraph_pause)
            continue

        if _RE_SECTION_LINE.match(stripped):
            # Divider line like "---" -> ensure section_pause
            _set_min_pause_on_prev(section_pause)
            continue

        # Handle inline "---" dividers within a line
        section_parts = _RE_INLINE_SECTION.split(stripped)
        for s_idx, s_part in enumerate(section_parts):
            s_part = s_part.strip()
            if not s_part:
                continue

            # Split by explicit `[nghỉ Xs]` tags
            tokens = _RE_EXPLICIT_PAUSE.split(s_part)
            # tokens alternates: [text_0, dur_0, text_1, dur_1, ..., text_k]
            for t_idx in range(0, len(tokens), 2):
                text_piece = tokens[t_idx].strip()
                explicit_dur = 0.0
                if t_idx + 1 < len(tokens):
                    try:
                        explicit_dur = max(0.0, min(15.0, float(tokens[t_idx + 1].replace(",", "."))))
                    except ValueError:
                        explicit_dur = 0.0

                if text_piece:
                    if honor_ellipsis and _RE_ELLIPSIS.search(text_piece):
                        # Split on `...` or `…` so the TTS engine actually pauses there!
                        ell_parts = _RE_ELLIPSIS.split(text_piece)
                        non_empty_ell = [ep.strip() for ep in ell_parts if ep and ep.strip()]
                        for e_idx, ep in enumerate(non_empty_ell):
                            is_last_ell = e_idx == len(non_empty_ell) - 1
                            # Ensure trailing punctuation so TTS drops intonation gently before pause
                            tts_ready = ep if ep[-1] in ".!?,;:" else (ep + ".")
                            display_ready = ep + ("…" if not is_last_ell or _RE_ELLIPSIS.search(text_piece[-3:]) else "")
                            sub_items = _split_preserving_sentences(tts_ready, max_chars, sentence_pause, minor_pause)
                            for sub_i, (sub_ch, sub_gap) in enumerate(sub_items):
                                is_last_sub = sub_i == len(sub_items) - 1
                                p_after = ellipsis_pause if (is_last_sub and (not is_last_ell or _RE_ELLIPSIS.search(text_piece[-3:]))) else sub_gap
                                raw_sub = display_ready if len(sub_items) == 1 else sub_ch
                                segments.append(ScriptSegment(raw_text=raw_sub, tts_text=sub_ch, pause_after=p_after))
                    else:
                        sub_items = _split_preserving_sentences(text_piece, max_chars, sentence_pause, minor_pause)
                        for sub_ch, sub_gap in sub_items:
                            segments.append(ScriptSegment(raw_text=sub_ch, tts_text=sub_ch, pause_after=sub_gap))

                if explicit_dur > 0:
                    if segments:
                        # Explicit pause overrides/sets exact requested pause
                        segments[-1].pause_after = round(explicit_dur, 3)

            if s_idx < len(section_parts) - 1:
                _set_min_pause_on_prev(section_pause)

        # End of non-empty line -> ensure at least paragraph_pause before next line
        _set_min_pause_on_prev(paragraph_pause)

    # Trim trailing silence after the very last segment to a clean 0.15s tail
    if segments:
        segments[-1].pause_after = min(segments[-1].pause_after, 0.15)

    return segments


# ---------------------------------------------------------------------------
# 2. Smooth Silence Insertion (Anti-click Fade-in / Fade-out)
# ---------------------------------------------------------------------------

def apply_micro_fades(wav: np.ndarray, sr: int, fade_ms: float = 12.0) -> np.ndarray:
    """Apply gentle cosine micro-fades to chunk edges to prevent DC/boundary clicks."""
    if wav is None or len(wav) == 0:
        return wav
    w = np.asarray(wav, dtype=np.float32)
    # Remove slight DC offset per chunk
    w = w - float(np.mean(w))
    n_fade = min(int(sr * fade_ms / 1000.0), len(w) // 4)
    if n_fade > 1:
        curve = (0.5 * (1.0 - np.cos(np.linspace(0.0, math.pi, n_fade, dtype=np.float32))))
        w = w.copy()
        w[:n_fade] *= curve
        w[-n_fade:] *= curve[::-1]
    return w


def assemble_segments_audio(
    chunk_wavs: List[np.ndarray],
    pause_durations: List[float],
    sr: int,
) -> Tuple[np.ndarray, List[Tuple[float, float]]]:
    """
    Join synthesized chunk waveforms with exact pause durations and micro-fades.
    Returns `(final_wav, [(start_sec, end_sec), ...])` for each chunk.
    """
    parts: List[np.ndarray] = []
    timings: List[Tuple[float, float]] = []
    cursor_samples = 0

    for idx, wav in enumerate(chunk_wavs):
        if wav is None or len(wav) == 0:
            timings.append((cursor_samples / sr, cursor_samples / sr))
            continue
        clean_w = apply_micro_fades(wav, sr)
        start_s = cursor_samples / sr
        parts.append(clean_w)
        cursor_samples += len(clean_w)
        end_s = cursor_samples / sr
        timings.append((start_s, end_s))

        pause_s = pause_durations[idx] if idx < len(pause_durations) else 0.0
        if pause_s > 0:
            n_sil = int(round(sr * pause_s))
            if n_sil > 0:
                parts.append(np.zeros(n_sil, dtype=np.float32))
                cursor_samples += n_sil

    if not parts:
        return np.zeros(0, dtype=np.float32), timings
    return np.concatenate(parts), timings


# ---------------------------------------------------------------------------
# 3. ITU-R BS.1770-4 Loudness (LUFS) & True-Peak Limiter (-1.5 dBTP)
# ---------------------------------------------------------------------------

def _k_weight_power_spectrum(freqs: np.ndarray, sr: int) -> np.ndarray:
    """
    Exact magnitude-squared response |H_K(f)|^2 of the ITU-R BS.1770-4 K-weighting
    filter (Stage 1 pre-filter high-shelf + Stage 2 RLB high-pass) evaluated at `freqs`.
    """
    # Exact analog prototype design per ITU-R BS.1770-4 for arbitrary sample rate
    # Stage 1: High-shelf (+4 dB above ~1.68 kHz)
    f0_1 = 1681.974450955533
    G_db = 3.999843853973347
    Q_1 = 0.7071752369554196
    K1 = math.tan(math.pi * f0_1 / sr)
    Vh = 10.0 ** (G_db / 20.0)
    Vb = Vh ** 0.4996667741545416
    a0_1 = 1.0 + K1 / Q_1 + K1 * K1
    b0_1 = (Vh + Vb * K1 / Q_1 + K1 * K1) / a0_1
    b1_1 = 2.0 * (K1 * K1 - Vh) / a0_1
    b2_1 = (Vh - Vb * K1 / Q_1 + K1 * K1) / a0_1
    a1_1 = 2.0 * (K1 * K1 - 1.0) / a0_1
    a2_1 = (1.0 - K1 / Q_1 + K1 * K1) / a0_1

    # Stage 2: RLB High-pass (~38 Hz)
    f0_2 = 38.13547087602444
    Q_2 = 0.5003270373238773
    K2 = math.tan(math.pi * f0_2 / sr)
    a0_2 = 1.0 + K2 / Q_2 + K2 * K2
    b0_2 = 1.0 / a0_2
    b1_2 = -2.0 / a0_2
    b2_2 = 1.0 / a0_2
    a1_2 = 2.0 * (K2 * K2 - 1.0) / a0_2
    a2_2 = (1.0 - K2 / Q_2 + K2 * K2) / a0_2

    w = 2.0 * np.pi * freqs / sr
    z1 = np.exp(-1j * w)
    z2 = np.exp(-2j * w)

    H1 = (b0_1 + b1_1 * z1 + b2_1 * z2) / (1.0 + a1_1 * z1 + a2_1 * z2)
    H2 = (b0_2 + b1_2 * z1 + b2_2 * z2) / (1.0 + a1_2 * z1 + a2_2 * z2)
    return (np.abs(H1) ** 2 * np.abs(H2) ** 2).astype(np.float32)


def measure_integrated_lufs(wav: np.ndarray, sr: int) -> float:
    """
    Compute ITU-R BS.1770-4 gated integrated loudness (LUFS) for mono waveform
    using fast 100ms sub-block RFFT K-weighting (zero scipy dependency, low RAM).
    """
    x = np.asarray(wav, dtype=np.float32).reshape(-1)
    if len(x) == 0 or float(np.max(np.abs(x))) < 1e-7:
        return -70.0

    # Split into 100ms non-overlapping sub-blocks; 4 consecutive sub-blocks = 400ms block (75% overlap!)
    sub_len = max(1, int(round(0.10 * sr)))
    n_subs = len(x) // sub_len
    if n_subs < 4:
        # Short clip (< 0.4s): evaluate on whole clip
        spec = np.fft.rfft(x)
        freqs = np.fft.rfftfreq(len(x), d=1.0 / sr)
        hk2 = _k_weight_power_spectrum(freqs, sr)
        # Parseval for rfft: DC & Nyquist counted once, interior bins counted twice
        weights = np.full(len(spec), 2.0, dtype=np.float32)
        weights[0] = 1.0
        if len(x) % 2 == 0:
            weights[-1] = 1.0
        mean_sq = float(np.sum((np.abs(spec) ** 2) * hk2 * weights)) / (len(x) ** 2)
        return -0.691 + 10.0 * math.log10(max(mean_sq, 1e-12))

    # Process in batches of 600 sub-blocks (60s) to keep peak RAM tiny (< 5 MB)
    freqs = np.fft.rfftfreq(sub_len, d=1.0 / sr)
    hk2 = _k_weight_power_spectrum(freqs, sr)
    weights = np.full(len(freqs), 2.0, dtype=np.float32)
    weights[0] = 1.0
    if sub_len % 2 == 0:
        weights[-1] = 1.0
    combined_w = hk2 * weights / (float(sub_len) ** 2)

    sub_energies = np.empty(n_subs, dtype=np.float64)
    batch = 600
    for i in range(0, n_subs, batch):
        end = min(i + batch, n_subs)
        frames = x[i * sub_len : end * sub_len].reshape(end - i, sub_len)
        spec = np.fft.rfft(frames, axis=1)
        sub_energies[i:end] = np.sum((np.abs(spec) ** 2) * combined_w[None, :], axis=1)

    # 400ms blocks with 75% overlap = moving average of 4 consecutive 100ms sub-blocks
    csum = np.concatenate([[0.0], np.cumsum(sub_energies)])
    block_ms = (csum[4:] - csum[:-4]) / 4.0
    block_lufs = -0.691 + 10.0 * np.log10(np.maximum(block_ms, 1e-12))

    # BS.1770-4 Gate 1: Absolute gate at -70 LUFS
    keep_abs = block_ms[block_lufs > -70.0]
    if len(keep_abs) == 0:
        return -70.0
    gamma_a = -0.691 + 10.0 * math.log10(float(np.mean(keep_abs)))

    # BS.1770-4 Gate 2: Relative gate at (gamma_a - 10) LUFS
    rel_thresh = gamma_a - 10.0
    keep_rel = block_ms[(block_lufs > -70.0) & (block_lufs > rel_thresh)]
    if len(keep_rel) == 0:
        return float(gamma_a)

    return float(-0.691 + 10.0 * math.log10(float(np.mean(keep_rel))))


def master_audio_loudness(
    wav: np.ndarray,
    sr: int,
    target_lufs: Optional[float] = -16.0,
    ceiling_db: float = -1.5,
) -> Tuple[np.ndarray, dict]:
    """
    Broadcast-grade vocal loudness normalizer + gentle dynamic compressor +
    lookahead peak limiter (`ceiling_db`, default `-1.5 dBFS`) so output hits
    `-16 LUFS` cleanly WITHOUT clipping or distortion.

    Pass `target_lufs=None` to skip loudness normalization and only apply the
    anti-clipping ceiling limiter.
    """
    x = np.asarray(wav, dtype=np.float32).reshape(-1).copy()
    if len(x) == 0:
        return x, {"input_lufs": -70.0, "output_lufs": -70.0, "peak_db": -90.0}

    # Remove DC offset
    x -= float(np.mean(x))
    input_lufs = measure_integrated_lufs(x, sr)
    ceiling_lin = 10.0 ** (ceiling_db / 20.0)  # -1.5 dB -> 0.8414

    if target_lufs is not None and input_lufs > -65.0:
        # Step 1: Gentle envelope compression on loud syllabic spikes before makeup gain
        # Frame size = 10ms
        hop = max(1, int(round(0.01 * sr)))
        n_frames = (len(x) + hop - 1) // hop
        pad_len = n_frames * hop - len(x)
        xp = np.pad(x, (0, pad_len)) if pad_len > 0 else x
        frames = xp.reshape(n_frames, hop)
        frame_peaks = np.max(np.abs(frames), axis=1) + 1e-9

        # Initial linear gain toward target LUFS (clamped to +/- 18 dB for safety)
        gain_db = max(-18.0, min(18.0, target_lufs - input_lufs))
        lin_gain = 10.0 ** (gain_db / 20.0)

        # Gentle 2.5:1 soft compression on frames exceeding -6 dBFS after gain
        thresh = 0.50  # ~ -6 dBFS
        projected = frame_peaks * lin_gain
        comp_gain = np.ones_like(projected)
        over = projected > thresh
        if np.any(over):
            # Soft-knee 2.5:1 ratio above -6 dBFS
            db_over = 20.0 * np.log10(projected[over] / thresh)
            db_reduced = db_over / 2.5
            comp_gain[over] = (thresh * (10.0 ** (db_reduced / 20.0))) / projected[over]

        # Smooth compressor release (attack 10ms, release ~80ms)
        release_coeff = math.exp(-0.01 / 0.08)
        for i in range(1, len(comp_gain)):
            if comp_gain[i] > comp_gain[i - 1]:
                comp_gain[i] = release_coeff * comp_gain[i - 1] + (1.0 - release_coeff) * comp_gain[i]

        # Interpolate smooth gain envelope to sample rate
        centers = np.arange(n_frames, dtype=np.float32) * hop + (hop * 0.5)
        sample_idx = np.arange(len(x), dtype=np.float32)
        env_gain = np.interp(sample_idx, centers, comp_gain * lin_gain).astype(np.float32)
        x *= env_gain

        # Step 2: Re-measure LUFS after gentle compression and apply fine trim (within 0.2 LU)
        mid_lufs = measure_integrated_lufs(x, sr)
        if mid_lufs > -65.0:
            trim_db = max(-6.0, min(8.0, target_lufs - mid_lufs))
            x *= float(10.0 ** (trim_db / 20.0))

    # Step 3: Lookahead Brickwall Envelope Limiter at `ceiling_db` (-1.5 dBTP)
    # Using 4x oversampled peak check approximation via 5ms windows + soft-saturation guard
    lim_hop = max(1, int(round(0.005 * sr)))
    n_lim = (len(x) + lim_hop - 1) // lim_hop
    pad_l = n_lim * lim_hop - len(x)
    xl = np.pad(x, (0, pad_l)) if pad_l > 0 else x
    l_peaks = np.max(np.abs(xl.reshape(n_lim, lim_hop)), axis=1)
    # 1-frame lookahead max so attack catches transients BEFORE they hit ceiling
    if n_lim > 1:
        l_peaks_la = np.maximum(l_peaks, np.concatenate([l_peaks[1:], l_peaks[-1:]]))
    else:
        l_peaks_la = l_peaks

    lim_gain = np.minimum(1.0, (ceiling_lin * 0.985) / np.maximum(l_peaks_la, 1e-9))
    # Smooth release (~50ms)
    rel_l = math.exp(-0.005 / 0.05)
    for i in range(1, len(lim_gain)):
        if lim_gain[i] > lim_gain[i - 1]:
            lim_gain[i] = rel_l * lim_gain[i - 1] + (1.0 - rel_l) * lim_gain[i]

    centers_l = np.arange(n_lim, dtype=np.float32) * lim_hop + (lim_hop * 0.5)
    x *= np.interp(np.arange(len(x), dtype=np.float32), centers_l, lim_gain).astype(np.float32)

    # Final true-peak soft-knee guard so isolated sub-5ms transients never exceed ceiling_lin
    # without pulling down the integrated LUFS of the entire track
    knee = ceiling_lin * 0.92
    abs_x = np.abs(x)
    over_k = abs_x > knee
    if np.any(over_k):
        span = ceiling_lin - knee
        excess = abs_x[over_k] - knee
        compressed = knee + span * np.tanh(excess / max(span, 1e-6))
        x[over_k] = np.sign(x[over_k]) * compressed
    np.clip(x, -ceiling_lin, ceiling_lin, out=x)

    out_lufs = measure_integrated_lufs(x, sr)
    final_peak = max(float(np.max(np.abs(x))), 1e-9)
    peak_db = 20.0 * math.log10(final_peak)

    return x, {
        "input_lufs": round(input_lufs, 1),
        "output_lufs": round(out_lufs, 1),
        "peak_db": round(peak_db, 2),
    }


# ---------------------------------------------------------------------------
# 4. Script-Matched SRT Subtitle Generator (Zero ASR Errors!)
# ---------------------------------------------------------------------------

def _format_srt_timestamp(seconds: float) -> str:
    seconds = max(0.0, float(seconds))
    total_ms = int(round(seconds * 1000.0))
    hrs, rem = divmod(total_ms, 3_600_000)
    mins, rem = divmod(rem, 60_000)
    secs, ms = divmod(rem, 1000)
    return f"{hrs:02d}:{mins:02d}:{secs:02d},{ms:03d}"


def _split_caption_lines(text: str, max_cue_chars: int = 84) -> List[str]:
    """Break a segment's clean text into viewer-friendly subtitle cues (~1-2 lines each)."""
    text = clean_subtitle_text(text)
    if not text:
        return []
    if len(text) <= max_cue_chars:
        return [text]

    # Split at sentence/clause punctuation first
    clauses = re.split(r"(?<=[.!?;:…])\s+|(?<=,)\s+", text)
    cues: List[str] = []
    buf = ""
    for cl in clauses:
        cl = cl.strip()
        if not cl:
            continue
        if buf and len(buf) + 1 + len(cl) <= max_cue_chars:
            buf = f"{buf} {cl}"
        else:
            if buf:
                cues.append(buf)
            if len(cl) <= max_cue_chars:
                buf = cl
            else:
                # Word-level wrap for long clauses
                words = cl.split()
                cur = ""
                for w in words:
                    if cur and len(cur) + 1 + len(w) > max_cue_chars:
                        cues.append(cur)
                        cur = w
                    else:
                        cur = f"{cur} {w}" if cur else w
                buf = cur
    if buf:
        cues.append(buf)
    return cues


def build_srt_from_segments(
    raw_texts: List[str],
    timings: List[Tuple[float, float]],
    max_cue_chars: int = 84,
) -> str:
    """
    Generate standard UTF-8 `.srt` subtitle content directly from the original
    Vietnamese script segments and their exact synthesized audio start/end timestamps.
    """
    entries: List[str] = []
    idx = 1

    for raw_t, (start_s, end_s) in zip(raw_texts, timings):
        dur = max(0.0, end_s - start_s)
        if dur <= 0.02:
            continue
        cues = _split_caption_lines(raw_t, max_cue_chars=max_cue_chars)
        if not cues:
            continue

        total_weight = sum(max(1, len(c)) for c in cues)
        cursor = start_s
        for c_i, cue in enumerate(cues):
            is_last = c_i == len(cues) - 1
            cue_dur = (end_s - cursor) if is_last else (dur * max(1, len(cue)) / total_weight)
            cue_end = end_s if is_last else min(end_s, cursor + cue_dur)
            entries.append(
                f"{idx}\n"
                f"{_format_srt_timestamp(cursor)} --> {_format_srt_timestamp(cue_end)}\n"
                f"{cue}\n"
            )
            idx += 1
            cursor = cue_end

    return "\n".join(entries)
