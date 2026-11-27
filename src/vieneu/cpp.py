import logging
import os
import subprocess
import tempfile
from pathlib import Path
from typing import Any, List, Optional, Union
import numpy as np
import soundfile as sf

from .base import BaseVieneuTTS
from vieneu_utils.phonemize_text import (
    phonemize_text_with_emotions,
    normalize_to_chunks_v3_with_gaps,
)
from vieneu_utils.core_utils import join_audio_chunks, gaps_to_silence

logger = logging.getLogger("Vieneu")

# Shared literals defined as module-level constants to avoid duplication
CLI_REL_PATH = "audio.cpp/build/linux-cpu-release/bin/audiocpp_cli"
MODEL_REL_PATH = "audio.cpp/models/VieNeu-TTS-v3-Turbo/model.gguf"
REF_AUDIO_REL_PATH = "audio.cpp/assets/resources/sample.wav"


def _resolve_asset_path(
    explicit_path: Optional[Union[str, Path]],
    env_var: str,
    rel_path: str,
    asset_name: str,
    required: bool = True,
    error_instructions: str = "",
) -> Optional[str]:
    """Helper to resolve asset paths cleanly while avoiding code duplication."""
    if explicit_path is not None:
        p = Path(explicit_path)
        if not p.exists():
            raise FileNotFoundError(
                f"{asset_name} was not found at explicitly provided path: {explicit_path}"
            )
        return str(p)

    env_path = os.environ.get(env_var)
    if env_path:
        p = Path(env_path)
        if not p.exists():
            raise FileNotFoundError(f"{asset_name} was not found at {env_var}: {env_path}")
        return str(p)

    possible_roots = [Path.cwd()]
    try:
        repo_root = Path(__file__).resolve().parents[2]
        possible_roots.append(repo_root)
    except IndexError:
        pass

    for root in possible_roots:
        p = root / rel_path
        if p.exists():
            return str(p)

    if required:
        raise ValueError(
            f"{asset_name} was not found in default paths.\n"
            f"Please either:\n"
            f"1. Provide `{asset_name.lower().replace(' ', '_')}` explicitly during initialization.\n"
            f"2. Set the environment variable `{env_var}` to point to it.\n"
            f"{error_instructions}"
        )
    return None


class CppVieNeuTTS(BaseVieneuTTS):
    """
    C++ Backend wrapper for VieNeu-TTS v3 Turbo.
    Invokes the compiled `audiocpp_cli` binary under the hood for highly optimized,
    lightweight, and torch-free generation on Linux.
    """

    def __init__(
        self,
        model_path: Optional[Union[str, Path]] = None,
        binary_path: Optional[Union[str, Path]] = None,
        threads: int = 4,
        timeout: float = 60.0,
        default_ref_audio: Optional[Union[str, Path]] = None,
        **kwargs: Any,
    ):
        super().__init__()
        self.binary_path = _resolve_asset_path(
            binary_path,
            "VIENEU_CPP_BINARY_PATH",
            CLI_REL_PATH,
            "C++ CLI binary `audiocpp_cli`",
            required=True,
            error_instructions=(
                "3. Clone and build the C++ model runner:\n"
                "   git clone https://github.com/0xShug0/audio.cpp.git\n"
                "   cd audio.cpp && ./scripts/build_linux.sh --backend cpu --target audiocpp_cli"
            ),
        )
        self.model_path = _resolve_asset_path(
            model_path,
            "VIENEU_CPP_MODEL_PATH",
            MODEL_REL_PATH,
            "GGUF model file",
            required=True,
            error_instructions="3. Download the GGUF weights to `audio.cpp/models/VieNeu-TTS-v3-Turbo/model.gguf`.",
        )
        self.default_ref_audio = _resolve_asset_path(
            default_ref_audio or kwargs.get("default_ref_audio"),
            "VIENEU_CPP_REF_AUDIO",
            REF_AUDIO_REL_PATH,
            "Default reference audio",
            required=False,
        )
        self.threads = threads
        self.timeout = timeout
        self.sample_rate = 48000

    def _resolve_voice(
        self,
        voice: Optional[Union[str, dict]] = None,
        ref_audio: Optional[Union[str, Path]] = None,
    ) -> str:
        """Resolve the reference audio WAV path from ref_audio or preset voice."""
        if ref_audio is not None:
            p = Path(ref_audio)
            if not p.is_file():
                raise FileNotFoundError(f"Reference audio file not found: {ref_audio}")
            return str(p)

        if voice is not None:
            if isinstance(voice, (str, Path)):
                voice_str = str(voice)
                # 1. Direct path check
                if Path(voice_str).is_file():
                    return str(Path(voice_str))

                # 2. Match against bundled sample voices in assets/samples
                samples_dir = self.assets_dir / "samples"
                if samples_dir.exists():
                    v_clean = voice_str.strip().lower()
                    for f in samples_dir.glob("*.wav"):
                        f_stem = f.stem.lower()
                        if v_clean == f_stem or f_stem.startswith(v_clean) or v_clean in f_stem:
                            return str(f)

                available = (
                    [f.stem.split()[0] for f in samples_dir.glob("*.wav")]
                    if samples_dir.exists()
                    else []
                )
                raise ValueError(
                    f"Voice '{voice}' is not a bundled sample audio for C++ backend. "
                    f"Available bundled sample voices: {available}. "
                    f"Alternatively, provide a path to a WAV file via `ref_audio`."
                )
            elif isinstance(voice, dict):
                for k in ("ref_audio", "audio_path", "wav_path"):
                    if k in voice and voice[k] and Path(voice[k]).is_file():
                        return str(Path(voice[k]))
                raise ValueError(
                    "Dict voice for C++ backend must specify an existing WAV file under "
                    "'ref_audio' or 'audio_path'."
                )
            else:
                raise TypeError(f"Invalid type for voice: {type(voice)}")

        if self.default_ref_audio:
            return str(self.default_ref_audio)

        raise ValueError("Must provide either a default reference audio or pass it via `ref_audio` / `voice`.")

    def infer(
        self,
        text: str,
        ref_audio: Optional[Union[str, Path]] = None,
        voice: Optional[Union[str, dict]] = None,
        temperature: float = 0.8,
        subtalker_temperature: float = 0.8,
        apply_watermark: bool = True,
        timeout: Optional[float] = None,
        max_chars: int = 256,
        **kwargs: Any,
    ) -> np.ndarray:
        """
        Run inference using the C++ backend.

        Text is normalized into chunks with natural gaps to prevent context overflow.
        Audio chunks are synthesized and concatenated.

        Optional speaker embedding: If `<ref_audio>.emb.txt` exists alongside `ref_audio`,
        it is passed via `--request-option speaker_embedding_file=...` to accelerate inference.
        """
        audio_ref = self._resolve_voice(voice=voice, ref_audio=ref_audio)
        eff_timeout = timeout if timeout is not None else self.timeout

        chunks, gaps = normalize_to_chunks_v3_with_gaps(text, max_chars=max_chars)
        if not chunks:
            return np.array([], dtype=np.float32)

        wavs: List[np.ndarray] = []
        for chunk in chunks:
            # 1. Run the phonemizer on the text chunk
            phonemes = phonemize_text_with_emotions(chunk)

            # 2. Build secure temporary output file (CWE-377 / CWE-379)
            fd, temp_out = tempfile.mkstemp(suffix=".wav")
            try:
                # Close file descriptor so subprocess can write to it
                os.close(fd)

                # 3. Construct and execute the CLI call
                cmd = [
                    self.binary_path,
                    "--task", "tts",
                    "--family", "vietneu_tts",
                    "--model", self.model_path,
                    "--backend", "cpu",
                    "--voice-ref", str(audio_ref),
                    "--text", phonemes,
                    "--temperature", str(temperature),
                    "--request-option", f"subtalker_temperature={subtalker_temperature}",
                    "--threads", str(self.threads),
                    "--out", temp_out,
                ]

                ref_emb = Path(str(audio_ref) + ".emb.txt")
                if ref_emb.exists():
                    cmd.extend(["--request-option", f"speaker_embedding_file={ref_emb}"])

                subprocess.run(
                    cmd,
                    check=True,
                    stdout=subprocess.PIPE,
                    stderr=subprocess.PIPE,
                    timeout=eff_timeout,
                )

                # 4. Load the generated audio output and verify sample rate
                chunk_audio, sr = sf.read(temp_out, dtype="float32")
                if sr != self.sample_rate:
                    logger.warning(
                        f"Expected sample rate {self.sample_rate} but C++ binary emitted {sr}. "
                        "Updating sample rate to match output."
                    )
                    self.sample_rate = sr
                wavs.append(chunk_audio)
            except subprocess.TimeoutExpired as e:
                raise RuntimeError(f"C++ TTS execution timed out after {eff_timeout} seconds.") from e
            except subprocess.CalledProcessError as e:
                stderr_output = e.stderr.decode(errors="replace") if e.stderr else ""
                raise RuntimeError(f"C++ TTS execution failed: {stderr_output}") from e
            finally:
                if os.path.exists(temp_out):
                    try:
                        os.remove(temp_out)
                    except OSError:
                        pass

        # 5. Join chunks with natural silence gaps
        final_wav = join_audio_chunks(wavs, self.sample_rate, silence_ps=gaps_to_silence(gaps))
        return self._apply_watermark(final_wav) if apply_watermark else final_wav

    def infer_batch(self, texts: List[str], **kwargs: Any) -> List[np.ndarray]:
        return [self.infer(t, **kwargs) for t in texts]
