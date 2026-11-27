import subprocess
import pytest
from pathlib import Path
from unittest.mock import patch
import numpy as np

from vieneu.cpp import CppVieNeuTTS, _resolve_asset_path


def test_resolve_asset_path_explicit(tmp_path):
    custom = tmp_path / "custom.bin"
    custom.write_text("test")
    path = _resolve_asset_path(str(custom), "DUMMY_ENV", "dummy/rel", "Asset", required=True)
    assert path == str(custom)


def test_resolve_asset_path_explicit_not_found():
    with pytest.raises(FileNotFoundError, match="Asset was not found at explicitly provided path"):
        _resolve_asset_path("/non/existent/custom/path/999.bin", "DUMMY_ENV", "dummy/rel", "Asset", required=True)


def test_resolve_asset_path_env(monkeypatch, tmp_path):
    env_file = tmp_path / "env_asset.bin"
    env_file.write_text("test")
    monkeypatch.setenv("TEST_ASSET_ENV", str(env_file))
    path = _resolve_asset_path(None, "TEST_ASSET_ENV", "dummy/rel", "Asset", required=True)
    assert path == str(env_file)


def test_resolve_asset_path_env_not_found(monkeypatch):
    monkeypatch.setenv("TEST_ASSET_ENV", "/non/existent/env/path.bin")
    with pytest.raises(FileNotFoundError, match="Asset was not found at TEST_ASSET_ENV"):
        _resolve_asset_path(None, "TEST_ASSET_ENV", "dummy/rel", "Asset", required=True)


def test_resolve_asset_path_missing_required():
    with pytest.raises(ValueError, match="Asset was not found"):
        _resolve_asset_path(None, "NON_EXISTENT_ENV_VAR_12345", "non/existent/path/999.bin", "Asset", required=True)


def test_resolve_asset_path_missing_optional():
    path = _resolve_asset_path(None, "NON_EXISTENT_ENV_VAR_12345", "non/existent/path/999.bin", "Asset", required=False)
    assert path is None


def test_cpp_vieneu_tts_init_defaults(tmp_path):
    bin_file = tmp_path / "audiocpp_cli"
    bin_file.write_text("fake bin")
    model_file = tmp_path / "model.gguf"
    model_file.write_text("fake model")
    sample_file = tmp_path / "sample.wav"
    sample_file.write_text("fake wav")

    tts = CppVieNeuTTS(
        binary_path=str(bin_file),
        model_path=str(model_file),
        default_ref_audio=str(sample_file),
        threads=8,
        timeout=45.0,
    )
    assert tts.binary_path == str(bin_file)
    assert tts.model_path == str(model_file)
    assert tts.default_ref_audio == str(sample_file)
    assert tts.threads == 8
    assert tts.timeout == pytest.approx(45.0)
    assert tts.sample_rate == 48000


def test_resolve_voice_sample_voice(tmp_path):
    bin_file = tmp_path / "audiocpp_cli"
    bin_file.write_text("bin")
    model_file = tmp_path / "model.gguf"
    model_file.write_text("model")

    tts = CppVieNeuTTS(
        binary_path=str(bin_file),
        model_path=str(model_file),
    )
    # "Bình" exists in assets/samples
    resolved = tts._resolve_voice(voice="Bình")
    assert "Bình" in Path(resolved).stem
    assert Path(resolved).suffix == ".wav"


def test_resolve_voice_unknown_raises(tmp_path):
    bin_file = tmp_path / "audiocpp_cli"
    bin_file.write_text("bin")
    model_file = tmp_path / "model.gguf"
    model_file.write_text("model")

    tts = CppVieNeuTTS(
        binary_path=str(bin_file),
        model_path=str(model_file),
    )
    with pytest.raises(ValueError, match="is not a bundled sample audio for C\\+\\+ backend"):
        tts._resolve_voice(voice="NonExistentVoiceXYZ")


def test_resolve_voice_ref_audio_not_found(tmp_path):
    bin_file = tmp_path / "audiocpp_cli"
    bin_file.write_text("bin")
    model_file = tmp_path / "model.gguf"
    model_file.write_text("model")

    tts = CppVieNeuTTS(
        binary_path=str(bin_file),
        model_path=str(model_file),
    )
    with pytest.raises(FileNotFoundError, match="Reference audio file not found"):
        tts._resolve_voice(ref_audio="/non/existent/ref.wav")


@patch("vieneu.cpp.sf.read")
@patch("vieneu.cpp.phonemize_text_with_emotions")
@patch("subprocess.run")
def test_cpp_vieneu_tts_infer_success(mock_run, mock_phonemize, mock_sf_read, tmp_path):
    mock_phonemize.return_value = "s i n c h a o"
    mock_sf_read.return_value = (np.zeros(48000, dtype=np.float32), 48000)

    bin_file = tmp_path / "audiocpp_cli"
    bin_file.write_text("bin")
    model_file = tmp_path / "model.gguf"
    model_file.write_text("model")
    dummy_ref = tmp_path / "ref.wav"
    dummy_ref.write_text("dummy audio")

    tts = CppVieNeuTTS(
        binary_path=str(bin_file),
        model_path=str(model_file),
        default_ref_audio=str(dummy_ref),
    )

    audio = tts.infer("Xin chào", apply_watermark=False)
    assert isinstance(audio, np.ndarray)
    assert len(audio) == 48000

    mock_run.assert_called_once()
    cmd = mock_run.call_args[0][0]
    kwargs = mock_run.call_args[1]

    assert cmd[0] == str(bin_file)
    assert "--model" in cmd and cmd[cmd.index("--model") + 1] == str(model_file)
    assert "--text" in cmd and cmd[cmd.index("--text") + 1] == "s i n c h a o"
    assert "--voice-ref" in cmd and cmd[cmd.index("--voice-ref") + 1] == str(dummy_ref)
    assert "--reference-text" not in cmd
    assert kwargs.get("timeout") == pytest.approx(60.0)


@patch("vieneu.cpp.sf.read")
@patch("vieneu.cpp.phonemize_text_with_emotions")
@patch("subprocess.run")
def test_cpp_vieneu_tts_infer_chunking(mock_run, mock_phonemize, mock_sf_read, tmp_path):
    mock_phonemize.return_value = "chunk phonemes"
    mock_sf_read.return_value = (np.ones(24000, dtype=np.float32), 48000)

    bin_file = tmp_path / "audiocpp_cli"
    bin_file.write_text("bin")
    model_file = tmp_path / "model.gguf"
    model_file.write_text("model")
    dummy_ref = tmp_path / "ref.wav"
    dummy_ref.write_text("dummy audio")

    tts = CppVieNeuTTS(
        binary_path=str(bin_file),
        model_path=str(model_file),
        default_ref_audio=str(dummy_ref),
    )

    long_text = "Câu thứ nhất rất dài ở đây. Câu thứ hai tiếp tục xuất hiện. Câu thứ ba tiếp tục theo sau."
    audio = tts.infer(long_text, max_chars=30, apply_watermark=False)

    assert isinstance(audio, np.ndarray)
    assert mock_run.call_count >= 2
    assert len(audio) > 24000


@patch("vieneu.cpp.phonemize_text_with_emotions")
@patch("subprocess.run")
def test_cpp_vieneu_tts_infer_timeout(mock_run, mock_phonemize, tmp_path):
    mock_phonemize.return_value = "s i n c h a o"
    mock_run.side_effect = subprocess.TimeoutExpired(cmd=["audiocpp_cli"], timeout=10.0)

    bin_file = tmp_path / "audiocpp_cli"
    bin_file.write_text("bin")
    model_file = tmp_path / "model.gguf"
    model_file.write_text("model")
    dummy_ref = tmp_path / "ref.wav"
    dummy_ref.write_text("dummy audio")

    tts = CppVieNeuTTS(
        binary_path=str(bin_file),
        model_path=str(model_file),
        default_ref_audio=str(dummy_ref),
        timeout=10.0,
    )

    with pytest.raises(RuntimeError, match=r"C\+\+ TTS execution timed out after 10.0 seconds."):
        tts.infer("Xin chào")
