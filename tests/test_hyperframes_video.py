import re

import numpy as np
import pytest

from vieneu_utils.hyperframes_video import (
    SrtCue,
    _build_captions_scene_html,
    _build_root_index_html,
    parse_srt_file,
    resolve_hyperframes_cmd,
    synthesize_ambient_bgm,
)


SRT_SAMPLE = (
    "1\r\n00:00:00,000 --> 00:00:05,040\r\nNếu đêm nay bạn vẫn còn trằn trọc…\r\n\r\n"
    "2\r\n00:00:06.840 --> 00:00:08.440\r\nxin đừng vội\r\nlướt qua.\r\n\r\n"
    "3\r\n00:00:08,440 --> 00:00:10,000\r\ncâu nối tiếp ngay.\r\n\r\n"
    "4\r\n00:00:11,000 --> 00:00:11,000\r\ncue rỗng thời lượng\r\n"
)


def _parse_clips(html_text):
    """Return list of (start, end) for each caption group clip."""
    out = []
    for m in re.finditer(r'id="cap-grp-\d+" class="clip" data-start="([\d.]+)" data-duration="([\d.]+)"', html_text):
        s, d = float(m.group(1)), float(m.group(2))
        out.append((s, s + d))
    return out


def test_parse_srt_handles_crlf_dot_separator_and_multiline(tmp_path):
    p = tmp_path / "a.srt"
    p.write_bytes(SRT_SAMPLE.encode("utf-8"))
    cues = parse_srt_file(str(p))
    assert len(cues) == 3  # zero-duration cue dropped
    assert cues[0].start == 0.0 and cues[0].end == pytest.approx(5.04)
    assert cues[1].start == pytest.approx(6.84)
    assert cues[1].text == "xin đừng vội lướt qua."
    assert [c.index for c in cues] == [1, 2, 3]


def test_parse_srt_missing_file_returns_empty():
    assert parse_srt_file("") == []
    assert parse_srt_file("does/not/exist.srt") == []


def test_captions_never_overlap_and_back_to_back_cues_have_no_gap():
    cues = [
        SrtCue(1, 0.0, 2.0, "một"),
        SrtCue(2, 2.0, 4.0, "hai"),  # back-to-back with cue 1
        SrtCue(3, 5.0, 7.0, "ba"),
    ]
    html_text = _build_captions_scene_html(1080, 1920, 10.0, cues, "card_warm", voice_offset=0.4)
    clips = _parse_clips(html_text)
    assert len(clips) == 3
    for (s1, e1), (s2, _e2) in zip(clips, clips[1:]):
        assert e1 <= s2 + 1e-6, "two caption groups visible at once"
    # Contiguous cues must not blink: gap must be tiny
    assert clips[1][0] - clips[0][1] <= 0.05


def test_captions_hard_cut_between_contiguous_cues():
    cues = [SrtCue(1, 0.0, 2.0, "một"), SrtCue(2, 2.0, 4.0, "hai")]
    html_text = _build_captions_scene_html(1080, 1920, 10.0, cues, "card_warm", voice_offset=0.4)
    # The first cue is followed immediately by the second: no fade-out tween for it
    assert 'tl.to("#cap-in-0", { opacity: 0' not in html_text
    # The last cue still fades out normally
    assert 'tl.to("#cap-in-1", { opacity: 0' in html_text


def test_captions_escape_html():
    cues = [SrtCue(1, 0.0, 2.0, "<script>alert(1)</script>")]
    html_text = _build_captions_scene_html(1920, 1080, 5.0, cues, "serif_calm")
    assert "<script>alert" not in html_text
    assert "&lt;script&gt;" in html_text


def test_root_index_uses_requested_fps():
    html24 = _build_root_index_html(1080, 1920, 10.0, False, "assets/bgm.wav", 0.14, fps=24)
    assert 'data-fps="24"' in html24
    html30 = _build_root_index_html(1080, 1920, 10.0, True, "assets/bgm.wav", 0.14, fps=30)
    assert 'data-fps="30"' in html30
    assert 'id="bgm"' in html30


@pytest.mark.parametrize("mode", ["synth_meditation", "synth_rain"])
def test_ambient_bgm_length_and_peak(mode):
    wav, sr = synthesize_ambient_bgm(4.0, mode=mode, sr=8000)
    assert sr == 8000
    assert len(wav) == 4 * 8000
    assert float(np.max(np.abs(wav))) == pytest.approx(0.75, abs=1e-3)
    # Fade-in starts at silence
    assert abs(float(wav[0])) < 1e-6


def test_render_estimate_scales_with_quality_and_learns(monkeypatch):
    import vieneu_utils.hyperframes_video as hv

    monkeypatch.setattr(hv, "_RENDER_FACTORS", {"draft": 4.0, "looks": 5.0, "delivery": 7.0})
    assert hv.estimate_render_seconds(10, "draft") < hv.estimate_render_seconds(10, "looks")
    assert hv.estimate_render_seconds(10, "looks") < hv.estimate_render_seconds(10, "delivery")
    # A faster-than-expected render pulls the draft factor down (EMA)
    hv.record_render_speed(10.0, "draft", hv._RENDER_OVERHEAD_SEC + 20.0)  # measured factor 2.0
    assert hv._RENDER_FACTORS["draft"] == pytest.approx(3.0)
    # Garbage measurements are ignored
    hv.record_render_speed(0.1, "draft", 5.0)
    hv.record_render_speed(10.0, "unknown", 50.0)
    assert hv._RENDER_FACTORS["draft"] == pytest.approx(3.0)


def test_format_eta():
    from vieneu_utils.hyperframes_video import format_eta

    assert format_eta(42) == "42s"
    assert format_eta(125) == "2 phút 05s"


def test_short_labels_fit_dropdowns():
    from vieneu_utils.audio_postprocess import LOUDNESS_PRESETS, PAUSE_PROFILES
    from vieneu_utils.hyperframes_video import (
        ASPECT_PRESETS, BGM_PRESETS, CAPTION_STYLES, RENDER_QUALITIES, VISUAL_THEMES,
    )

    for table in (
        ASPECT_PRESETS, BGM_PRESETS, CAPTION_STYLES,
        RENDER_QUALITIES, VISUAL_THEMES, LOUDNESS_PRESETS, PAUSE_PROFILES,
    ):
        for label in table:
            assert len(label) <= 32, label


@pytest.mark.parametrize("mode", ["synth_meditation", "synth_rain"])
def test_long_ambient_bgm_seamless_and_nan_free(mode):
    # 45s spans >2 loop tiles (20s each): verify no NaN and smooth boundary at t=20s
    sr = 44100
    wav, _ = synthesize_ambient_bgm(45.0, mode=mode, sr=sr)
    assert len(wav) == 45 * sr
    assert not np.any(np.isnan(wav))
    seam = 20 * sr
    # Sample-to-sample step across the 20s tile seam must match normal interior slope (no click)
    max_interior_step = float(np.max(np.abs(np.diff(wav[seam - 500 : seam]))))
    seam_step = abs(float(wav[seam]) - float(wav[seam - 1]))
    assert seam_step <= max_interior_step * 1.25 + 1e-4


def test_preflight_reports_missing_cli_and_browser(monkeypatch):
    import vieneu_utils.hyperframes_video as hv

    monkeypatch.setattr(hv, "resolve_hyperframes_cmd", lambda: ["npx", "hyperframes"])
    monkeypatch.setenv("HYPERFRAMES_BROWSER_PATH", "/nope/chromium")
    ok, msg = hv.check_hyperframes_ready()
    assert not ok
    assert "HyperFrames CLI" in msg and "/nope/chromium" in msg


def test_resolve_cmd_honours_env_override(monkeypatch):
    monkeypatch.setenv("HYPERFRAMES_CMD", "mycli --flag")
    assert resolve_hyperframes_cmd() == ["mycli", "--flag"]


def test_resolve_hyperframes_workers_scales_with_cpu_and_ram(monkeypatch):
    from vieneu_utils.hyperframes_video import resolve_hyperframes_workers

    monkeypatch.delenv("HYPERFRAMES_WORKERS", raising=False)
    # 8-core laptop with plenty of free RAM -> 4 workers
    assert resolve_hyperframes_workers(cpu_count=8, total_ram_mb=16000, avail_ram_mb=3500) == "4"
    # 8-core laptop with ~1.8 GB free RAM -> still 4 workers
    assert resolve_hyperframes_workers(cpu_count=8, total_ram_mb=16000, avail_ram_mb=1840) == "4"
    # Tight free RAM (~1.1 GB) -> throttles down to 2 workers to prevent swap thrashing
    assert resolve_hyperframes_workers(cpu_count=8, total_ram_mb=16000, avail_ram_mb=1100) == "2"
    # Small 1-2 GB cloud container -> pins to 1 worker
    assert resolve_hyperframes_workers(cpu_count=8, total_ram_mb=1024, avail_ram_mb=800) == "1"
    # Explicit env override wins
    monkeypatch.setenv("HYPERFRAMES_WORKERS", "6")
    assert resolve_hyperframes_workers(cpu_count=2, total_ram_mb=4096, avail_ram_mb=900) == "6"
    monkeypatch.setenv("HYPERFRAMES_WORKERS", "auto")
    assert resolve_hyperframes_workers(cpu_count=4, total_ram_mb=8192, avail_ram_mb=4000) == "auto"


def test_compute_render_timeouts_never_shorter_than_estimate(monkeypatch):
    from vieneu_utils.hyperframes_video import compute_render_timeouts, estimate_render_seconds

    monkeypatch.delenv("HYPERFRAMES_STALL_TIMEOUT_SEC", raising=False)
    monkeypatch.delenv("HYPERFRAMES_MAX_TIMEOUT_SEC", raising=False)

    for dur in (78.7, 300.0):
        est = estimate_render_seconds(dur, "looks")
        stall_sec, wall_sec = compute_render_timeouts(dur, fps=30, quality_flag="looks")
        assert stall_sec == pytest.approx(180.0)
        assert wall_sec >= max(1800.0, est * 4.0)

    monkeypatch.setenv("HYPERFRAMES_STALL_TIMEOUT_SEC", "240")
    monkeypatch.setenv("HYPERFRAMES_MAX_TIMEOUT_SEC", "3600")
    s2, w2 = compute_render_timeouts(60.0, fps=30, quality_flag="looks")
    assert s2 == pytest.approx(240.0) and w2 == pytest.approx(3600.0)


def test_render_stall_watchdog_aborts_frozen_process(tmp_path, monkeypatch):
    import io
    import soundfile as sf
    import vieneu_utils.hyperframes_video as hv

    wav_path = tmp_path / "voice.wav"
    sf.write(str(wav_path), np.zeros(8000, dtype=np.float32), 8000)

    monkeypatch.setenv("HYPERFRAMES_STALL_TIMEOUT_SEC", "0.2")
    monkeypatch.setenv("HYPERFRAMES_WORKERS", "3")
    monkeypatch.setattr(hv, "resolve_hyperframes_cmd", lambda: ["fake-hf"])

    def _fake_run(args, **kwargs):
        class _Res:
            returncode = 0
            stdout = ""
            stderr = ""
        if "init" in args:
            os.makedirs(args[args.index("init") + 1], exist_ok=True)
        return _Res()

    class _FrozenPopen:
        def __init__(self, args, **kwargs):
            assert "--workers" in args and args[args.index("--workers") + 1] == "3"
            self.pid = 999999
            self.returncode = None
            r_fd, w_fd = os.pipe()
            self._w_fd = w_fd
            self.stdout = io.open(r_fd, "r", encoding="utf-8")

        def poll(self):
            return self.returncode

        def wait(self, timeout=None):
            return 0

    def _fake_kill(proc):
        proc.returncode = -9
        try:
            os.close(proc._w_fd)
        except OSError:
            pass

    import os
    monkeypatch.setattr(hv.subprocess, "run", _fake_run)
    monkeypatch.setattr(hv.subprocess, "Popen", _FrozenPopen)
    monkeypatch.setattr(hv, "_kill_process_tree", _fake_kill)

    msgs = [
        status
        for _mp4, status, _proj in hv.render_hyperframes_mp4(
            str(wav_path),
            None,
            bgm_label="🔇 Không nhạc nền",
            output_dir=str(tmp_path / "out"),
        )
    ]
    assert any("⚡ 3 luồng" in m for m in msgs)
    assert "bị treo" in msgs[-1] and "đứng im" in msgs[-1]
