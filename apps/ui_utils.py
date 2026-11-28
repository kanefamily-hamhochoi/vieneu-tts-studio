import os
import time
import gc
import sys
import uuid
import tempfile
import gradio as gr
import soundfile as sf
from functools import lru_cache
from typing import Optional

# Dedicated directory for generated audio files (auto-cleaned to prevent disk buildup)
TEMP_AUDIO_DIR = os.path.join(tempfile.gettempdir(), "vieneu_tts_outputs")
os.makedirs(TEMP_AUDIO_DIR, exist_ok=True)


def cleanup_old_temp_files(max_age_seconds: int = 3600) -> None:
    """Remove generated WAV/SRT/MP4 files and temp video dirs older than `max_age_seconds`."""
    try:
        import shutil
        now = time.time()
        for name in os.listdir(TEMP_AUDIO_DIR):
            path = os.path.join(TEMP_AUDIO_DIR, name)
            try:
                age = now - os.path.getmtime(path)
                if os.path.isfile(path) and age > max_age_seconds:
                    os.remove(path)
                elif os.path.isdir(path) and name.startswith("hf_video_") and age > max_age_seconds * 2:
                    shutil.rmtree(path, ignore_errors=True)
            except OSError:
                pass
    except Exception:
        pass


def save_temp_wav(wav, sr: int, prefix: str = "vieneu", subtype: str = "PCM_16") -> str:
    """Save waveform to a clean 16-bit PCM WAV file and prune stale outputs."""
    cleanup_old_temp_files()
    os.makedirs(TEMP_AUDIO_DIR, exist_ok=True)
    filename = f"{prefix}_{int(time.time())}_{uuid.uuid4().hex[:6]}.wav"
    out_path = os.path.join(TEMP_AUDIO_DIR, filename)
    sf.write(out_path, wav, sr, subtype=subtype)
    return out_path


def save_temp_srt(srt_content: str, prefix: str = "vieneu_sub") -> Optional[str]:
    """Save UTF-8 `.srt` subtitle file alongside generated audio."""
    if not srt_content or not srt_content.strip():
        return None
    cleanup_old_temp_files()
    os.makedirs(TEMP_AUDIO_DIR, exist_ok=True)
    filename = f"{prefix}_{int(time.time())}_{uuid.uuid4().hex[:6]}.srt"
    out_path = os.path.join(TEMP_AUDIO_DIR, filename)
    with open(out_path, "w", encoding="utf-8") as f:
        f.write(srt_content)
    return out_path


def format_text_stats(text: str, max_chars: int = 256) -> str:
    """Return a concise HTML status line showing character/word count and chunk estimate."""
    t = (text or "").strip()
    chars = len(t)
    words = len(t.split()) if t else 0
    chunks = max(1, (chars + max(1, int(max_chars)) - 1) // max(1, int(max_chars))) if chars else 0
    return f'<div class="text-stats-bar">📝 {chars:,} ký tự · {words:,} từ · ~{chunks} đoạn xử lý</div>'


def _format_duration(seconds: float) -> str:
    seconds = max(0, int(round(seconds)))
    minutes, secs = divmod(seconds, 60)
    hours, minutes = divmod(minutes, 60)
    if hours:
        return f"{hours}h {minutes}m {secs}s"
    if minutes:
        return f"{minutes}m {secs}s"
    return f"{secs}s"


def _split_estimate_status(status: str) -> tuple[str, str]:
    if not isinstance(status, str):
        return status, ""

    estimate_marker = " | Ước tính còn lại: "
    if estimate_marker in status:
        status_text, estimate_text = status.split(" | ", 1)
        if status.endswith("...") and not status_text.endswith("..."):
            status_text += "..."
        return status_text, estimate_text.rstrip(". ")

    if ("batch mẫu:" in status or "trung bình batch:" in status) and "ước tính còn lại:" in status:
        start = status.find("(")
        end = status.rfind(")")
        if start != -1 and end != -1 and end > start:
            status_text = status[:start].strip()
            estimate_text = status[start + 1:end].replace(", ", "\n")
            return status_text, estimate_text

    return status, ""


def _extract_progress(status: str) -> tuple[str, int, int] | None:
    if not isinstance(status, str):
        return None

    for marker, label in (("Đang xử lý batch ", "batch"), ("Đang xử lý đoạn ", "đoạn")):
        if marker not in status:
            continue

        progress_text = status.split(marker, 1)[1].split(" ", 1)[0].strip(".")
        if "/" not in progress_text:
            return None

        current_text, total_text = progress_text.split("/", 1)
        try:
            current = int(current_text)
            total = int(total_text)
        except ValueError:
            return None

        if current > 0 and total > 0:
            return label, current, total

    return None


def wrap_with_estimate(synthesize_fn):
    def wrapper(*args):
        previous_progress_time = None
        total_unit_duration = 0.0
        completed_units = 0

        for item in synthesize_fn(*args):
            if len(item) == 3:
                audio_path, status, srt_path = item
            else:
                audio_path, status = item
                srt_path = None

            status_text, estimate_text = _split_estimate_status(status)

            if not estimate_text:
                progress = _extract_progress(status_text)
                if progress:
                    unit_label, current, total = progress
                    now = time.time()
                    if previous_progress_time is not None:
                        total_unit_duration += now - previous_progress_time
                        completed_units += 1
                    previous_progress_time = now

                    if completed_units == 0:
                        estimate_text = f"Đang đo thời gian {unit_label} đầu tiên..."
                    else:
                        average_unit_duration = total_unit_duration / completed_units
                        estimated_total = average_unit_duration * total
                        estimated_remaining = average_unit_duration * max(0, total - current + 1)
                        estimate_text = (
                            f"Ước tính còn lại: {_format_duration(estimated_remaining)}\n"
                            f"Tổng dự kiến: {_format_duration(estimated_total)}"
                        )

            yield audio_path, status_text, estimate_text, srt_path
    return wrapper


def cleanup_gpu_memory():
    """Aggressively cleanup GPU memory (CUDA, MPS, XPU)."""
    if "torch" in sys.modules:
        import torch
        if hasattr(torch, "cuda") and torch.cuda.is_available():
            torch.cuda.empty_cache()
            torch.cuda.synchronize()
        if hasattr(torch, "backends") and hasattr(torch.backends, "mps") and torch.backends.mps.is_available():
            torch.mps.empty_cache()
        if hasattr(torch, "xpu") and torch.xpu.is_available():
            torch.xpu.empty_cache()
            torch.xpu.synchronize()
    gc.collect()


@lru_cache(maxsize=32)
def get_ref_text_cached(text_path: str) -> str:
    """Cache reference text loading."""
    with open(text_path, "r", encoding="utf-8") as f:
        return f.read()


def on_codec_change(codec: str, current_mode: str):
    is_onnx = "onnx" in (codec or "").lower()
    if is_onnx and current_mode == "custom_mode":
        return gr.update(visible=False), gr.update(selected="preset_mode"), "preset_mode"
    return gr.update(visible=not is_onnx), gr.update(), current_mode


def validate_audio_duration(audio_path):
    if not audio_path:
        return gr.update(visible=False, value="")
    try:
        info = sf.info(audio_path)
        dur = info.duration
        if 2.5 <= dur <= 8.5:
            html = (
                f'<div class="status-badge success-badge">'
                f'✨ <b>Mẫu âm thanh chuẩn:</b> {dur:.1f}s (độ dài vàng 3–8s). Giọng clone sẽ đạt độ tự nhiên và trung thực cao nhất.'
                f'</div>'
            )
            return gr.update(value=html, visible=True)
        elif dur < 2.5:
            html = (
                f'<div class="status-badge warning-badge">'
                f'⚠️ <b>Audio hơi ngắn:</b> {dur:.1f}s (dưới 2.5s). Nên chọn mẫu từ 3–8s để mô hình nắm bắt đầy đủ ngữ điệu.'
                f'</div>'
            )
            return gr.update(value=html, visible=True)
        else:
            html = (
                f'<div class="status-badge info-badge">'
                f'ℹ️ <b>Audio dài:</b> {dur:.1f}s. Hệ thống sẽ tự động lấy đoạn đầu (~8s) để nhân bản giọng.'
                f'</div>'
            )
            return gr.update(value=html, visible=True)
    except Exception as e:
        return gr.update(
            value=f'<div class="status-badge warning-badge">⚠️ Không thể đọc file âm thanh: {e}</div>',
            visible=True
        )


def on_custom_id_change(model_id):
    if model_id and "lora" in model_id.lower():
        if "0.3" in model_id:
            base_model = "VieNeu-TTS-0.3B (GPU)"
        else:
            base_model = "VieNeu-TTS (GPU)"
        return (
            gr.update(visible=True, value=base_model),
            gr.update(),
            gr.update(),
        )

    return (
        gr.update(visible=False),
        gr.update(),
        gr.update(),
    )
