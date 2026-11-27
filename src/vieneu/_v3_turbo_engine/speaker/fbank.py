from __future__ import annotations

from typing import Union
import numpy as np

from .audio_utils import extract_fbank, high_quality_resample

_SPEAKER_FBANK_SAMPLE_RATE = 16000
_SPEAKER_FBANK_N_MELS = 80
_SPEAKER_FBANK_MEAN_NORM = True
_SPEAKER_FBANK_DITHER = 0.0


def extract_speaker_fbank(
    waveform: Union[np.ndarray, "torch.Tensor"],
    *,
    sample_rate: int,
) -> np.ndarray:
    if not isinstance(waveform, np.ndarray):
        try:
            waveform = waveform.cpu().numpy()
        except AttributeError:
            waveform = np.asarray(waveform)

    wav = np.asarray(waveform, dtype=np.float32)
    if sample_rate != _SPEAKER_FBANK_SAMPLE_RATE:
        wav = high_quality_resample(
            wav,
            orig_sr=sample_rate,
            target_sr=_SPEAKER_FBANK_SAMPLE_RATE,
        )
    return extract_fbank(
        wav,
        sample_rate=_SPEAKER_FBANK_SAMPLE_RATE,
        n_mels=_SPEAKER_FBANK_N_MELS,
        dither=_SPEAKER_FBANK_DITHER,
        mean_norm=_SPEAKER_FBANK_MEAN_NORM,
    )
