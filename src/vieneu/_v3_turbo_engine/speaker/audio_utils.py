"""Audio helpers for the speaker encoder (fbank front-end)."""
from __future__ import annotations

from typing import Union
import numpy as np

try:
    import kaldi_native_fbank as knf
    HAS_KNF = True
except ImportError:
    HAS_KNF = False

try:
    import soxr
    HAS_SOXR = True
except ImportError:
    HAS_SOXR = False


def high_quality_resample(x: np.ndarray, orig_sr: int, target_sr: int) -> np.ndarray:
    if orig_sr == target_sr:
        return x.astype(np.float32)
    if HAS_SOXR:
        return soxr.resample(x, orig_sr, target_sr).astype(np.float32)
    try:
        import torch
        import torchaudio.functional as AF
        t = torch.as_tensor(x, dtype=torch.float32)
        out = AF.resample(
            t,
            orig_freq=orig_sr,
            new_freq=target_sr,
            lowpass_filter_width=64,
            rolloff=0.95,
            resampling_method="sinc_interp_kaiser",
        )
        return out.cpu().numpy().astype(np.float32)
    except Exception as e:
        raise RuntimeError(
            f"Cần `soxr` (hoặc `torchaudio`) để resample audio từ {orig_sr} sang {target_sr} Hz."
        ) from e


def extract_fbank(
    waveform: Union[np.ndarray, "torch.Tensor"],
    *,
    sample_rate: int,
    n_mels: int = 80,
    dither: float = 0.0,
    mean_norm: bool = False,
) -> np.ndarray:
    if not isinstance(waveform, np.ndarray):
        try:
            waveform = waveform.cpu().numpy()
        except AttributeError:
            waveform = np.asarray(waveform)

    wav = np.asarray(waveform, dtype=np.float32)
    if wav.ndim == 2:
        wav = wav.mean(axis=0) if wav.shape[0] > 1 else wav[0]
    elif wav.ndim != 1:
        raise ValueError(
            f"FBank expects a 1D or 2D waveform, got shape {tuple(wav.shape)}."
        )

    if HAS_KNF:
        opts = knf.FbankOptions()
        opts.frame_opts.samp_freq = sample_rate
        opts.frame_opts.dither = dither
        opts.mel_opts.num_bins = n_mels

        fbank = knf.OnlineFbank(opts)
        fbank.accept_waveform(sample_rate, wav)
        fbank.input_finished()
        n = fbank.num_frames_ready
        if n == 0:
            return np.zeros((0, n_mels), dtype=np.float32)
        feats = np.stack([fbank.get_frame(i) for i in range(n)]).astype(np.float32)
        if mean_norm and len(feats) > 0:
            feats = feats - feats.mean(axis=0, keepdims=True)
        return feats

    # Fallback to torchaudio if knf is not installed
    try:
        import torch
        import torchaudio.compliance.kaldi as Kaldi
        t_wav = torch.as_tensor(wav).unsqueeze(0)
        features = Kaldi.fbank(
            t_wav,
            num_mel_bins=n_mels,
            sample_frequency=sample_rate,
            dither=dither,
        )
        if mean_norm:
            features = features - features.mean(dim=0, keepdim=True)
        return features.cpu().numpy().astype(np.float32)
    except ImportError as e:
        raise RuntimeError(
            "Cần cài đặt `kaldi-native-fbank` (khuyến nghị cho CPU) hoặc `torch` + `torchaudio` để trích xuất speaker fbank."
        ) from e
