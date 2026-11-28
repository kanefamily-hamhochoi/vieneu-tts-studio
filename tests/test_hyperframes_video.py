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
    from vieneu_utils.hyperframes_video import (
        ASPECT_PRESETS, BGM_PRESETS, CAPTION_STYLES, RENDER_QUALITIES, VISUAL_THEMES,
    )

    for table in (ASPECT_PRESETS, BGM_PRESETS, CAPTION_STYLES, RENDER_QUALITIES, VISUAL_THEMES):
        for label in table:
            assert len(label) <= 32, label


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
