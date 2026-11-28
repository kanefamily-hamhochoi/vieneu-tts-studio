import numpy as np
import pytest

from vieneu_utils.audio_postprocess import (
    DEFAULT_LOUDNESS_PRESET,
    apply_pronunciation_overrides,
    assemble_segments_audio,
    build_srt_from_segments,
    clean_subtitle_text,
    master_audio_loudness,
    measure_integrated_lufs,
    parse_script_with_smart_pauses,
    resolve_loudness_preset,
)


def test_smart_pauses_ellipsis_section_and_explicit_tags():
    script = (
        "Bài học một: Giữ tâm bình an.\n"
        "Hít vào… [nghỉ 2.5s] thở ra... nhẹ nhàng.\n"
        "---\n"
        "Bài học hai: Chăm sóc sự an yên [thở dài] mỗi ngày."
    )
    segs = parse_script_with_smart_pauses(
        script,
        sentence_pause=0.3,
        ellipsis_pause=0.9,
        paragraph_pause=0.7,
        section_pause=1.8,
    )
    assert len(segs) == 5
    # Paragraph break after line 1
    assert segs[0].pause_after == pytest.approx(0.7)
    # Explicit [nghỉ 2.5s] after "Hít vào…"
    assert segs[1].pause_after == pytest.approx(2.5)
    # Ellipsis "..." after "thở ra..."
    assert segs[2].pause_after == pytest.approx(0.9)
    # Section break "---" after "nhẹ nhàng."
    assert segs[3].pause_after == pytest.approx(1.8)
    # Final tail trimmed to <= 0.15s
    assert segs[4].pause_after <= 0.15


def test_master_audio_loudness_hits_target_and_prevents_clipping():
    sr = 48000
    t = np.linspace(0, 3.0, sr * 3, endpoint=False, dtype=np.float32)
    # Quiet sine + speech-like harmonic at ~ -22 LUFS with an artificial 1.2 clipping spike
    wav = 0.07 * np.sin(2 * np.pi * 440 * t) + 0.04 * np.sin(2 * np.pi * 880 * t)
    wav[1000:1020] = 1.2  # clipping transient

    in_lufs = measure_integrated_lufs(wav, sr)
    assert in_lufs < -19.0

    out_wav, stats = master_audio_loudness(wav, sr, target_lufs=-16.0, ceiling_db=-1.5)
    # Output loudness within +/- 0.5 LU of -16.0 LUFS
    assert abs(stats["output_lufs"] - (-16.0)) <= 0.6
    # Peak strictly at or below -1.5 dBFS (0.8414 linear), zero clipped samples
    assert stats["peak_db"] <= -1.49
    assert int(np.sum(np.abs(out_wav) >= 0.999)) == 0


def test_srt_generation_preserves_exact_vietnamese_script():
    raw_texts = [
        "Giữ gìn và chăm sóc tâm hồn an yên [thở dài]",
        "Hít vào… [nghỉ 2.5s]",
        "Thở ra thật chậm.",
    ]
    wavs = [
        np.ones(48000 * 2, dtype=np.float32) * 0.1,
        np.ones(48000 * 1, dtype=np.float32) * 0.1,
        np.ones(48000 * 2, dtype=np.float32) * 0.1,
    ]
    pauses = [0.5, 2.5, 0.1]
    joined, timings = assemble_segments_audio(wavs, pauses, sr=48000)
    # Total duration = 2 + 0.5 + 1 + 2.5 + 2 + 0.1 = 8.1s
    assert len(joined) == int(round(8.1 * 48000))

    srt = build_srt_from_segments(raw_texts, timings)
    assert "Giữ gìn và chăm sóc tâm hồn an yên" in srt
    assert "[thở dài]" not in srt
    assert "[nghỉ" not in srt
    assert "00:00:00,000 --> 00:00:02,000" in srt
    assert "00:00:02,500 --> 00:00:03,500" in srt
    assert "00:00:06,000 --> 00:00:08,000" in srt


def test_pronunciation_overrides_word_boundary():
    txt = "Chào TikTok, giữ tâm an yên mỗi ngày."
    rules = "TikTok = tích tóc\nan yên = an, yên"
    out = apply_pronunciation_overrides(txt, rules)
    assert "tích tóc" in out
    assert "an, yên" in out
    assert clean_subtitle_text(txt) == "Chào TikTok, giữ tâm an yên mỗi ngày."


def test_resolve_loudness_preset_short_and_legacy_labels():
    assert resolve_loudness_preset(DEFAULT_LOUDNESS_PRESET) == (-16.0, -1.5)
    assert resolve_loudness_preset("📱 TikTok / YouTube (-16 LUFS · Chống rè -1.5 dBTP)") == (-16.0, -1.5)
    assert resolve_loudness_preset("🛡️ Giữ nguyên gốc (Chỉ chống rè -1.5 dBTP)") == (None, -1.5)
    assert resolve_loudness_preset("🛡️ Giữ gốc (Chống rè -1.5 dBTP)") == (None, -1.5)
