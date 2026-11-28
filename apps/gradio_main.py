import sys
import io
import os as _os

# Ensure local `src/` takes precedence over any older site-packages install
_SRC_DIR = _os.path.join(_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__))), "src")
if _SRC_DIR not in sys.path:
    sys.path.insert(0, _SRC_DIR)

if sys.platform == "win32":
    try:
        sys.stdout.reconfigure(encoding="utf-8")
        sys.stderr.reconfigure(encoding="utf-8")
    except Exception:
        sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")
        sys.stderr = io.TextIOWrapper(sys.stderr.buffer, encoding="utf-8", errors="replace")

import gradio as gr
print("⏳ Đang khởi động VieNeu-TTS... Vui lòng chờ...")
import soundfile as sf
import re
import tempfile
from vieneu import Vieneu
import os
import time
import numpy as np
import queue
import threading
import yaml
import uuid
from vieneu_utils.core_utils import join_audio_chunks, env_bool, get_silence_duration_v2, gaps_to_silence
from vieneu_utils.phonemize_text import phonemize_to_chunks, normalize_to_chunks, normalize_to_chunks_v3, normalize_to_chunks_v3_with_gaps
# PuncNormalizer = sea_g2p.Normalizer luôn bật punc_norm=True.
from vieneu_utils.phonemize_text import PuncNormalizer as Normalizer
import gc

# PDF text extraction is imported lazily inside extract_text_from_pdf() to save RAM at startup.
HAS_FITZ = None
fitz = None

from apps.ui_utils import (
    TEMP_AUDIO_DIR,
    save_temp_wav,
    save_temp_srt,
    format_text_stats,
    _format_duration,
    _split_estimate_status,
    wrap_with_estimate,
    cleanup_gpu_memory,
    get_ref_text_cached,
    on_codec_change,
    validate_audio_duration,
    on_custom_id_change
)
from vieneu_utils.audio_postprocess import (
    DEFAULT_LOUDNESS_PRESET,
    LOUDNESS_PRESETS,
    PAUSE_PROFILES,
    apply_pronunciation_overrides,
    assemble_segments_audio,
    build_srt_from_segments,
    master_audio_loudness,
    parse_script_with_smart_pauses,
    resolve_loudness_preset,
)
from vieneu_utils.hyperframes_video import (
    ASPECT_PRESETS,
    BGM_PRESETS,
    CAPTION_STYLES,
    PREVIEW_SECONDS,
    RENDER_QUALITIES,
    VISUAL_THEMES,
    check_hyperframes_ready,
    compute_render_timeouts,
    estimate_render_seconds,
    format_eta,
    launch_hyperframes_preview,
    render_hyperframes_mp4,
    resolve_hyperframes_workers,
)


def _preview_script_excerpt(text: str, max_chars: int = 90) -> str:
    """Opening of a script for the 5s preview: whole sentences up to ~`max_chars`."""
    text = (text or "").strip()
    if len(text) <= max_chars:
        return text
    head = text[: max_chars + 60]
    cut = max(head.rfind(p, 0, max_chars + 60) for p in (". ", "! ", "? ", "...", "…", "\n"))
    if cut < 20:
        cut = max_chars
    return head[: cut + 1].strip()
from apps.ui_constants import (
    theme,
    css,
    head_html,
    STUDIO_TAB_NAV_HTML,
    DEFAULT_TEXT_GPU,
    DEFAULT_TEXT_TURBO,
    DEFAULT_TEXT_V3
)

# --- CONSTANTS & CONFIG ---
CONFIG_PATH = os.path.join(os.path.dirname(os.path.dirname(__file__)), "config.yaml")
try:
    with open(CONFIG_PATH, "r", encoding="utf-8") as f:
        _config = yaml.safe_load(f) or {}
except Exception as e:
    raise RuntimeError(f"Không thể đọc config.yaml: {e}")

BACKBONE_CONFIGS = _config.get("backbone_configs", {})
CODEC_CONFIGS = _config.get("codec_configs", {})

# Refilter and Simplify Configs per requirements
HAS_GPU = False
try:
    import torch
    HAS_GPU = torch.cuda.is_available() or (sys.platform == "darwin" and torch.backends.mps.is_available())
except ImportError:
    pass

filtered_backbones = {}

# VieNeu-TTS v3 Turbo (early access) — PyTorch, runs on both CPU and GPU.
if not HAS_GPU:
    filtered_backbones["VieNeu-TTS-v3-Turbo (int8)"] = {
        "repo": "pnnbao-ump/VieNeu-TTS-v3-Turbo",
        "precision": "int8",
        "supports_streaming": False,
        "description": "🆕 v3 Turbo (int8) — 48kHz, TỐI ƯU CHO CPU: nhanh nhất (backbone nén int8, ~3x/frame, nhẹ 4x). Khuyến nghị cho máy CPU. Giọng mặc định dùng speaker token; Voice Cloning clone từ audio mẫu; tag cảm xúc [cười]/[hắng giọng]/[thở dài] (thử nghiệm)."
    }
filtered_backbones["VieNeu-TTS-v3-Turbo"] = {
    "repo": "pnnbao-ump/VieNeu-TTS-v3-Turbo",
    "precision": "fp32",
    "supports_streaming": False,
    "description": (
        "🆕 v3 Turbo — 48kHz. Giọng mặc định dùng speaker token (ổn định hơn); Voice Cloning "
        "clone từ audio mẫu; tag cảm xúc [cười]/[hắng giọng]/[thở dài] (thử nghiệm)."
        + ("" if HAS_GPU else " Trên CPU đây là bản chất-lượng-tối-đa (chậm hơn bản int8).")
    )
}

# GPU-only extras. On GPU the default is VieNeu-TTS-v2 (GPU); v3 Turbo stays the
# default (and only option) on CPU machines (the v2/v1 GGUF CPU builds were removed).
if HAS_GPU:
    filtered_backbones["VieNeu-TTS-v2 (GPU)"] = {
        "repo": "pnnbao-ump/VieNeu-TTS-v2",
        "supports_streaming": False,
        "description": "VieNeu-TTS Version 2 - hỗ trợ song ngữ (Anh-Việt) và chế độ podcast"
    }
    filtered_backbones["VieNeu-TTS (GPU)"] = {
        "repo": "pnnbao-ump/VieNeu-TTS",
        "supports_streaming": False,
        "description": "VieNeu-TTS Version 1 - ổn định, production-ready"
    }

BACKBONE_CONFIGS = filtered_backbones

filtered_codecs = {
    "NeuCodec (Distill)": {
        "repo": "neuphonic/distill-neucodec",
        "description": "Codec mặc định cho model GPU",
        "use_preencoded": False
    },
    "NeuCodec (ONNX)": {
        "repo": "neuphonic/neucodec-onnx-decoder-int8",
        "description": "Codec siêu nhẹ, tối ưu cho CPU (ONNX)",
        "use_preencoded": False
    },
    "VieNeu-Codec": {
        "repo": "pnnbao-ump/VieNeu-Codec",
        "description": "Codec tối ưu cho Turbo v2 (ONNX)",
        "use_preencoded": False
    }
}
CODEC_CONFIGS = filtered_codecs

_text_settings = _config.get("text_settings", {})
MAX_CHARS_PER_CHUNK = _text_settings.get("max_chars_per_chunk", 256)
MAX_TOTAL_CHARS_STREAMING = _text_settings.get("max_total_chars_streaming", 3000)

if not BACKBONE_CONFIGS or not CODEC_CONFIGS:
    raise ValueError("config.yaml thiếu backbone_configs hoặc codec_configs")

# --- 1. MODEL CONFIGURATION ---
# Global model instance
tts = None
current_backbone = None
current_codec = None
model_loaded = False
using_lmdeploy = False
PRESET_VOICES_CACHE = []  # List of all voices (tuples or strings)
CONV_VOICES_CACHE = []    # Filtered list for conversation (podcast=True)
MAX_SPEAKERS = 8          # Max concurrent speakers in conversation tab
_LOAD_LOCK = threading.Lock()

# Normalizer (module-level singleton)
_text_normalizer = Normalizer()

def get_available_devices() -> list[str]:
    """Get list of available devices for current platform."""
    devices = ["Auto", "CPU"]
    
    try:
        import torch
        if sys.platform == "darwin" and torch.backends.mps.is_available():
            devices.append("MPS")
        elif torch.cuda.is_available():
            devices.append("CUDA")
    except ImportError:
        pass

    return devices

# Studio-wide default narrator: the saved cloned voice, when the loaded model has it.
PREFERRED_DEFAULT_VOICE = os.getenv("VIENEU_DEFAULT_VOICE", "Nam truyền cảm đã nhân bản")


def _pick_default_voice(voices, fallback=None):
    """Return PREFERRED_DEFAULT_VOICE if present in `voices` (ids or (label, id) tuples)."""
    ids = [v[1] if isinstance(v, tuple) else v for v in (voices or [])]
    if PREFERRED_DEFAULT_VOICE in ids:
        return PREFERRED_DEFAULT_VOICE
    return fallback if fallback in ids else (ids[0] if ids else fallback)


def _supports_cloning(backbone_choice: str) -> bool:
    """Voice Cloning availability by model.

    v3+ clones directly from a sample audio; VieNeu-TTS-v2 (GPU) clones from
    audio plus a reference transcript. v1 and the CPU/Turbo builds stay
    preset-only.
    """
    c = (backbone_choice or "").lower()
    return "v3" in c or c == "vieneu-tts-v2 (gpu)"

def get_model_status_message() -> str:
    """Reconstruct status message from global state"""
    global model_loaded, tts, using_lmdeploy, current_backbone, current_codec
    if not model_loaded or tts is None:
        return "⏳ Đang khởi tạo mô hình VieNeu-TTS... Vui lòng chờ trong giây lát."

    cb = current_backbone or ""
    if "v3" in cb.lower():
        backend_tag = getattr(tts, "backend", "onnx")
        if backend_tag == "onnx":
            prec = "int8" if "int8" in cb.lower() else "fp32"
            return f"🟢 **Sẵn sàng** · **{cb}** · ONNX Runtime ({prec}, CPU) · 48kHz"
        return f"🟢 **Sẵn sàng** · **{cb}** · PyTorch (GPU) · 48kHz"

    if "v2-Turbo" in cb:
        backend_name = "⚡ Turbo (v2)"
    elif using_lmdeploy:
        backend_name = "🚀 LMDeploy (Optimized)"
    else:
        backend_name = "📦 Standard"

    try:
        import torch
        has_mps = torch.backends.mps.is_available()
        has_cuda = torch.cuda.is_available()
    except Exception:
        has_mps = has_cuda = False

    device_info = "GPU (CUDA)" if (using_lmdeploy or "CUDA" in cb or has_cuda) else ("MPS (Metal)" if has_mps else "CPU")

    if "v2-Turbo" in cb:
        codec_device = "GPU/MPS" if (has_cuda or has_mps) else "CPU"
    elif "ONNX" in (current_codec or ""):
        codec_device = "CPU"
    else:
        codec_device = "GPU/MPS" if (has_cuda or has_mps) else "CPU"

    opt_info = ""
    if using_lmdeploy and hasattr(tts, "get_optimization_stats"):
        stats = tts.get_optimization_stats()
        opt_info = (
            f"\n\n🔧 Tối ưu hóa: Triton {'✅' if stats['triton_enabled'] else '❌'} · "
            f"Max Batch: {stats.get('max_batch_size', 'N/A')} · "
            f"Cache: {stats['cached_references']} giọng"
        )

    return (
        f"🟢 **Sẵn sàng!** · 🦜 Model: **{cb}** ({device_info}) · "
        f"🔧 Backend: {backend_name} · 🎵 Codec: {current_codec} ({codec_device}){opt_info}"
    )

def restore_ui_state():
    """Update UI components based on persistence"""
    global model_loaded
    msg = get_model_status_message()
    return (
        msg, 
        gr.update(interactive=model_loaded), # btn_generate
        gr.update(interactive=model_loaded), # btn_generate_conv
        gr.update(interactive=False)         # btn_stop
    )

def should_use_lmdeploy(backbone_choice: str, device_choice: str) -> bool:
    """Determine if we should use LMDeploy backend."""
    # LMDeploy not supported on macOS
    if sys.platform == "darwin":
        return False

    # GGUF, v2-Turbo và v3 Turbo đều KHÔNG dùng LMDeploy (v3 là PyTorch, có engine riêng).
    bc = backbone_choice.lower()
    if "gguf" in bc or "v2-turbo" in bc or "v3" in bc:
        return False
    
    try:
        import torch
        if device_choice == "Auto":
            has_gpu = torch.cuda.is_available()
        elif device_choice == "CUDA":
            has_gpu = torch.cuda.is_available()
        else:
            has_gpu = False
        return has_gpu
    except ImportError:
        return False

def load_model(backbone_choice: str, codec_choice: str, device_choice: str, 
               force_lmdeploy: bool, custom_model_id: str = "", custom_base_model: str = "", 
               custom_hf_token: str = ""):
    """Load model with optimizations and max batch size control"""
    global tts, current_backbone, current_codec, model_loaded, using_lmdeploy, PRESET_VOICES_CACHE, CONV_VOICES_CACHE
    lmdeploy_error_reason = None
    
    # Helper for slot updates (initially no change)
    slot_no_updates = [gr.update()] * MAX_SPEAKERS

    # Fast path: if model is already loaded with the same configuration, avoid reloading
    if model_loaded and tts is not None and current_backbone == backbone_choice and current_codec == codec_choice:
        print(f"✨ Model '{backbone_choice}' already loaded in memory, restoring ready state.")
        success_msg = get_model_status_message()
        voices = PRESET_VOICES_CACHE
        default_v = _pick_default_voice(voices, getattr(tts, "_default_voice", None))
        voice_update = gr.update(choices=voices, value=default_v, interactive=True)
        tab_p = gr.update(visible=True)
        tab_c = gr.update(visible=_supports_cloning(backbone_choice))
        tab_sel = gr.update()
        mode_state = gr.update()
        is_v2 = (backbone_choice == "VieNeu-TTS-v2 (GPU)" or backbone_choice == "VieNeu-TTS-v2 (CPU)")
        is_v3_conv = "v3" in (backbone_choice or "").lower()
        conv_tab_update = gr.update(visible=is_v2 or is_v3_conv)
        slot_updates = [gr.update(choices=CONV_VOICES_CACHE)] * MAX_SPEAKERS
        yield (
            success_msg,
            gr.update(interactive=True),  # btn_generate_clone
            gr.update(interactive=True),  # btn_generate_preset
            gr.update(interactive=True),  # btn_generate_conv
            gr.update(interactive=True),  # btn_load
            gr.update(interactive=False), # btn_stop
            voice_update,
            tab_p, tab_c, tab_sel, mode_state,
            conv_tab_update,
            *slot_updates
        )
        return

    model_loaded = False # Ensure we don't try to use a half-loaded model

    yield (
        "⏳ Đang tải model với tối ưu hóa... Lưu ý: Quá trình này sẽ tốn thời gian. Vui lòng kiên nhẫn.",
        gr.update(interactive=False), # btn_generate_clone
        gr.update(interactive=False), # btn_generate_preset
        gr.update(interactive=False), # btn_generate_conv
        gr.update(interactive=False), # btn_load
        gr.update(interactive=False), # btn_stop
        gr.update(), # voice_select
        gr.update(), gr.update(), gr.update(), gr.update(), # tab_p, tab_c, tab_sel, mode_state
        gr.update(), # conv_tab
        *slot_no_updates
    )
    
    try:
        # Cleanup before loading new model
        if tts is not None:
            tts = None # Reset instead of del to avoid NameError if load fails
            cleanup_gpu_memory()
        
        # Prepare Backbone Config/Repo
        custom_loading = False
        is_merged_lora = False

        if backbone_choice == "Custom Model":
            custom_loading = True
            if not custom_model_id or not custom_model_id.strip():
                yield (
                    "❌ Lỗi: Vui lòng nhập Model ID cho Custom Model.",
                    gr.update(interactive=False), gr.update(interactive=False), gr.update(interactive=False), gr.update(interactive=True), gr.update(interactive=False), gr.update(),
                    gr.update(), gr.update(), gr.update(), gr.update(),
                    gr.update(), # conv_tab
                    *slot_no_updates
                )
                return

            # Check if it is a LoRA to merge
            if "lora" in custom_model_id.lower():
                # Merging mode
                print(f"🔄 Detected LoRA in name. preparing merge with base: {custom_base_model}")
                if custom_base_model not in BACKBONE_CONFIGS:
                    yield (
                        f"❌ Lỗi: Base Model '{custom_base_model}' không hợp lệ.",
                        gr.update(interactive=False), gr.update(interactive=False), gr.update(interactive=False), gr.update(interactive=True), gr.update(interactive=False),
                        gr.update(), gr.update(), gr.update(), gr.update(), gr.update(),
                        gr.update(), # conv_tab
                        *slot_no_updates
                    )
                    return
                
                base_config = BACKBONE_CONFIGS[custom_base_model]
                backbone_config = {
                    "repo": base_config["repo"], # Load base first
                    "supports_streaming": base_config["supports_streaming"],
                    "description": f"Custom Merged: {custom_model_id} + {custom_base_model}"
                }
                is_merged_lora = True
            else:
                # Normal custom model
                backbone_config = {
                    "repo": custom_model_id.strip(),
                    "supports_streaming": False, # Assume false for unknown
                    "description": f"Custom Model: {custom_model_id}"
                }
        else:
            backbone_config = BACKBONE_CONFIGS[backbone_choice]
            
        codec_config = CODEC_CONFIGS[codec_choice]
        use_lmdeploy = False
        
        # Override LMDeploy if custom
        if custom_loading:
             if "gguf" in backbone_config['repo'].lower() or "v2-turbo" in backbone_config['repo'].lower():
                 # GGUF must use Standard/Turbo backend
                 use_lmdeploy = False
             elif is_merged_lora:
                 # LoRA can use LMDeploy if we merge first (checked logic below) or Standard
                 use_lmdeploy = force_lmdeploy and should_use_lmdeploy(custom_base_model, device_choice)
             else:
                 # Full custom model (e.g. finetune)
                 use_lmdeploy = force_lmdeploy and should_use_lmdeploy("VieNeu-TTS (GPU)", device_choice) # Assume GPU compatible?
        # Use LMDeploy only if Force LMDeploy is set and the model is compatible
        # NOTE: For VieNeu-v2-Turbo, we handle LMDeploy inside TurboGPUVieNeuTTS class, 
        # so we set use_lmdeploy = False here to avoid generic FastVieNeuTTS loading.
        # NOTE: For custom_loading, the block above already decided use_lmdeploy correctly
        # (e.g. False for GGUF repos). Do NOT override that decision here.
        if "v2-Turbo" in backbone_choice or "v3" in backbone_choice.lower():
             # v2-Turbo có LMDeploy riêng trong class; v3 Turbo là PyTorch (engine riêng,
             # không bao giờ dùng LMDeploy) — bỏ qua FastVieNeuTTS generic.
             should_use_generic_fast = False
        elif custom_loading:
             should_use_generic_fast = False  # already handled above per repo name
        else:
             should_use_generic_fast = force_lmdeploy and should_use_lmdeploy(backbone_choice, device_choice)
             
        if should_use_generic_fast:
            use_lmdeploy = True
        
        if use_lmdeploy:
            lmdeploy_error_reason = None
            print(f"🚀 Using LMDeploy backend with optimizations")
            
            backbone_device = "cuda"
            
            if "ONNX" in codec_choice:
                codec_device = "cpu"
            else:
                try:
                    import torch
                    codec_device = "cuda" if torch.cuda.is_available() else "cpu"
                except ImportError:
                    codec_device = "cpu"
            
            # Special handling for Custom LoRA + LMDeploy -> Merge & Save
            target_backbone_repo = backbone_config["repo"]
            
            if custom_loading and is_merged_lora:
                safe_name = custom_model_id.strip().replace("/", "_").replace("\\", "_").replace(":", "")
                cache_dir = os.path.join(os.path.dirname(os.path.dirname(__file__)), "merged_models_cache", safe_name)
                target_backbone_repo = os.path.abspath(cache_dir)
                
                # Check if already merged (and voices.json exists)
                if not os.path.exists(cache_dir) or not os.path.exists(os.path.join(cache_dir, "vocab.json")):
                    print(f"🔄 Merging LoRA for LMDeploy optimization: {cache_dir}")
                    if os.path.exists(cache_dir):
                        print("   ⚠️ Detected incomplete cache, rebuilding...")
                    yield (
                         f"⏳ Đang merge và lưu model LoRA để tối ưu cho LMDeploy (thao tác này chỉ chạy một lần)...",
                         gr.update(interactive=False), # btn_generate_clone
                         gr.update(interactive=False), # btn_generate_preset
                         gr.update(interactive=False), # btn_generate_conv
                         gr.update(interactive=False), # btn_load
                         gr.update(interactive=False), # btn_stop
                         gr.update(),
                         gr.update(), gr.update(), gr.update(), gr.update(),
                         gr.update(), # conv_tab
                         *slot_no_updates
                    )
                    
                    try:
                        # Use GPU for merging if available for speed
                        # We use the Base Model specified
                        from vieneu.standard import VieNeuTTS
                        base_repo = BACKBONE_CONFIGS[custom_base_model]["repo"]
                        merge_device = "cuda" if torch.cuda.is_available() else "cpu"
                        
                        print(f"   • Loading base: {base_repo} ({merge_device})")
                        temp_tts = VieNeuTTS(
                            backbone_repo=base_repo,
                            backbone_device=merge_device, 
                            codec_repo=codec_config["repo"],
                            codec_device="cpu", # Codec unused for merging, keep on CPU
                            hf_token=custom_hf_token
                        )
                        
                        print(f"   • Loading Adapter: {custom_model_id}")
                        temp_tts.load_lora_adapter(custom_model_id.strip(), hf_token=custom_hf_token)
                        
                        print(f"   • Merging...")
                        if hasattr(temp_tts.backbone, "merge_and_unload"):
                            temp_tts.backbone = temp_tts.backbone.merge_and_unload()
                        
                        print(f"   • Saving to cache: {cache_dir}")
                        temp_tts.backbone.save_pretrained(cache_dir)
                        temp_tts.tokenizer.save_pretrained(cache_dir)
                        
                        # Fix for LMDeploy: Explicitly save legacy tokenizer files (vocab.json, merges.txt)
                        # because LMDeploy/Transformers might default to slow tokenizer if fast one has issues,
                        # and save_pretrained on fast tokenizer sometimes omits legacy files.
                        try:
                            print("   • Ensuring legacy tokenizer files...")
                            from transformers import AutoTokenizer
                            slow_tokenizer = AutoTokenizer.from_pretrained(base_repo, use_fast=False)
                            slow_tokenizer.save_pretrained(cache_dir)
                        except Exception as e:
                            print(f"   ⚠️ Warning: Could not save slow tokenizer files: {e}")

                        # Save voices.json to cache directory so FastVieNeuTTS can find it
                        print(f"   • Saving voices definition...")
                        import json
                        voices_json_path = os.path.join(cache_dir, "voices.json")
                        voices_content = {
                             "meta": { "note": "Automatically generated during LoRA merge" },
                             "default_voice": temp_tts._default_voice,
                             "presets": temp_tts._preset_voices
                        }
                        with open(voices_json_path, 'w', encoding='utf-8') as f:
                             json.dump(voices_content, f, ensure_ascii=False, indent=2)

                        del temp_tts
                        cleanup_gpu_memory()
                        print("   ✅ Merge & Save successfully!")
                        
                    except Exception as e:
                        import traceback
                        traceback.print_exc()
                        raise RuntimeError(f"Failed to merge & save LoRA for LMDeploy: {e}")

            print(f"📦 Loading optimized model...")
            print(f"   Backbone: {target_backbone_repo} on {backbone_device}")
            print(f"   Codec: {codec_config['repo']} on {codec_device}")
            print(f"   Triton: Enabled")
            
            try:
                from vieneu.fast import FastVieNeuTTS
                tts = FastVieNeuTTS(
                    backbone_repo=target_backbone_repo,
                    backbone_device=backbone_device,
                    codec_repo=codec_config["repo"],
                    codec_device=codec_device,
                    memory_util=0.3,
                    tp=1,
                    enable_prefix_caching=False,
                    enable_triton=True,
                    hf_token=custom_hf_token
                )
                using_lmdeploy = True
                
                # Legacy caching removed
                print(f"   ✅ Optimized backend initialized")
                
            except Exception as e:
                import traceback
                traceback.print_exc()
                
                error_str = str(e)
                if "$env:CUDA_PATH" in error_str:
                    lmdeploy_error_reason = "Không tìm thấy biến môi trường CUDA_PATH. Vui lòng cài đặt NVIDIA GPU Computing Toolkit."
                else:
                    lmdeploy_error_reason = f"{error_str}"
                
                yield (
                    f"⚠️ LMDeploy Init Error: {lmdeploy_error_reason}. Đang loading model với backend mặc định - tốc độ chậm hơn so với lmdeploy...",
                    gr.update(interactive=False),
                    gr.update(interactive=False),
                    gr.update(interactive=False),
                    gr.update(interactive=False),
                    gr.update(interactive=False),
                    gr.update(),
                    gr.update(), gr.update(), gr.update(), gr.update(),
                    gr.update(), # conv_tab
                    *slot_no_updates
                )
                time.sleep(1)
                use_lmdeploy = False
                using_lmdeploy = False
        
        if not use_lmdeploy:
            print(f"📦 Using original backend")

            if device_choice == "Auto":
                repo_lower = backbone_config['repo'].lower()
                is_gguf_backbone = "gguf" in repo_lower

                if is_gguf_backbone:
                    # GGUF backbones (llama-cpp-python): Metal on Mac, CUDA on Windows/Linux
                    if sys.platform == "darwin":
                        backbone_device = "gpu"  # llama-cpp-python uses Metal via n_gpu_layers
                    else:
                        try:
                            import torch
                            backbone_device = "gpu" if torch.cuda.is_available() else "cpu"
                        except ImportError:
                            backbone_device = "cpu"
                else:
                    # PyTorch backbones (Standard, Turbo GPU): use native torch device
                    try:
                        import torch
                        if sys.platform == "darwin":
                            backbone_device = "mps" if torch.backends.mps.is_available() else "cpu"
                        else:
                            backbone_device = "cuda" if torch.cuda.is_available() else "cpu"
                    except ImportError:
                        backbone_device = "cpu"

                # Codec device
                if "ONNX" in codec_choice:
                    codec_device = "cpu"
                else:
                    try:
                        import torch
                        if sys.platform == "darwin":
                            codec_device = "mps" if torch.backends.mps.is_available() else "cpu"
                        else:
                            codec_device = "cuda" if torch.cuda.is_available() else "cpu"
                    except ImportError:
                        codec_device = "cpu"

            elif device_choice == "MPS":
                backbone_device = "mps"
                codec_device = "mps" if "ONNX" not in codec_choice else "cpu"

            else:
                backbone_device = device_choice.lower()
                codec_device = device_choice.lower()

                if "ONNX" in codec_choice:
                    codec_device = "cpu"

            if "gguf" in backbone_config['repo'].lower() and backbone_device == "cuda":
                # Only Llama-cpp (GGUF) uses the 'gpu' string for CUDA
                backbone_device = "gpu"
            
            print(f"📦 Loading model...")
            print(f"   Backbone: {backbone_config['repo']} on {backbone_device}")
            print(f"   Codec: {codec_config['repo']} on {codec_device}")
            
            if "v3-Turbo" in backbone_choice:
                # VieNeu v3 Turbo. CPU → ONNX Runtime; GPU → PyTorch. The backend is
                # auto-selected from the device inside Vieneu(mode="v3turbo"); ONNX
                # graphs are fetched from the model repo's onnx/ subfolder.
                print("   🆕 Mode: v3 Turbo (CPU=ONNX / GPU=PyTorch)")
                # Map the app's device string to what the v3 engine understands.
                v3_device = "cpu" if str(backbone_device).lower() == "cpu" else "auto"
                # precision: "int8" (mặc định, subfolder onnx_int8) | "fp32" (onnx_update).
                # Chỉ ảnh hưởng đường CPU/ONNX; trên GPU dùng PyTorch nên bỏ qua.
                v3_precision = backbone_config.get("precision", "int8")
                print(f"   🎚️  Precision: {v3_precision}")
                tts = Vieneu(
                    mode="v3turbo",
                    backbone_repo=backbone_config["repo"],
                    device=v3_device,
                    precision=v3_precision,
                    hf_token=custom_hf_token,
                )
            elif "v2-Turbo" in backbone_choice:
                # VieNeu v2 Turbo uses the dedicated backend
                print("   ⚡ Mode: Turbo")
                mode = "turbo_gpu" if "GPU" in backbone_choice else "turbo"
                tts = Vieneu(
                    mode=mode,
                    backbone_repo=backbone_config["repo"],
                    decoder_repo=codec_config["repo"],
                    device=backbone_device,
                    backend="lmdeploy" if force_lmdeploy and "GPU" in backbone_choice else "standard",
                    hf_token=custom_hf_token
                )
            else:
                from vieneu.standard import VieNeuTTS
                tts = VieNeuTTS(
                    backbone_repo=backbone_config["repo"],
                    backbone_device=backbone_device,
                    codec_repo=codec_config["repo"],
                    codec_device=codec_device,
                    hf_token=custom_hf_token,
                    gguf_filename=backbone_config.get("gguf_filename")
                )

            # Perform LoRA Merge if needed (ONLY for Standard Backend)
            # For LMDeploy, we handled it above by saving to disk
            if is_merged_lora and custom_loading and not using_lmdeploy:
                yield (
                    f"🔄 Đang tải và merge LoRA adapter: {custom_model_id}...",
                    gr.update(interactive=False), gr.update(interactive=False), gr.update(interactive=False), gr.update(interactive=False), gr.update(interactive=False), gr.update(),
                    gr.update(), gr.update(), gr.update(), gr.update(),
                    gr.update(), # conv_tab
                    *slot_no_updates
                )
                try:
                    # 1. Load Adapter
                    tts.load_lora_adapter(custom_model_id.strip(), hf_token=custom_hf_token)
                    
                    # 2. Merge and Unload
                    # Check if backbone matches expected type for merge
                    if hasattr(tts, 'backbone') and hasattr(tts.backbone, 'merge_and_unload'):
                        print("   🔄 Merging LoRA into backbone...")
                        tts.backbone = tts.backbone.merge_and_unload()
                        
                        # Reset LoRA state so it behaves like a normal model
                        tts._lora_loaded = False 
                        tts._current_lora_repo = None
                        print("   ✅ Merged successfully!")
                    else:
                        print("   ⚠️ Warning: Model does not support merge_and_unload, keeping adapter active.")
                        
                except Exception as e:
                     raise RuntimeError(f"Failed to merge LoRA: {e}")

            using_lmdeploy = False
        
        current_backbone = backbone_choice
        current_codec = codec_choice
        model_loaded = True
        
        # Success message with optimization info
        backend_name = "🚀 LMDeploy (Optimized)" if using_lmdeploy else "📦 Standard"
        device_info = "cuda" if use_lmdeploy else (backbone_device if not use_lmdeploy else "N/A")
        
        streaming_support = "✅ Có" if backbone_config['supports_streaming'] else "❌ Không"
        preencoded_note = "\n⚠️ Codec này cần sử dụng pre-encoded codes (.pt files)" if codec_config['use_preencoded'] else ""
        
        opt_info = ""
        if using_lmdeploy and hasattr(tts, 'get_optimization_stats'):
            stats = tts.get_optimization_stats()
            opt_info = (
                f"\n\n🔧 Tối ưu hóa:"
                f"\n  • Triton: {'✅' if stats['triton_enabled'] else '❌'}"
                f"\n  • Max Batch Size (Default): {stats.get('max_batch_size', 'N/A')}"
                f"\n  • Reference Cache: {stats['cached_references']} voices"
                f"\n  • Prefix Caching: ❌"
            )
        
        warning_msg = ""
        if lmdeploy_error_reason:
             warning_msg = (
                 f"\n\n⚠️ **Cảnh báo:** Không thể kích hoạt LMDeploy (Optimized Backend) do lỗi sau:\n"
                 f"👉 {lmdeploy_error_reason}\n"
                 f"💡 Hệ thống đã tự động chuyển về chế độ Standard (chậm hơn)."
             )

        success_msg = get_model_status_message()
        if warning_msg:
            success_msg += warning_msg
            
        # Prepare voice update
        try:
            # Get voices with descriptions for UI from SDK
            voices = tts.list_preset_voices()
        except Exception:
            voices = []

        has_voices = len(voices) > 0
        
        if has_voices:
            default_v = tts._default_voice
            
            # Helper to get values list
            is_tuple = (len(voices) > 0 and isinstance(voices[0], tuple))
            voice_values = [v[1] for v in voices] if is_tuple else voices
            
            if not default_v and voice_values:
                 default_v = voice_values[0]

            # Ensure default_v is in the list and selected correctly
            if default_v and default_v not in voice_values:
                if is_tuple:
                    # Try to find a nice description if possible, else use ID
                    voices.append((default_v, default_v))
                else:
                    voices.append(default_v)
            
            # Sort voices by name/label, prioritizing saved voices (⭐) at the top
            if is_tuple:
                voices.sort(key=lambda x: (0 if "⭐" in str(x[0]) else 1, str(x[0])))
            else:
                voices.sort(key=lambda x: (0 if "⭐" in str(x) else 1, str(x)))

            default_v = _pick_default_voice(voices, default_v)
            voice_update = gr.update(choices=voices, value=default_v, interactive=True)

            PRESET_VOICES_CACHE = voices
            
            # Filter voices for conversation tab (podcast=True)
            # Handle both boolean True/False and string "True"/"False"
            def _check_podcast(v_id):
                val = tts._preset_voices.get(v_id, {}).get('podcast', True)
                if isinstance(val, str):
                    return val.strip().lower() == "true"
                return bool(val)

            CONV_VOICES_CACHE = [v for v in voices if _check_podcast(v[1] if isinstance(v, tuple) else v)]
            
            slot_dd_update = gr.update(choices=CONV_VOICES_CACHE)
            
            # Show Standard Tabs
            tab_p = gr.update(visible=True)
            tab_c = gr.update(visible=_supports_cloning(backbone_choice))
            # Don't yank the user off the tab they're on (e.g. the Video tab) when the
            # model finishes loading; only fall back to presets if cloning gets hidden.
            if _supports_cloning(backbone_choice):
                tab_sel = gr.update()
                mode_state = gr.update()
            else:
                tab_sel = gr.update(selected="preset_mode")
                mode_state = "preset_mode"
        else:
            # Missing voices.json case
            msg = "⚠️ Không tìm thấy file voices.json. Vui lòng dùng Tab Voice Cloning."
            voice_update = gr.update(choices=[msg], value=msg, interactive=False)
            slot_dd_update = gr.update(choices=[])
            
            # Show Preset Tab (to see message) and Custom Tab
            tab_p = gr.update(visible=True)
            tab_c = gr.update(visible=_supports_cloning(backbone_choice))
            tab_sel = gr.update(selected="preset_mode")
            mode_state = "preset_mode"

        # Conversation tab: available for v2 (sequential) and v3 Turbo (batched).
        is_v2 = (backbone_choice == "VieNeu-TTS-v2 (GPU)" or backbone_choice == "VieNeu-TTS-v2 (CPU)")
        is_v3_conv = "v3" in (backbone_choice or "").lower()
        conv_tab_update = gr.update(visible=is_v2 or is_v3_conv)

        # Update all MAX_SPEAKERS slot dropdowns
        slot_updates = [slot_dd_update] * MAX_SPEAKERS

        yield (
            success_msg,
            gr.update(interactive=True), # btn_generate_clone
            gr.update(interactive=True), # btn_generate_preset
            gr.update(interactive=True), # btn_generate_conv
            gr.update(interactive=True), # btn_load
            gr.update(interactive=False), # btn_stop
            voice_update,
            tab_p, tab_c, tab_sel, mode_state,
            conv_tab_update,
            *slot_updates
        )
        
    except Exception as e:
        import traceback
        traceback.print_exc()
        model_loaded = False
        using_lmdeploy = False

        if "$env:CUDA_PATH" in str(e):
            yield (
                "❌ Lỗi khi tải model: Không tìm thấy biến môi trường CUDA_PATH. Vui lòng cài đặt NVIDIA GPU Computing Toolkit (https://developer.nvidia.com/cuda/toolkit)",
                gr.update(interactive=False),
                gr.update(interactive=False),
                gr.update(interactive=False), # btn_generate_conv
                gr.update(interactive=True),  # btn_load
                gr.update(interactive=False), # btn_stop
                gr.update(), # voice_select
                gr.update(), gr.update(), gr.update(), gr.update(),
                gr.update(), # conv_tab
                *slot_no_updates
            )
        else: 
            yield (
                f"❌ Lỗi khi tải model: {str(e)}",
                gr.update(interactive=False),
                gr.update(interactive=False),
                gr.update(interactive=False),
                gr.update(interactive=True),
                gr.update(interactive=False),
                gr.update(),
                gr.update(), gr.update(), gr.update(), gr.update(),
                gr.update(), # conv_tab
                *slot_no_updates
            )


def resolve_voice_id(v_id: str) -> str:
    """Robustly resolve voice ID, handling both display labels and internal IDs."""
    if not v_id:
        return v_id
    
    global PRESET_VOICES_CACHE
    if not PRESET_VOICES_CACHE:
        return v_id
        
    for item in PRESET_VOICES_CACHE:
        if isinstance(item, (list, tuple)) and len(item) >= 2:
            label, value = item[0], item[1]
            if v_id == value or v_id == label:
                return value
        else:
            if v_id == item:
                return item
            
    return v_id

# --- 2. DATA & HELPERS ---

# Reading-style labels (UI) → model style keys (v3 Turbo only).
STYLE_LABEL_TO_KEY = {"Tự nhiên": "tu_nhien", "Tin tức": "tin_tuc", "Kể chuyện": "doc_truyen"}


def _resolve_loudness_targets(loudness_mode: str) -> tuple[float | None, float]:
    return resolve_loudness_preset(loudness_mode)


def synthesize_speech(text: str, voice_choice: str, custom_audio, custom_text: str,
                      mode_tab: str, generation_mode: str, use_batch: bool, max_batch_size_run: int,
                      temperature: float, max_chars_chunk: int,
                      style_choice: str = "Tự nhiên", denoise_ref: bool = True, session_id: str = None,
                      pause_sentence: float = 0.28, pause_ellipsis: float = 0.85,
                      pause_paragraph: float = 0.65, pause_section: float = 1.60,
                      loudness_mode: str = DEFAULT_LOUDNESS_PRESET,
                      pronunciation_rules: str = ""):
    """Synthesis with optimization support and max batch size control"""
    global tts, current_backbone, current_codec, model_loaded, using_lmdeploy
    
    _STOP_EVENT.clear()  # Reset for new generation
    
    if not model_loaded or tts is None:
        yield None, "⚠️ Vui lòng tải model trước!"
        return
    
    if not text or text.strip() == "":
        yield None, "⚠️ Vui lòng nhập văn bản!"
        return
    
    raw_text = text.strip()
    
    codec_config = CODEC_CONFIGS[current_codec]
    use_preencoded = codec_config['use_preencoded']
    
    
    # Setup Reference
    yield None, "📄 Đang xử lý Reference..."
    
    is_v3 = "v3" in (current_backbone or "").lower()
    style_key = STYLE_LABEL_TO_KEY.get(style_choice, "tu_nhien")
    v3_speaker_emb = None
    try:
        ref_codes = None
        ref_text_raw = ""
        v3_voice_token_id = None
        v_id = None

        if mode_tab == "preset_mode":
            if not voice_choice:
                raise ValueError("Vui lòng chọn giọng mẫu.")
            if "⚠️" in voice_choice:
                raise ValueError("Không có giọng mẫu khả dụng. Vui lòng chuyển sang Tab Voice Cloning.")

            # Use SDK method - handles caching and JSON internally
            v_id = resolve_voice_id(voice_choice)
            voice_data = tts.get_preset_voice(v_id)
            if is_v3:
                # v3 presets carry a speaker embedding + reference codes.
                v3_speaker_emb = voice_data['speaker_emb']
                ref_codes = voice_data.get('codes')
            else:
                ref_codes = voice_data['codes']
                ref_text_raw = voice_data.get('text', '')
                v3_voice_token_id = voice_data.get('reserved_id')

        elif mode_tab == "custom_mode":
            if custom_audio is None:
                raise ValueError("Vui lòng upload file Audio mẫu (Reference Audio)!")

            cb_lower = (current_backbone or "").lower()
            # Turbo v2 and v3 clone purely from audio → no reference transcript needed.
            needs_ref_text = "v2-turbo" not in cb_lower and "v3" not in cb_lower
            if needs_ref_text and (not custom_text or not custom_text.strip()):
                raise ValueError("Vui lòng nhập nội dung văn bản của Audio mẫu (Reference Text)!")

            ref_text_raw = custom_text.strip() if custom_text else ""
            if is_v3:
                # Enroll once: (optionally) denoise + trim ≤8s → speaker embedding + ref codes.
                v3_speaker_emb, ref_codes = tts.encode_reference(custom_audio, denoise=denoise_ref)
            else:
                ref_codes = tts.encode_reference(custom_audio)

        # Ensure numpy for inference
        if 'torch' in sys.modules:
            import torch
            if isinstance(ref_codes, torch.Tensor):
                ref_codes = ref_codes.cpu().numpy()

    except Exception as e:
        yield None, f"❌ Lỗi xử lý Reference Audio: {str(e)}"
        return
    
    # === STANDARD MODE ===
    if generation_mode == "Standard (Một lần)":
        # ============================ v3 TURBO BRANCH ========================
        # VieNeu-TTS v3 Turbo: split the text into chunks and run them through the
        # batched serving engine (vieneu.v3_turbo_serve) so multiple chunks share
        # each forward step (big GPU throughput win at Batch Size 32). Falls back
        # to single-utterance generation on CPU / 1 chunk / batching disabled.
        if "v3" in (current_backbone or "").lower():
            _t0 = time.time()
            yield None, "⏳ Đang phân tích kịch bản & ngắt nghỉ thông minh (v3 Turbo)...", None
            sr_v3 = getattr(tts, "sample_rate", 48000)
            srt_path_v3 = None
            lufs_badge = ""
            try:
                from vieneu_utils.phonemize_text import phonemize_text_with_emotions

                segments = parse_script_with_smart_pauses(
                    raw_text,
                    max_chars=max_chars_chunk,
                    sentence_pause=float(pause_sentence),
                    ellipsis_pause=float(pause_ellipsis),
                    paragraph_pause=float(pause_paragraph),
                    section_pause=float(pause_section),
                    honor_ellipsis=True,
                )
                if not segments:
                    yield None, "⚠️ Không tìm thấy nội dung văn bản hợp lệ để đọc.", None
                    return

                # Expand each ScriptSegment into normalized sub-chunks <= max_chars_chunk while tracking owner segment
                flat_chunks: list[str] = []
                chunk_owner: list[int] = []
                for seg_idx, seg in enumerate(segments):
                    tts_ready = apply_pronunciation_overrides(seg.tts_text, pronunciation_rules)
                    sub_norm = normalize_to_chunks_v3(tts_ready, max_chars=max_chars_chunk)
                    for sc in sub_norm:
                        if sc and sc.strip():
                            flat_chunks.append(sc)
                            chunk_owner.append(seg_idx)

                if not flat_chunks:
                    yield None, "⚠️ Không có câu thoại nào để tổng hợp.", None
                    return

                v3_bs = max(1, int(max_batch_size_run)) if use_batch else 1
                v3_engine_dev = getattr(getattr(tts, "engine", None), "device", None)
                v3_can_batch = (
                    v3_bs > 1 and len(flat_chunks) > 1
                    and v3_engine_dev is not None and v3_engine_dev.type == "cuda"
                )

                flat_wavs: list[np.ndarray] = []
                if v3_can_batch:
                    from vieneu.v3_turbo_serve import V3TurboBatchEngine
                    if getattr(tts, "_v3_batch_engine", None) is None:
                        tts._v3_batch_engine = V3TurboBatchEngine(tts.engine)
                    for i in range(0, len(flat_chunks), v3_bs):
                        if _STOP_EVENT.is_set():
                            yield None, "⏹️ Đã dừng tạo giọng nói.", None
                            return
                        group = flat_chunks[i:i + v3_bs]
                        yield None, f"⚡ v3 Turbo: lô {i // v3_bs + 1} ({len(group)} đoạn, batch size {v3_bs})...", None
                        reqs = [{"phonemes": phonemize_text_with_emotions(c), "speaker_emb": v3_speaker_emb,
                                 "ref_codes": ref_codes, "style": style_key, "use_ref_codes": True} for c in group]
                        flat_wavs.extend(tts._v3_batch_engine.generate_batch(
                            reqs, temperature=temperature, max_new_frames=300))
                else:
                    total_v3 = len(flat_chunks)
                    chunk_durations = []
                    last_t = time.time()
                    for i, chunk in enumerate(flat_chunks):
                        if _STOP_EVENT.is_set():
                            yield None, "⏹️ Đã dừng tạo giọng nói.", None
                            return
                        yield None, f"⏳ v3 Turbo: Đang xử lý đoạn {i + 1}/{total_v3}...", None
                        ph = phonemize_text_with_emotions(chunk)
                        chunk_wav = tts.engine.infer(
                            phonemes=ph, speaker_emb=v3_speaker_emb, ref_codes=ref_codes,
                            style=style_key, use_ref_codes=True,
                            temperature=temperature, max_new_frames=300)
                        now = time.time()
                        chunk_durations.append(now - last_t)
                        last_t = now
                        flat_wavs.append(chunk_wav if (chunk_wav is not None and len(chunk_wav) > 0) else np.zeros(0, dtype=np.float32))
                        done = i + 1
                        if done < total_v3:
                            avg = sum(chunk_durations) / len(chunk_durations)
                            eta = avg * (total_v3 - done)
                            yield None, (
                                f"⏳ v3 Turbo: Đã xong {done}/{total_v3} đoạn "
                                f"(ước tính còn lại: {_format_duration(eta)})... "
                                f"đang xử lý đoạn {done + 1}/{total_v3}"
                            ), None

                # Group sub-chunk waveforms back per ScriptSegment
                seg_wav_groups: list[list[np.ndarray]] = [[] for _ in segments]
                for w_item, owner_idx in zip(flat_wavs, chunk_owner):
                    if w_item is not None and len(w_item) > 0:
                        seg_wav_groups[owner_idx].append(w_item)

                seg_wavs: list[np.ndarray] = []
                for grp in seg_wav_groups:
                    if not grp:
                        seg_wavs.append(np.zeros(0, dtype=np.float32))
                    elif len(grp) == 1:
                        seg_wavs.append(grp[0])
                    else:
                        seg_wavs.append(join_audio_chunks(grp, sr=sr_v3, silence_p=0.06))

                wav, seg_timings = assemble_segments_audio(
                    seg_wavs, [s.pause_after for s in segments], sr=sr_v3
                )

                # Apply optional watermark BEFORE mastering so limiter guarantees zero clipping
                if wav is not None and len(wav) > 0 and hasattr(tts, "_apply_watermark"):
                    wav = tts._apply_watermark(wav)

                # Apply broadcast / TikTok loudness normalization & -1.5 dBTP anti-clipping limiter
                if wav is not None and len(wav) > 0:
                    yield None, "🎚️ Đang chuẩn hóa âm lượng & tạo phụ đề .SRT...", None
                    target_lufs, ceiling_db = _resolve_loudness_targets(loudness_mode)
                    wav, l_stats = master_audio_loudness(
                        wav, sr_v3, target_lufs=target_lufs, ceiling_db=ceiling_db
                    )
                    lufs_badge = f" · Âm lượng: {l_stats['output_lufs']} LUFS (Đỉnh {l_stats['peak_db']} dBFS)"
                    srt_text = build_srt_from_segments([s.raw_text for s in segments], seg_timings)
                    srt_path_v3 = save_temp_srt(srt_text, prefix="vieneu_v3")
            except Exception as e:
                yield None, f"❌ Lỗi tổng hợp (v3 Turbo): {str(e)}", None
                return
            if wav is None or len(wav) == 0:
                yield None, "❌ Không sinh được audio nào.", None
                return
            out_path_v3 = save_temp_wav(wav, sr_v3, prefix="vieneu_v3")
            _dt = time.time() - _t0
            _spd = f" · {len(wav)/sr_v3/_dt:.2f}x realtime" if _dt > 0 else ""
            yield out_path_v3, f"✅ Hoàn tất! (48kHz · {_dt:.1f}s{_spd}{lufs_badge})", srt_path_v3
            cleanup_gpu_memory()
            return
        # ========================== end v3 TURBO BRANCH ======================

        backend_name = "LMDeploy" if using_lmdeploy else "Standard"

        is_v2_turbo = "v2-Turbo" in (current_backbone or "")
        
        if is_v2_turbo:
            text_chunks = phonemize_to_chunks(raw_text, max_chars=max_chars_chunk)
        else:
            # Chia chunk SAU normalize: normalize cả văn bản trước rồi mới cắt theo
            # độ dài ĐÃ chuẩn hóa (tránh chunk phình quá max_chars khi norm mở rộng).
            text_chunks = normalize_to_chunks(raw_text, max_chars=max_chars_chunk)
            
        total_chunks = len(text_chunks)

        batch_info = " (Batch Mode)" if use_batch and using_lmdeploy and total_chunks > 1 else ""
        
        # Show batch size info
        batch_size_info = ""
        if use_batch and using_lmdeploy and hasattr(tts, 'max_batch_size'):
            batch_size_info = f" [Max batch: {tts.max_batch_size}]"
        
        yield None, f"🚀 Bắt đầu tổng hợp {backend_name}{batch_info}{batch_size_info} ({total_chunks} đoạn)..."
        
        all_wavs = []
        sr = 24000
        
        start_time = time.time()
        
        try:
            if is_v2_turbo:
                # Sequential processing with progress updates
                total_chunks = len(text_chunks)
                for i, chunk in enumerate(text_chunks):
                    if _STOP_EVENT.is_set():
                        yield None, "⏹️ Đã dừng tạo giọng nói."
                        return
                    yield None, f"⚡ Turbo v2: Đang xử lý đoạn {i+1}/{total_chunks}..."
                    
                    chunk_wav = tts.infer(
                        chunk.text, 
                        ref_codes=ref_codes, 
                        temperature=temperature,
                        max_chars=max_chars_chunk,
                        skip_normalize=True,
                        skip_phonemize=True
                    )
                    
                    if chunk_wav is not None and len(chunk_wav) > 0:
                        all_wavs.append(chunk_wav)
                        # Add silence between Gradio-level chunks for Turbo
                        if i < total_chunks - 1:
                            sil_dur = get_silence_duration_v2(chunk)
                            sil_wav = np.zeros(int(sr * sil_dur), dtype=np.float32)
                            all_wavs.append(sil_wav)
            
            # Use batch processing if enabled and using LMDeploy (for v1)
            elif use_batch and using_lmdeploy and hasattr(tts, 'infer_batch') and total_chunks > 1:
                # Process in mini-batches to allow cancellation between batches
                num_batches = (total_chunks + max_batch_size_run - 1) // max_batch_size_run
                total_batch_duration = 0.0
                completed_batches = 0
                
                for i in range(0, total_chunks, max_batch_size_run):
                    if _STOP_EVENT.is_set():
                        print("🛑 Synthesis stopped during batch processing.")
                        yield None, "⏹️ Đã dừng tạo giọng nói."
                        return
                    
                    batch_idx = i // max_batch_size_run
                    estimate_info = ""
                    if completed_batches > 0:
                        average_batch_duration = total_batch_duration / completed_batches
                        estimated_total = average_batch_duration * num_batches
                        estimated_remaining = average_batch_duration * max(0, num_batches - batch_idx)
                        estimate_info = (
                            f" | Ước tính còn lại: {_format_duration(estimated_remaining)}"
                            f" / tổng: {_format_duration(estimated_total)}"
                        )
                    yield None, f"⚡ Đang xử lý batch {batch_idx+1}/{num_batches} (đoạn {i+1}-{min(i+max_batch_size_run, total_chunks)}){estimate_info}..."
                    
                    current_batch = text_chunks[i : i + max_batch_size_run]
                    batch_start_time = time.time()
                    batch_wavs = tts.infer_batch(
                        current_batch, 
                        ref_codes=ref_codes, 
                        ref_text=ref_text_raw,
                        max_batch_size=max_batch_size_run,
                        temperature=temperature,
                        skip_normalize=True
                    )
                    batch_duration = time.time() - batch_start_time
                    total_batch_duration += batch_duration
                    completed_batches += 1
                    average_batch_duration = total_batch_duration / completed_batches
                    estimated_total = average_batch_duration * num_batches
                    estimated_remaining = average_batch_duration * max(0, num_batches - completed_batches)
                    for chunk_wav in batch_wavs:
                        if chunk_wav is not None and len(chunk_wav) > 0:
                            all_wavs.append(chunk_wav)
                    yield None, (
                        f"✅ Xong batch {batch_idx+1}/{num_batches} "
                        f"(trung bình batch: {_format_duration(average_batch_duration)}, "
                        f"ước tính còn lại: {_format_duration(estimated_remaining)}, "
                        f"tổng: {_format_duration(estimated_total)})"
                    )

            else:
                # Sequential processing (PyTorch or GGUF v1)
                for i, chunk in enumerate(text_chunks):
                    if _STOP_EVENT.is_set():
                        yield None, "⏹️ Đã dừng tạo giọng nói."
                        return
                    yield None, f"⏳ Đang xử lý đoạn {i+1}/{total_chunks}..."
                    chunk_wav = tts.infer(
                        chunk, 
                        ref_codes=ref_codes, 
                        ref_text=ref_text_raw,
                        temperature=temperature,
                        max_chars=max_chars_chunk,
                        skip_normalize=True
                    )
                    if chunk_wav is not None and len(chunk_wav) > 0:
                        all_wavs.append(chunk_wav)
            
            if not all_wavs:
                yield None, "❌ Không sinh được audio nào."
                return
            
            yield None, "💾 Đang ghép file và lưu..."
            
            # Use utility function for joining with silence/crossfade
            # Default silence=0.15s to match SDK
            silence_p = 0.15 if not is_v2_turbo else 0.0 # Turbo adds silence internally
            final_wav = join_audio_chunks(all_wavs, sr=sr, silence_p=silence_p)
            target_lufs, ceiling_db = _resolve_loudness_targets(loudness_mode)
            final_wav, l_stats = master_audio_loudness(final_wav, sr, target_lufs=target_lufs, ceiling_db=ceiling_db)

            output_path = save_temp_wav(final_wav, sr, prefix="vieneu_std")

            process_time = time.time() - start_time
            backend_info = f" (Backend: {'LMDeploy 🚀' if using_lmdeploy else 'Standard 📦'})"
            speed_info = f", Tốc độ: {len(final_wav)/sr/process_time:.2f}x realtime" if process_time > 0 else ""
            lufs_info = f" · {l_stats['output_lufs']} LUFS (Đỉnh {l_stats['peak_db']} dBFS)"

            yield output_path, f"✅ Hoàn tất! (Thời gian: {process_time:.2f}s{speed_info}{lufs_info}){backend_info}", None
            
            # Cleanup memory
            if using_lmdeploy and hasattr(tts, 'cleanup_memory'):
                tts.cleanup_memory()
            
            cleanup_gpu_memory()
            
        except Exception as e:
            # Check for CUDA OOM specifically if torch is loaded
            if 'torch' in sys.modules:
                import torch
                if isinstance(e, torch.cuda.OutOfMemoryError):
                    cleanup_gpu_memory()
                    yield None, (
                        f"❌ GPU hết VRAM! Hãy thử:\n"
                        f"• Giảm Max Batch Size (hiện tại: {tts.max_batch_size if hasattr(tts, 'max_batch_size') else 'N/A'})\n"
                        f"• Giảm độ dài văn bản\n\n"
                        f"Chi tiết: {str(e)}"
                    )
                    return
            
            import traceback
            traceback.print_exc()
            cleanup_gpu_memory()
            yield None, f"❌ Lỗi Standard Mode: {str(e)}"
            return
    
    # === STREAMING MODE ===
    else:
        sr = 24000
        crossfade_samples = int(sr * 0.03)
        audio_queue = queue.Queue(maxsize=100)
        PRE_BUFFER_SIZE = 3
        
        end_event = threading.Event()
        error_event = threading.Event()
        error_msg = ""
        
        is_v2_turbo = "v2-Turbo" in (current_backbone or "")
        if is_v2_turbo:
            text_chunks = phonemize_to_chunks(raw_text, max_chars=max_chars_chunk)
        else:
            # Chia chunk SAU normalize: normalize cả văn bản trước rồi mới cắt theo
            # độ dài ĐÃ chuẩn hóa (tránh chunk phình quá max_chars khi norm mở rộng).
            text_chunks = normalize_to_chunks(raw_text, max_chars=max_chars_chunk)
        
        # Capture this session's stop flag now: the worker thread below has no Gradio request context.
        session_stop = _STOP_EVENT.current()

        def producer_thread():
            nonlocal error_msg
            try:
                previous_tail = None

                for i, chunk_text in enumerate(text_chunks):
                    if session_stop.is_set():
                        break
                    
                    if is_v2_turbo:
                        stream_gen = tts.infer_stream(
                            chunk_text.text,
                            ref_codes=ref_codes, 
                            temperature=temperature,
                            max_chars=max_chars_chunk,
                            skip_normalize=True,
                            skip_phonemize=True,
                            emotion_tag=""
                        )
                    else:
                        stream_gen = tts.infer_stream(
                            chunk_text, 
                            ref_codes=ref_codes, 
                            ref_text=ref_text_raw,
                            temperature=temperature,
                            max_chars=max_chars_chunk,
                            skip_normalize=True,
                            emotion_tag=""
                        )
                    
                    for part_idx, audio_part in enumerate(stream_gen):
                        if session_stop.is_set():
                            break
                        if audio_part is None or len(audio_part) == 0:
                            continue
                        
                        if previous_tail is not None and len(previous_tail) > 0:
                            overlap = min(len(previous_tail), len(audio_part), crossfade_samples)
                            if overlap > 0:
                                fade_out = np.linspace(1.0, 0.0, overlap, dtype=np.float32)
                                fade_in = np.linspace(0.0, 1.0, overlap, dtype=np.float32)
                                
                                blended = (audio_part[:overlap] * fade_in + 
                                         previous_tail[-overlap:] * fade_out)
                                
                                processed = np.concatenate([
                                    previous_tail[:-overlap] if len(previous_tail) > overlap else np.array([]),
                                    blended,
                                    audio_part[overlap:]
                                ])
                            else:
                                processed = np.concatenate([previous_tail, audio_part])
                            
                            tail_size = min(crossfade_samples, len(processed))
                            previous_tail = processed[-tail_size:].copy()
                            output_chunk = processed[:-tail_size] if len(processed) > tail_size else processed
                        else:
                            tail_size = min(crossfade_samples, len(audio_part))
                            previous_tail = audio_part[-tail_size:].copy()
                            output_chunk = audio_part[:-tail_size] if len(audio_part) > tail_size else audio_part
                        
                        if len(output_chunk) > 0:
                            audio_queue.put((sr, output_chunk))
                            
                    # Add silence between chunks for Turbo v2
                    if is_v2_turbo and i < len(text_chunks) - 1:
                        sil_dur = get_silence_duration_v2(chunk_text)
                        sil_wav = np.zeros(int(sr * sil_dur), dtype=np.float32)
                        audio_queue.put((sr, sil_wav))
                
                if previous_tail is not None and len(previous_tail) > 0:
                    audio_queue.put((sr, previous_tail))
                    
            except Exception as e:
                import traceback
                traceback.print_exc()
                error_msg = str(e)
                error_event.set()
            finally:
                end_event.set()
                audio_queue.put(None)
        
        threading.Thread(target=producer_thread, daemon=True).start()
        
        yield (sr, np.zeros(int(sr * 0.05))), "📄 Đang buffering..."
        
        pre_buffer = []
        while len(pre_buffer) < PRE_BUFFER_SIZE:
            try:
                item = audio_queue.get(timeout=5.0)
                if item is None:
                    break
                pre_buffer.append(item)
            except queue.Empty:
                if error_event.is_set():
                    yield None, f"❌ Lỗi: {error_msg}"
                    return
                break
        
        full_audio_buffer = []
        backend_info = "🚀 LMDeploy" if using_lmdeploy else "📦 Standard"
        for sr, audio_data in pre_buffer:
            full_audio_buffer.append(audio_data)
            yield (sr, audio_data), f"🔊 Đang phát ({backend_info})..."
        
        while True:
            try:
                item = audio_queue.get(timeout=0.05)
                if item is None:
                    break
                sr, audio_data = item
                full_audio_buffer.append(audio_data)
                yield (sr, audio_data), f"🔊 Đang phát ({backend_info})..."
            except queue.Empty:
                if error_event.is_set():
                    yield None, f"❌ Lỗi: {error_msg}"
                    break
                if end_event.is_set() and audio_queue.empty():
                    break
                continue
        
        if full_audio_buffer:
            final_wav = np.concatenate(full_audio_buffer)
            stream_out_path = save_temp_wav(final_wav, sr, prefix="vieneu_stream")
            yield stream_out_path, f"✅ Hoàn tất Streaming! ({backend_info})"
            
            # Cleanup memory
            if using_lmdeploy and hasattr(tts, 'cleanup_memory'):
                tts.cleanup_memory()
            
            cleanup_gpu_memory()

synthesize_speech_with_estimate = wrap_with_estimate(synthesize_speech)

def synthesize_conversation_with_empty_estimate(*args):
    for item in synthesize_conversation(*args):
        if len(item) == 3:
            audio_path, status, srt_path = item
        else:
            audio_path, status = item
            srt_path = None
        yield audio_path, status, "", srt_path

# --- CANCELLATION ---
class _SessionStopRegistry:
    """
    Per-browser-session stop flags with the same API as `threading.Event`.

    Gradio sets `LocalContext.request` around every handler call (and every `next()` of a
    generator handler), so `is_set()/set()/clear()` resolve to the caller's own session.
    One user pressing ⏹️ Dừng therefore no longer aborts other LAN users' jobs.
    Code running on its own `threading.Thread` must capture `current()` beforehand.
    """

    _GLOBAL_KEY = "__global__"

    def __init__(self) -> None:
        self._events: dict[str, threading.Event] = {}
        self._lock = threading.Lock()

    @classmethod
    def _session_key(cls) -> str:
        try:
            from gradio.context import LocalContext
            req = LocalContext.request.get(None)
        except Exception:
            req = None
        return getattr(req, "session_hash", None) or cls._GLOBAL_KEY

    def current(self) -> threading.Event:
        key = self._session_key()
        with self._lock:
            ev = self._events.get(key)
            if ev is None:
                if len(self._events) > 512:  # drop stale idle sessions
                    for k in [k for k, e in self._events.items() if not e.is_set()][:256]:
                        self._events.pop(k, None)
                ev = self._events[key] = threading.Event()
            return ev

    def is_set(self) -> bool:
        return self.current().is_set()

    def set(self) -> None:
        self.current().set()

    def clear(self) -> None:
        self.current().clear()


_STOP_EVENT = _SessionStopRegistry()

# --- 3. CONVERSATION LOGIC ---

def _synthesize_conversation_v3(lines, mapping, temperature, max_chars_chunk, silence_duration,
                                loudness_mode=DEFAULT_LOUDNESS_PRESET,
                                pronunciation_rules=""):
    """v3 Turbo conversation: batch the WHOLE conversation at batch size 32.

    Unlike the v2 path (sequential, one turn at a time), every turn is split into
    chunks and ALL chunks across ALL turns are flattened into one request list, then
    fed to the V3 batched engine in groups of 32 — regardless of which speaker each
    chunk belongs to (each request carries its own speaker ref_codes + reserved
    token). Wavs are reassembled per turn (in order) and joined with inter-turn
    silence. Yields ``(audio_path, status)`` like the v2 path. 48 kHz.
    """
    global tts
    from collections import defaultdict
    from vieneu_utils.core_utils import join_audio_chunks, gaps_to_silence
    from vieneu_utils.phonemize_text import phonemize_text_with_emotions, normalize_to_chunks_v3_with_gaps
    # NOTE: KHÔNG import vieneu.v3_turbo_serve ở đây — module đó import torch ở cấp
    # module, nên trên bản cài CPU/macOS không-torch (ONNX) sẽ lỗi "No module named
    # 'torch'". Chỉ import bên trong nhánh CUDA bên dưới (nơi thực sự cần batch engine).

    sr = getattr(tts, "sample_rate", 48000)
    t0 = time.time()

    # Resolve each speaker → (speaker_emb, ref_codes), cached per speaker.
    def _voice_for(spk_name):
        cfg = mapping.get(spk_name.lower())
        v_id = (cfg or {}).get('voice') or tts._default_voice
        try:
            vd = tts.get_preset_voice(v_id)
        except Exception:
            vd = tts.get_preset_voice(tts._default_voice)
        emb = vd.get('speaker_emb')
        rc = vd.get('codes')
        if 'torch' in sys.modules:
            import torch
            if isinstance(rc, torch.Tensor):
                rc = rc.cpu().numpy()
        return (np.asarray(emb, dtype=np.float32) if emb is not None else None,
                np.asarray(rc) if rc is not None else None)

    # CPU (ONNX) has no batched engine → run sequentially, one turn at a time.
    dev = getattr(getattr(tts, "engine", None), "device", None)
    is_cuda = dev is not None and getattr(dev, "type", None) == "cuda"
    if not is_cuda:
        turn_wavs = []
        turn_labels = []
        for li, line in enumerate(lines):
            if _STOP_EVENT.is_set():
                yield None, "⏹️ Đã dừng hội thoại.", None
                return
            cfg = mapping.get(line['speaker'].lower())
            v_id = (cfg or {}).get('voice') or tts._default_voice
            yield None, f"⏳ [{li+1}/{len(lines)}] {line['speaker']}: {line['text'][:30]}...", None
            try:
                tts_line = apply_pronunciation_overrides(line['text'], pronunciation_rules)
                wav = tts.infer(tts_line, voice=v_id, style="tu_nhien",
                                temperature=temperature, max_chars=max_chars_chunk)
            except Exception as e:
                print(f"❌ Lỗi câu {li+1}: {e}")
                continue
            if wav is not None and len(wav):
                turn_wavs.append(wav)
                turn_labels.append(f"{line['speaker']}: {line['text']}")
        if not turn_wavs:
            yield None, "❌ Không thể tạo được âm thanh nào!", None
            return
        yield None, "🎚️ Đang ghép nối, chuẩn hóa âm lượng & tạo phụ đề .SRT...", None
        pauses = [float(silence_duration) if i < len(turn_wavs) - 1 else 0.15 for i in range(len(turn_wavs))]
        final_wav, timings = assemble_segments_audio(turn_wavs, pauses, sr=sr)
        target_lufs, ceiling_db = _resolve_loudness_targets(loudness_mode)
        final_wav, l_stats = master_audio_loudness(final_wav, sr, target_lufs=target_lufs, ceiling_db=ceiling_db)
        conv_out_path = save_temp_wav(final_wav, sr, prefix="vieneu_conv")
        conv_srt_path = save_temp_srt(build_srt_from_segments(turn_labels, timings), prefix="vieneu_conv")
        yield conv_out_path, (
            f"✅ Hoàn tất hội thoại! ({len(turn_wavs)} câu · {time.time()-t0:.1f}s · "
            f"{l_stats['output_lufs']} LUFS · Đỉnh {l_stats['peak_db']} dBFS)"
        ), conv_srt_path
        cleanup_gpu_memory()
        return

    voice_cache = {}
    reqs, req_line = [], []
    line_gaps = {}
    for li, line in enumerate(lines):
        key = line['speaker'].lower()
        if key not in voice_cache:
            voice_cache[key] = _voice_for(line['speaker'])
        spk_emb, ref_codes = voice_cache[key]
        # Chia chunk theo TEXT đã normalize (giống v2-gpu), giữ inline cues, rồi
        # phonemize từng chunk. Hội thoại luôn dùng phong cách Tự nhiên.
        line_chunks, line_gaps[li] = normalize_to_chunks_v3_with_gaps(line['text'], max_chars=max_chars_chunk)
        for chunk in line_chunks:
            reqs.append({"phonemes": phonemize_text_with_emotions(chunk),
                         "speaker_emb": spk_emb, "ref_codes": ref_codes,
                         "style": "tu_nhien", "use_ref_codes": True})
            req_line.append(li)

    if not reqs:
        yield None, "❌ Không có lời thoại để tổng hợp."
        return

    if getattr(tts, "_v3_batch_engine", None) is None:
        # Chỉ tới đây khi chạy trên CUDA → torch chắc chắn có sẵn.
        from vieneu.v3_turbo_serve import V3TurboBatchEngine
        tts._v3_batch_engine = V3TurboBatchEngine(tts.engine)

    BS = 32
    total_batches = (len(reqs) + BS - 1) // BS
    wavs_flat = []
    for bi, i in enumerate(range(0, len(reqs), BS)):
        if _STOP_EVENT.is_set():
            yield None, "⏹️ Đã dừng hội thoại."
            return
        group = reqs[i:i + BS]
        yield None, f"⚡ v3 Turbo hội thoại: lô {bi + 1}/{total_batches} ({len(group)} đoạn, batch 32)..."
        wavs_flat.extend(tts._v3_batch_engine.generate_batch(
            group, temperature=temperature, max_new_frames=300))

    # Reassemble per turn (in order), then join turns with inter-turn silence.
    by_line = defaultdict(list)
    for w, li in zip(wavs_flat, req_line):
        by_line[li].append(w)

    turn_wavs = []
    turn_labels = []
    for li in range(len(lines)):
        lw = join_audio_chunks(by_line[li], sr=sr, silence_ps=gaps_to_silence(line_gaps.get(li, []))) if by_line[li] else None
        if lw is None or len(lw) == 0:
            continue
        turn_wavs.append(lw)
        turn_labels.append(f"{lines[li]['speaker']}: {lines[li]['text']}")

    if not turn_wavs:
        yield None, "❌ Không thể tạo được âm thanh nào!", None
        return

    yield None, "🎚️ Đang ghép nối, chuẩn hóa âm lượng & tạo phụ đề .SRT...", None
    pauses = [float(silence_duration) if i < len(turn_wavs) - 1 else 0.15 for i in range(len(turn_wavs))]
    final_wav, timings = assemble_segments_audio(turn_wavs, pauses, sr=sr)
    target_lufs, ceiling_db = _resolve_loudness_targets(loudness_mode)
    final_wav, l_stats = master_audio_loudness(final_wav, sr, target_lufs=target_lufs, ceiling_db=ceiling_db)
    conv_batch_out = save_temp_wav(final_wav, sr, prefix="vieneu_conv_batch")
    conv_batch_srt = save_temp_srt(build_srt_from_segments(turn_labels, timings), prefix="vieneu_conv")
    elapsed = time.time() - t0
    yield conv_batch_out, (
        f"✅ Hoàn tất hội thoại! ({len(turn_wavs)} câu · {elapsed:.1f}s · "
        f"{l_stats['output_lufs']} LUFS · Đỉnh {l_stats['peak_db']} dBFS)"
    ), conv_batch_srt
    cleanup_gpu_memory()


def synthesize_conversation(
    script_text: str,
    *args
):
    """
    Synthesizes multi-speaker conversation from a script.

    Gradio passes speaker name boxes and voice dropdowns as individual positional args.
    Layout: args[0..MAX_SPEAKERS-1] = speaker names, args[MAX_SPEAKERS..2*MAX_SPEAKERS-1] = voice IDs,
    args[2*MAX_SPEAKERS] = silence_duration, args[2*MAX_SPEAKERS+1] = temperature,
    args[2*MAX_SPEAKERS+2] = max_chars_chunk, args[2*MAX_SPEAKERS+3] = session_id
    """
    speaker_names     = list(args[:MAX_SPEAKERS])
    speaker_voices    = list(args[MAX_SPEAKERS:MAX_SPEAKERS*2])
    silence_duration  = args[MAX_SPEAKERS * 2]
    temperature       = args[MAX_SPEAKERS * 2 + 1]
    max_chars_chunk   = args[MAX_SPEAKERS * 2 + 2]
    session_id        = args[MAX_SPEAKERS * 2 + 3] if len(args) > MAX_SPEAKERS * 2 + 3 else None
    loudness_mode     = args[MAX_SPEAKERS * 2 + 4] if len(args) > MAX_SPEAKERS * 2 + 4 else DEFAULT_LOUDNESS_PRESET
    pronunciation_rules = args[MAX_SPEAKERS * 2 + 5] if len(args) > MAX_SPEAKERS * 2 + 5 else ""

    global tts, model_loaded, using_lmdeploy
    
    _STOP_EVENT.clear()
    
    if not model_loaded or tts is None:
        yield None, "⚠️ Vui lòng tải model trước!"
        return
        
    if not script_text or script_text.strip() == "":
        yield None, "⚠️ Vui lòng nhập kịch bản hội thoại!"
        return

    # 1. Parse Script
    lines = []
    for line in script_text.strip().split('\n'):
        if not line.strip(): continue
        if ':' in line:
            parts = line.split(':', 1)
            lines.append({'speaker': parts[0].strip(), 'text': parts[1].strip()})
        else:
            if lines:
                lines[-1]['text'] += " " + line.strip()
            else:
                lines.append({'speaker': 'Narrator', 'text': line.strip()})

    if not lines:
        yield None, "⚠️ Không tìm thấy lời thoại hợp lệ (định dạng Nhân vật: Lời thoại)!"
        return

    # 2. Build Speaker Mapping from individual slot components
    mapping = {}
    for name, voice in zip(speaker_names, speaker_voices):
        name = str(name).strip() if name else ""
        if not name: continue
        # Use lowercase key for robust matching
        v_id = resolve_voice_id(str(voice)) if voice else ""
        mapping[name.lower()] = {
            'type': 'Preset',
            'voice': v_id,
            'ref_text': ''
        }

    # 2b. v3 Turbo: batch toàn bộ hội thoại (bs=32), bất kể speaker thay đổi.
    if "v3" in (current_backbone or "").lower():
        yield from _synthesize_conversation_v3(
            lines, mapping, temperature, max_chars_chunk, silence_duration,
            loudness_mode=loudness_mode, pronunciation_rules=pronunciation_rules,
        )
        return

    # 3. Process Each Line
    all_wavs = []
    sr = 24000
    total_lines = len(lines)
    
    yield None, f"🎭 Đang khởi tạo hội thoại ({total_lines} câu)..."
    
    start_time = time.time()
    
    try:
        for i, line in enumerate(lines):
            if _STOP_EVENT.is_set():
                yield None, "⏹️ Đã dừng hội thoại."
                return
            spk_name = line['speaker']
            text = line['text']
            
            yield None, f"⏳ [{i+1}/{total_lines}] {spk_name}: {text[:30]}..."
            
            # Determine voice
            ref_codes = None
            ref_text_val = None
            current_voice_obj = None
            
            # Case-insensitive lookup
            config = mapping.get(spk_name.lower())
            
            if not config:
                print(f"  ⚠️ Character '{spk_name}' not found in mapping. Fallback to default.")
                # Fallback to default if speaker not mapped
                try:
                    # Get default voice data
                    default_v_id = tts._default_voice
                    if not default_v_id:
                        dv_list = tts.list_preset_voices()
                        if dv_list:
                            first = dv_list[0]
                            default_v_id = first[1] if isinstance(first, tuple) else first
                    
                    if default_v_id:
                        current_voice_obj = tts.get_preset_voice(default_v_id)
                        ref_codes = current_voice_obj['codes']
                        ref_text_val = current_voice_obj['text']
                except Exception as e:
                    print(f"  ❌ Fallback failed: {e}")
            else:
                try:
                    v_id = config['voice']
                    if config['type'] == "Preset":
                        current_voice_obj = tts.get_preset_voice(v_id)
                        if current_voice_obj and 'codes' in current_voice_obj:
                            ref_codes = current_voice_obj['codes']
                            ref_text_val = current_voice_obj['text']
                        else:
                            print(f"  ❌ Could not find codes for voice '{v_id}'")
                    else: # Custom
                        if v_id and os.path.exists(v_id):
                            ref_codes = tts.encode_reference(v_id)
                            ref_text_val = config.get('ref_text', '')
                            current_voice_obj = {'codes': ref_codes, 'text': ref_text_val}
                            print(f"  🦜 Using custom voice for '{spk_name}'")
                except Exception as e:
                    print(f"  ❌ Lỗi nạp giọng cho {spk_name} (ID: {config.get('voice')}): {e}")
            
            # Ensure numpy for inference
            if 'torch' in sys.modules:
                import torch
                if isinstance(ref_codes, torch.Tensor):
                    ref_codes = ref_codes.cpu().numpy()

            # Infer audio
            try:
                wav = tts.infer(
                    text,
                    voice=current_voice_obj, # Use full voice object
                    ref_codes=ref_codes,     # Fallback if object not supported
                    ref_text=ref_text_val,
                    temperature=temperature,
                    max_chars=max_chars_chunk,
                    emotion_tag="<|emotion_0|>" # Emotion tag for conversation
                )
                
                all_wavs.append(wav)
                
                # Add silence between turns
                if i < total_lines - 1 and silence_duration > 0:
                    silence_len = int(sr * silence_duration)
                    silence = np.zeros(silence_len)
                    all_wavs.append(silence)
                    
            except Exception as e:
                print(f"❌ Lỗi tổng hợp câu {i+1}: {e}")
                continue

        if not all_wavs:
            yield None, "❌ Không thể tạo được âm thanh nào!"
            return

        # 4. Merge and Output
        yield None, "🪄 Đang ghép nối âm thanh..."
        final_wav = np.concatenate(all_wavs)
        conv_v2_out = save_temp_wav(final_wav, sr, prefix="vieneu_conv_v2")
        elapsed = time.time() - start_time
        yield conv_v2_out, f"✅ Hoàn tất hội thoại! ({total_lines} câu, xử lý trong {elapsed:.1f}s)"
            
    except Exception as e:
        import traceback
        traceback.print_exc()
        yield None, f"❌ Lỗi hệ thống: {str(e)}"

def extract_speakers_from_script(script):
    """Find unique speakers and return gr.update() lists for the 8 slot components."""
    global CONV_VOICES_CACHE
    if not script:
        # Hide all slots
        name_updates = [gr.update(value="", visible=False)] * MAX_SPEAKERS
        dd_updates   = [gr.update(value=None, visible=False)] * MAX_SPEAKERS
        row_updates  = [gr.update(visible=False)] * MAX_SPEAKERS
        return name_updates + dd_updates + row_updates

    speakers = []
    seen = set()
    for line in script.strip().split('\n'):
        if ':' in line:
            s = line.split(':', 1)[0].strip()
            if s and s not in seen:
                seen.add(s)
                speakers.append(s)

    # Auto-match each speaker name to a preset voice
    def _best_match(name):
        if not CONV_VOICES_CACHE:
            return None
        
        name_l = name.lower()
        
        # 0. Manual overrides for specific common names
        overrides = {
            "phương": "Trúc Ly",
            "dũng": "Thanh Bình",
            "hùng": "Thái Sơn"
        }
        if name_l in overrides:
            target = overrides[name_l].lower()
            for v in CONV_VOICES_CACHE:
                label, value = (v[0], v[1]) if isinstance(v, tuple) else (v, v)
                if target in label.lower() or target in value.lower():
                    return value

        # 1. Try to find name in labels or values
        for v in CONV_VOICES_CACHE:
            label, value = (v[0], v[1]) if isinstance(v, tuple) else (v, v)
            if name_l == label.lower() or name_l == value.lower():
                return value
        
        # 2. Fuzzy match (contains)
        for v in CONV_VOICES_CACHE:
            label, value = (v[0], v[1]) if isinstance(v, tuple) else (v, v)
            if name_l in label.lower() or name_l in value.lower() or label.lower() in name_l or value.lower() in name_l:
                return value
        
        # 3. Default to first voice if no match
        first_voice = CONV_VOICES_CACHE[0]
        return first_voice[1] if isinstance(first_voice, tuple) else first_voice

    name_updates, dd_updates, row_updates = [], [], []
    for i in range(MAX_SPEAKERS):
        if i < len(speakers):
            name_updates.append(gr.update(value=speakers[i], visible=True))
            dd_updates.append(gr.update(value=_best_match(speakers[i]), choices=CONV_VOICES_CACHE, visible=True))
            row_updates.append(gr.update(visible=True))
        else:
            name_updates.append(gr.update(value="", visible=False))
            dd_updates.append(gr.update(value=None, choices=CONV_VOICES_CACHE, visible=False))
            row_updates.append(gr.update(visible=False))

    return name_updates + dd_updates + row_updates

def extract_text_from_pdf(file_path: str) -> str:
    """Extract text from a PDF (PyMuPDF) or plain TXT file."""
    global HAS_FITZ, fitz
    if not file_path or not os.path.exists(file_path):
        return "⚠️ Không tìm thấy tệp đã tải lên."
    if str(file_path).lower().endswith(".txt"):
        try:
            with open(file_path, "r", encoding="utf-8", errors="replace") as f:
                content = f.read().strip()
            return content if content else "⚠️ File TXT không có nội dung."
        except Exception as e:
            return f"⚠️ Lỗi khi đọc file TXT: {str(e)}"
    if HAS_FITZ is None:
        try:
            import pymupdf as _pymupdf
            fitz = _pymupdf
            HAS_FITZ = True
        except ImportError:
            try:
                import fitz as _fitz
                fitz = _fitz
                HAS_FITZ = True
            except ImportError:
                HAS_FITZ = False
                fitz = None
    if not HAS_FITZ:
        return "⚠️ PyMuPDF chưa được cài đặt để đọc PDF. Bạn có thể tải file .txt hoặc dán văn bản trực tiếp."
    try:
        doc = fitz.open(file_path)
        pages_text = []
        for page in doc:
            text = page.get_text()
            if text and text.strip():
                pages_text.append(text.strip())
        doc.close()
        if not pages_text:
            return "⚠️ Không tìm thấy văn bản trong file PDF (có thể là PDF dạng ảnh scan)."
        return "\n\n".join(pages_text)
    except Exception as e:
        return f"⚠️ Lỗi khi đọc PDF: {str(e)}"

SAMPLES_DIR = os.path.join(os.path.dirname(os.path.dirname(__file__)), "src", "vieneu", "assets", "samples")
SAMPLE_FILES = {
    "Bình (Bắc - Nam)": os.path.join(SAMPLES_DIR, "Bình (nam miền Bắc).wav"),
    "Ly (Bắc - Nữ)": os.path.join(SAMPLES_DIR, "Ly (nữ miền Bắc).wav"),
    "Ngọc (Bắc - Nữ)": os.path.join(SAMPLES_DIR, "Ngọc (nữ miền Bắc).wav"),
    "Vĩnh (Nam - Nam)": os.path.join(SAMPLES_DIR, "Vĩnh (nam miền Nam).wav"),
    "Đoan (Nam - Nữ)": os.path.join(SAMPLES_DIR, "Đoan (nữ miền Nam).wav"),
    "Tuyên (Bắc - Nam)": os.path.join(SAMPLES_DIR, "Tuyên (nam miền Bắc).wav"),
}

PROMPT_INTRO = "Xin chào các bạn! Đây là giọng nói được nhân bản hoàn toàn bằng trí tuệ nhân tạo VieNeu-TTS. [cười] Bạn thấy giọng này có tự nhiên và giống người thật không?"
PROMPT_NEWS = "Bản tin công nghệ hôm nay: Mô hình chuyển văn bản thành giọng nói tiếng Việt VieNeu-TTS phiên bản 3 đã chính thức ra mắt với khả năng nhân bản giọng siêu tốc và biểu cảm phong phú."
PROMPT_STORY = "Ngày xửa ngày xưa, ở một thung lũng thanh bình ven sông, có một người thợ mộc già luôn ấp ủ ước mơ chế tạo ra những món đồ chơi biết nói. [thở dài] Thời gian trôi qua, ước mơ ấy đã thành hiện thực."
PROMPT_MEDITATION = (
    "Bài học một: Trở về với hơi thở.\n"
    "Hãy thả lỏng hai vai... khép nhẹ đôi mắt.\n"
    "Hít vào thật sâu... [nghỉ 2.5s] Thở ra thật chậm... [nghỉ 2.5s]\n"
    "---\n"
    "Bài học hai: Nuôi dưỡng sự an yên.\n"
    "Giữ cho tâm trí thật tĩnh lặng, chăm sóc từng khoảnh khắc hiện tại [thở dài] thật nhẹ nhàng."
)

def load_sample_audio(sample_name):
    wav_path = SAMPLE_FILES.get(sample_name)
    if not wav_path or not os.path.exists(wav_path):
        return None, "", gr.update(value='<div class="status-badge warning-badge">⚠️ Không tìm thấy file mẫu.</div>', visible=True)
    txt_path = wav_path.replace(".wav", ".txt")
    ref_text = ""
    if os.path.exists(txt_path):
        try:
            with open(txt_path, "r", encoding="utf-8") as f:
                ref_text = f.read().strip()
        except Exception:
            pass
    badge_html = validate_audio_duration(wav_path)
    return wav_path, ref_text, badge_html

def append_emotion_tag(text, tag):
    t = text or ""
    if t and not t.endswith(" "):
        t += " "
    return t + tag + " "

_GRADIO_MAJOR = int(str(getattr(gr, "__version__", "5")).split(".")[0])
_BLOCKS_KWARGS = {"title": "VieNeu-TTS Studio"}
if _GRADIO_MAJOR < 6:
    _BLOCKS_KWARGS.update({"theme": theme, "css": css, "head": head_html})

with gr.Blocks(**_BLOCKS_KWARGS) as demo:
    # Session ID for cancellation tracking
    session_id_state = gr.State("")

    with gr.Column(elem_classes="container"):
        gr.HTML(
            """
<header class="studio-header" role="banner">
  <div class="studio-header-left">
    <h1 class="studio-h1">Studio Tạo Giọng + Dựng Video MP4</h1>
    <p class="studio-subtitle">Giọng đọc chuẩn -16 LUFS · phụ đề khớp kịch bản gốc · nhạc nền 432Hz · xuất 9:16 hoặc 16:9</p>
  </div>
  <div class="studio-header-right">
    <div id="hf-engine-pill" class="engine-pill is-ready" role="status" aria-live="polite">
      <span class="engine-dot" aria-hidden="true"></span>
      <span id="hf-engine-pill-text">HyperFrames sẵn sàng · Node.js · FFmpeg · CLI</span>
    </div>
    <button type="button" id="btn-hw-toggle" class="hw-toggle-btn" aria-expanded="false" aria-controls="hw-settings-drawer">
      <svg aria-hidden="true" width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round">
        <circle cx="12" cy="12" r="3"></circle>
        <path d="M19.4 15a1.65 1.65 0 0 0 .33 1.82l.06.06a2 2 0 0 1-2.83 2.83l-.06-.06a1.65 1.65 0 0 0-1.82-.33 1.65 1.65 0 0 0-1 1.51V21a2 2 0 0 1-4 0v-.09A1.65 1.65 0 0 0 9 19.4a1.65 1.65 0 0 0-1.82.33l-.06.06a2 2 0 0 1-2.83-2.83l.06-.06a1.65 1.65 0 0 0 .33-1.82 1.65 1.65 0 0 0-1.51-1H3a2 2 0 0 1 0-4h.09A1.65 1.65 0 0 0 4.6 9a1.65 1.65 0 0 0-.33-1.82l-.06-.06a2 2 0 0 1 2.83-2.83l.06.06a1.65 1.65 0 0 0 1.82.33H9a1.65 1.65 0 0 0 1-1.51V3a2 2 0 0 1 4 0v.09a1.65 1.65 0 0 0 1 1.51 1.65 1.65 0 0 0 1.82-.33l.06-.06a2 2 0 0 1 2.83 2.83l-.06.06a1.65 1.65 0 0 0-.33 1.82V9a1.65 1.65 0 0 0 1.51 1H21a2 2 0 0 1 0 4h-.09a1.65 1.65 0 0 0-1.51 1z"></path>
      </svg>
      <span>Mô hình &amp; phần cứng</span>
    </button>
  </div>
</header>
            """,
            elem_id="studio-header-host",
        )

        # --- CONFIGURATION ---
        default_backbone = list(BACKBONE_CONFIGS.keys())[0]
        if "v3" in default_backbone.lower():
            default_codec = "VieNeu-Codec"
            default_temp = 0.7
            default_text = DEFAULT_TEXT_V3
        elif "Turbo" in default_backbone:
            default_codec = "VieNeu-Codec"
            default_temp = 0.4
            default_text = DEFAULT_TEXT_TURBO
        elif "(CPU)" in default_backbone:
            default_codec = "NeuCodec (ONNX)"
            default_temp = 0.7
            default_text = DEFAULT_TEXT_GPU
        else:
            default_codec = "NeuCodec (Distill)" if "NeuCodec (Distill)" in CODEC_CONFIGS else list(CODEC_CONFIGS.keys())[0]
            default_temp = 0.7
            default_text = DEFAULT_TEXT_GPU

        default_batch_size = 32 if "v3" in default_backbone.lower() else 4

        with gr.Column(elem_id="hw-settings-drawer", elem_classes=["hw-drawer"]):
            model_status = gr.Markdown(
                "Đang khởi tạo mô hình VieNeu-TTS... Vui lòng chờ vài giây trong lần tải đầu tiên.",
                elem_classes=["model-status-bar"],
                elem_id="model-status-bar",
            )
            with gr.Row():
                backbone_select = gr.Dropdown(
                    list(BACKBONE_CONFIGS.keys()) + ["Custom Model"],
                    value=default_backbone,
                    label="Backbone Model"
                )
                codec_select = gr.Dropdown(
                    list(CODEC_CONFIGS.keys()),
                    value=default_codec,
                    label="Codec",
                    interactive=False
                )
                device_choice = gr.Radio(get_available_devices(), value="Auto", label="Thiết bị")

            with gr.Row(visible=False) as custom_model_group:
                custom_backbone_model_id = gr.Textbox(
                    label="Custom Model ID",
                    placeholder="pnnbao-ump/VieNeu-TTS-0.3B-lora-ngoc-huyen",
                    info="Nhập HuggingFace Repo ID hoặc đường dẫn local",
                    scale=2
                )
                custom_backbone_hf_token = gr.Textbox(
                    label="HF Token (nếu private)",
                    placeholder="Để trống nếu repo public",
                    type="password",
                    info="Token để truy cập repo private",
                    scale=1
                )
                base_model_choices = [k for k in BACKBONE_CONFIGS.keys() if "turbo" not in k.lower() and k != "Custom Model"]
                custom_backbone_base_model = gr.Dropdown(
                    base_model_choices,
                    label="Base Model (cho LoRA)",
                    value=base_model_choices[0] if base_model_choices else None,
                    visible=False,
                    info="Model gốc để merge với LoRA (GPU Only)",
                    scale=1
                )

            with gr.Row():
                use_lmdeploy_cb = gr.Checkbox(
                    value=True,
                    label="Optimize with LMDeploy (NVIDIA GPU)",
                    info="Tăng tốc độ suy luận đáng kể trên card đồ họa NVIDIA.",
                    visible="v3" not in default_backbone.lower(),
                )
                btn_load = gr.Button("Áp dụng & Tải lại Model", variant="secondary", scale=1)

            gr.HTML("""
            <div class="tips-card" style="margin-top: 8px;">
                <b>Gợi ý chọn cấu hình:</b><br>
                • <b>CPU / Cloud:</b> Dùng <b>VieNeu-TTS-v3-Turbo (int8)</b> — nhẹ, nhanh gấp ~3 lần, chất lượng 48kHz.<br>
                • <b>GPU NVIDIA:</b> Dùng <b>VieNeu-TTS-v3-Turbo</b> hoặc <b>v2 (GPU)</b> để xử lý song song cực nhanh.
            </div>
            """)

        gr.HTML(STUDIO_TAB_NAV_HTML, elem_id="studio-tab-nav-host")

        with gr.Row(elem_id="studio-main-grid", elem_classes=["studio-main-grid"]):
            # --- LEFT COLUMN (flex: 999 1 600px) ---
            with gr.Column(scale=3, elem_id="studio-left-col", elem_classes=["studio-left-col"]):
                # Gradio's own tab bar is hidden via CSS and driven by STUDIO_TAB_NAV_HTML above,
                # so every existing Tab.select handler keeps firing identically.
                with gr.Tabs(selected="video_tab", elem_id="main-tabs") as tabs:
                    # ==================== TAB 1 (DEFAULT): PRESET VOICES ====================
                    with gr.Tab("👤 Đọc văn bản (Giọng có sẵn)", id="preset_mode", elem_id="tab-preset") as tab_preset:
                        with gr.Row():
                            voice_select = gr.Dropdown(
                                choices=[],
                                value=None,
                                label="🎤 Chọn giọng đọc",
                                info="Gồm 14 giọng chuẩn Bắc – Trung – Nam và các giọng bạn đã lưu.",
                                allow_custom_value=True,
                                scale=3,
                            )
                            style_dropdown_preset = gr.Dropdown(
                                ["Tự nhiên", "Tin tức", "Kể chuyện"],
                                value="Kể chuyện",
                                label="🎭 Phong cách đọc",
                                info="Áp dụng cho v3 Turbo.",
                                scale=1,
                            )

                        text_input_preset = gr.Textbox(
                            label="📝 Văn bản cần đọc",
                            lines=6,
                            value=default_text,
                            placeholder="Nhập hoặc dán văn bản tiếng Việt bạn muốn chuyển thành giọng nói..."
                        )
                        text_stats_preset = gr.HTML(value=format_text_stats(default_text, 256))

                        with gr.Row():
                            btn_tag_laugh_preset = gr.Button("😄 + [cười]", size="sm", elem_classes=["emotion-btn"])
                            btn_tag_sigh_preset = gr.Button("😮‍💨 + [thở dài]", size="sm", elem_classes=["emotion-btn"])
                            btn_tag_throat_preset = gr.Button("🗣️ + [hắng giọng]", size="sm", elem_classes=["emotion-btn"])
                            btn_pause_1s_preset = gr.Button("⏸️ + [nghỉ 1s]", size="sm", elem_classes=["pause-btn"])
                            btn_pause_25s_preset = gr.Button("🧘 + [nghỉ 2.5s]", size="sm", elem_classes=["pause-btn"])
                            btn_pause_sec_preset = gr.Button("🎬 + Ngắt mục (---)", size="sm", elem_classes=["pause-btn"])

                        with gr.Row():
                            btn_prompt_intro_preset = gr.Button("👋 Mẫu chào", size="sm", elem_classes=["chip-btn"])
                            btn_prompt_med_preset = gr.Button("🧘 Mẫu thiền / thở", size="sm", elem_classes=["chip-btn"])
                            btn_prompt_news_preset = gr.Button("📰 Mẫu tin tức", size="sm", elem_classes=["chip-btn"])
                            btn_prompt_story_preset = gr.Button("📖 Mẫu truyện", size="sm", elem_classes=["chip-btn"])
                            btn_clear_preset = gr.Button("🗑️ Xóa", size="sm", elem_classes=["chip-btn"])

                        with gr.Accordion("📄 Nhập văn bản từ file PDF hoặc TXT", open=False):
                            with gr.Row():
                                pdf_upload = gr.File(
                                    label="Chọn file .PDF hoặc .TXT",
                                    file_types=[".pdf", ".txt"],
                                    file_count="single",
                                    type="filepath",
                                    scale=3,
                                )
                                btn_extract_pdf = gr.Button("📄 Trích xuất", variant="secondary", scale=1, min_width=130)
                            pdf_status = gr.Markdown(visible=False)

                        btn_generate_preset = gr.Button(
                            "🎵 Tạo giọng nói",
                            variant="primary",
                            interactive=False,
                            elem_classes=["primary-action-btn"],
                        )

                    # ==================== TAB 2: VOICE CLONING ====================
                    with gr.Tab("🎙️ Nhân bản giọng nói (Voice Cloning)", id="custom_mode", elem_id="tab-clone") as tab_custom:
                        _default_is_v2_gpu = (default_backbone == "VieNeu-TTS-v2 (GPU)")
                        clone_info_md = gr.Markdown(
                            "🎙️ **Nhân bản giọng nói tức thì:** Thu âm trực tiếp hoặc tải lên đoạn audio mẫu **3–8 giây** rõ tiếng — hệ thống sẽ sao chép ngữ điệu và đọc bất kỳ văn bản nào bằng giọng đó."
                        )
                        custom_audio = gr.Audio(
                            label="🎤 Bước 1: Thu âm hoặc tải file âm thanh mẫu (3–8 giây)",
                            sources=["microphone", "upload"],
                            type="filepath"
                        )
                        cloning_warning_msg = gr.HTML(visible=False, elem_id="cloning-warning")

                        gr.Markdown("💡 **Hoặc dùng thử nhanh 1 trong 6 giọng mẫu có sẵn:**")
                        with gr.Row():
                            btn_sample_binh = gr.Button("🔊 Bình (Bắc)", size="sm", elem_classes=["chip-btn"])
                            btn_sample_ly = gr.Button("🔊 Ly (Bắc)", size="sm", elem_classes=["chip-btn"])
                            btn_sample_ngoc = gr.Button("🔊 Ngọc (Bắc)", size="sm", elem_classes=["chip-btn"])
                            btn_sample_vinh = gr.Button("🔊 Vĩnh (Nam)", size="sm", elem_classes=["chip-btn"])
                            btn_sample_doan = gr.Button("🔊 Đoan (Nam)", size="sm", elem_classes=["chip-btn"])
                            btn_sample_tuyen = gr.Button("🔊 Tuyên (Bắc)", size="sm", elem_classes=["chip-btn"])

                        with gr.Row():
                            denoise_checkbox = gr.Checkbox(
                                value=True,
                                label="🔇 Tự động lọc nhiễu nền audio mẫu",
                                info="Khuyến nghị bật khi thu âm bằng micro.",
                                scale=2,
                            )
                            style_dropdown = gr.Dropdown(
                                ["Tự nhiên", "Tin tức", "Kể chuyện"],
                                value="Kể chuyện",
                                label="🎭 Phong cách đọc",
                                scale=1,
                            )

                        custom_text = gr.Textbox(
                            label="Nội dung audio mẫu (chỉ cần cho VieNeu-TTS v2)",
                            visible=_default_is_v2_gpu,
                            placeholder="Nhập chính xác nội dung audio mẫu (kể cả dấu câu)..."
                        )

                        _default_clone_text = "Xin chào! Đây là giọng nói được nhân bản hoàn toàn bằng trí tuệ nhân tạo VieNeu-TTS. [cười] Bạn thấy giọng này có tự nhiên và giống thật không?"
                        text_input_clone = gr.Textbox(
                            label="📝 Bước 2: Văn bản cần đọc bằng giọng nhân bản",
                            lines=4,
                            value=_default_clone_text,
                            placeholder="Nhập văn bản tiếng Việt bạn muốn đọc..."
                        )
                        text_stats_clone = gr.HTML(value=format_text_stats(_default_clone_text, 256))

                        with gr.Row():
                            btn_tag_laugh = gr.Button("😄 + [cười]", size="sm", elem_classes=["emotion-btn"])
                            btn_tag_sigh = gr.Button("😮‍💨 + [thở dài]", size="sm", elem_classes=["emotion-btn"])
                            btn_tag_throat = gr.Button("🗣️ + [hắng giọng]", size="sm", elem_classes=["emotion-btn"])
                            btn_pause_1s_clone = gr.Button("⏸️ + [nghỉ 1s]", size="sm", elem_classes=["pause-btn"])
                            btn_pause_25s_clone = gr.Button("🧘 + [nghỉ 2.5s]", size="sm", elem_classes=["pause-btn"])
                            btn_pause_sec_clone = gr.Button("🎬 + Ngắt mục (---)", size="sm", elem_classes=["pause-btn"])

                        with gr.Row():
                            btn_prompt_intro = gr.Button("👋 Mẫu chào", size="sm", elem_classes=["chip-btn"])
                            btn_prompt_med = gr.Button("🧘 Mẫu thiền / thở", size="sm", elem_classes=["chip-btn"])
                            btn_prompt_news = gr.Button("📰 Mẫu tin tức", size="sm", elem_classes=["chip-btn"])
                            btn_prompt_story = gr.Button("📖 Mẫu truyện", size="sm", elem_classes=["chip-btn"])
                            btn_clear_clone = gr.Button("🗑️ Xóa", size="sm", elem_classes=["chip-btn"])

                        btn_generate_clone = gr.Button(
                            "✨ Tạo giọng nói nhân bản",
                            variant="primary",
                            interactive=False,
                            elem_classes=["primary-action-btn"],
                        )

                        with gr.Accordion("💾 Lưu giọng vừa nhân bản vào danh sách Preset (Tùy chọn)", open=False):
                            gr.Markdown(
                                "Lưu giọng từ audio mẫu phía trên để dùng lại nhanh trong **Tab Đọc văn bản** và **Tab Hội thoại**."
                            )
                            with gr.Row():
                                save_voice_name_input = gr.Textbox(
                                    label="Tên giọng đọc *",
                                    placeholder="Ví dụ: Giọng anh Nam, Giọng chị Mai...",
                                    scale=2
                                )
                                save_voice_gender_input = gr.Radio(
                                    choices=["Nam", "Nữ", "Khác"],
                                    value="Nam",
                                    label="Giới tính",
                                    scale=1
                                )
                            save_voice_desc_input = gr.Textbox(
                                label="Mô tả ngắn (tuỳ chọn)",
                                placeholder="Ví dụ: Nam · Miền Bắc · Trầm ấm truyền cảm",
                            )
                            btn_save_cloned_voice = gr.Button(
                                "💾 Lưu giọng vào danh sách Preset",
                                variant="secondary",
                                elem_classes=["btn-save-voice"]
                            )
                            save_voice_status = gr.HTML(visible=False)

                    # ==================== TAB 3: CONVERSATION ====================
                    with gr.Tab("🎭 Hội thoại / Podcast", id="conv_tab", elem_id="tab-podcast", visible=("v3" in default_backbone.lower())) as conv_tab:
                        gr.Markdown(
                            "🎭 **Tạo hội thoại đa nhân vật:** Viết kịch bản theo định dạng `Tên nhân vật: Lời thoại` trên mỗi dòng, nhấn **Quét nhân vật** để chọn giọng tương ứng."
                        )
                        conv_script_input = gr.Textbox(
                            label="📜 Kịch bản hội thoại",
                            placeholder="Phương: Chào mọi người, mình là Phương...",
                            lines=8,
                            elem_classes="script-box",
                            value=(
                                "Phương: Chào mọi người, mình là Phương! Hôm nay tụi mình sẽ cùng trải nghiệm VieNeu-TTS v3 Turbo.\n\n"
                                "Dũng: Chào Phương và các bạn. Điểm ấn tượng nhất là giọng đọc 48kHz nghe cực kỳ tự nhiên, không còn cảm giác robot nữa.\n\n"
                                "Phương: Đúng rồi đó! [cười] Bạn chỉ cần nhập kịch bản thế này là có ngay một tập podcast hoàn chỉnh chỉ trong vài giây."
                            )
                        )

                        with gr.Row():
                            btn_detect_speakers = gr.Button("🔍 Quét nhân vật từ kịch bản", size="sm", variant="secondary")
                            silence_slider = gr.Slider(minimum=0, maximum=2.5, value=0.3, step=0.1, label="⏱️ Khoảng nghỉ giữa các câu (giây)")

                        # Pre-build MAX_SPEAKERS speaker slot rows
                        speaker_name_boxes = []
                        speaker_voice_dds = []
                        speaker_slot_rows = []

                        for _i in range(MAX_SPEAKERS):
                            _default_name = ""
                            _default_voice = None
                            _row_visible = False

                            if _i == 0:
                                _default_name = "Phương"
                                _default_voice = "Trúc Ly"
                                _row_visible = True
                            elif _i == 1:
                                _default_name = "Dũng"
                                _default_voice = "Thanh Bình"
                                _row_visible = True

                            with gr.Row(visible=_row_visible) as _row:
                                _name = gr.Textbox(
                                    value=_default_name,
                                    label="👤 Nhân vật",
                                    interactive=False,
                                    scale=1,
                                    min_width=120
                                )
                                _dd = gr.Dropdown(
                                    choices=PRESET_VOICES_CACHE,
                                    value=_default_voice,
                                    label="🎤 Giọng đọc",
                                    interactive=True,
                                    scale=3,
                                    allow_custom_value=True
                                )
                            speaker_slot_rows.append(_row)
                            speaker_name_boxes.append(_name)
                            speaker_voice_dds.append(_dd)

                        btn_generate_conv = gr.Button(
                            "🎭 Tạo âm thanh hội thoại",
                            variant="primary",
                            interactive=False,
                            elem_classes=["primary-action-btn"],
                        )

                    # ==================== TAB 4: TIKTOK / YOUTUBE MP4 STUDIO (HYPERFRAMES) ====================
                    with gr.Tab("🎬 Tạo Video TikTok / YouTube (.MP4)", id="video_tab", elem_id="tab-video") as video_tab:
                        vid_hf_status_md = gr.Markdown(
                            "Đang kiểm tra HyperFrames (Node.js · FFmpeg · CLI)...",
                            elem_id="vid-hf-status-src",
                            elem_classes=["sr-only"],
                        )

                        # ---- BƯỚC ① NGUỒN ÂM THANH & PHỤ ĐỀ (Spec 4.3) ----
                        with gr.Column(elem_id="vid-step-1", elem_classes=["studio-card"]):
                            gr.HTML(
                                '<div class="studio-section-head">'
                                '<h2 class="studio-section-title"><span class="step-badge" aria-hidden="true">1</span>'
                                '<span>Nguồn âm thanh &amp; phụ đề</span></h2>'
                                '</div>'
                            )
                            vid_source_mode = gr.Radio(
                                choices=[
                                    "🎙️ Tạo mới Giọng đọc từ kịch bản + Xuất luôn Video MP4",
                                    "📂 Dùng sẵn file Audio (.WAV) + Phụ đề (.SRT)",
                                ],
                                value="🎙️ Tạo mới Giọng đọc từ kịch bản + Xuất luôn Video MP4",
                                label="Nguồn âm thanh & phụ đề",
                                show_label=False,
                                elem_id="vid-source-radio",
                                elem_classes=["source-radio-cards"],
                            )

                            # Mode B: Use existing WAV + SRT (shown inside Step 1 when selected)
                            with gr.Column(visible=False, elem_id="vid-existing-box") as vid_existing_group:
                                btn_use_latest_audio = gr.Button(
                                    "Lấy tự động file Audio (.WAV) & Phụ đề (.SRT) vừa tạo",
                                    variant="secondary",
                                    size="sm",
                                    elem_id="btn-use-latest-audio",
                                )
                                with gr.Row():
                                    vid_existing_wav = gr.Audio(
                                        label="File giọng đọc (.WAV)",
                                        type="filepath",
                                        scale=2,
                                    )
                                    vid_existing_srt = gr.File(
                                        label="File phụ đề (.SRT)",
                                        file_types=[".srt"],
                                        file_count="single",
                                        type="filepath",
                                        scale=1,
                                    )

                        # Mode A: Steps ② & ③ (hidden automatically when "Dùng file có sẵn" is selected)
                        with gr.Column(visible=True, elem_id="vid-script-steps") as vid_script_group:
                            # ---- BƯỚC ② GIỌNG ĐỌC (Spec 4.4) ----
                            with gr.Column(elem_id="vid-step-2", elem_classes=["studio-card"]):
                                gr.HTML(
                                    '<div class="studio-section-head">'
                                    '<h2 class="studio-section-title"><span class="step-badge" aria-hidden="true">2</span>'
                                    '<span>Giọng đọc</span></h2>'
                                    '</div>'
                                )
                                with gr.Row(elem_id="vid-voice-row", elem_classes=["vid-voice-row"]):
                                    vid_voice_select = gr.Dropdown(
                                        choices=[],
                                        value=None,
                                        label="Giọng cho video",
                                        allow_custom_value=True,
                                        scale=3,
                                        elem_id="vid-voice-select",
                                    )
                                    vid_style_dd = gr.Dropdown(
                                        ["Tự nhiên", "Tin tức", "Kể chuyện"],
                                        value="Kể chuyện",
                                        label="Phong cách đọc",
                                        scale=1,
                                        elem_id="vid-style-dd",
                                    )

                            # ---- BƯỚC ③ KỊCH BẢN VIDEO (Spec 4.5) ----
                            with gr.Column(elem_id="vid-step-3", elem_classes=["studio-card"]):
                                gr.HTML(
                                    """
<div class="studio-section-head">
  <h2 class="studio-section-title">
    <span class="step-badge" aria-hidden="true">3</span>
    <span>Kịch bản video</span>
  </h2>
  <div class="script-head-actions">
    <button type="button" id="ui-btn-sample-med" class="script-action-btn">
      <svg aria-hidden="true" width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><path d="M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8z"/><polyline points="14 2 14 8 20 8"/></svg>
      <span>Mẫu thiền</span>
    </button>
    <button type="button" id="ui-btn-clear-script" class="script-action-btn is-danger">
      <svg aria-hidden="true" width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><polyline points="3 6 5 6 21 6"/><path d="M19 6l-1 14a2 2 0 0 1-2 2H8a2 2 0 0 1-2-2L5 6"/><path d="M10 11v6"/><path d="M14 11v6"/></svg>
      <span>Xóa</span>
    </button>
  </div>
</div>
                                    """
                                )
                                with gr.Column(elem_id="vid-editor-shell", elem_classes=["script-editor-shell"]):
                                    gr.HTML(
                                        """
<div class="script-toolbar" role="toolbar" aria-label="Chèn thẻ">
  <span class="script-toolbar-lbl">Chèn:</span>
  <div class="script-chip-group" role="group" aria-label="Thẻ ngắt nghỉ">
    <button type="button" class="tag-chip is-pause" data-insert="[nghỉ 1s] ">[nghỉ 1s]</button>
    <button type="button" class="tag-chip is-pause" data-insert="[nghỉ 2.5s] ">[nghỉ 2.5s]</button>
    <button type="button" class="tag-chip is-pause" data-insert="&#10;---&#10;" data-section-break="1">--- ngắt mục</button>
  </div>
  <span class="script-toolbar-sep" aria-hidden="true"></span>
  <div class="script-chip-group" role="group" aria-label="Thẻ cảm xúc">
    <button type="button" class="tag-chip is-emotion" data-insert="[thở dài] ">[thở dài]</button>
    <button type="button" class="tag-chip is-emotion" data-insert="[cười] ">[cười]</button>
    <button type="button" class="tag-chip is-emotion" data-insert="[hắng giọng] ">[hắng giọng]</button>
  </div>
</div>
<label for="vid-script-ta" class="sr-only">Kịch bản video</label>
                                        """
                                    )
                                    vid_script_input = gr.Textbox(
                                        label="Kịch bản video",
                                        show_label=False,
                                        lines=13,
                                        value=PROMPT_MEDITATION,
                                        placeholder="Dán hoặc nhập kịch bản tiếng Việt để tạo giọng đọc + phụ đề + xuất video MP4...",
                                        elem_id="vid-script-input",
                                        elem_classes=["vid-script-textbox"],
                                    )
                                    gr.HTML(
                                        """
<div class="script-editor-footer">
  <div class="script-footer-hint">
    Hỗ trợ: <code>...</code> nghỉ nhịp · <code>---</code> chuyển mục · <code>[nghỉ 2.5s]</code> · <code>[thở dài]</code> · <code>[cười]</code> · <code>[hắng giọng]</code>
  </div>
  <div id="vid-footer-dur" class="script-footer-dur" aria-live="polite">Độ dài video ước tính ~22s</div>
</div>
                                        """
                                    )
                                # Keep legacy Gradio button instances mounted (hidden) so existing Python handlers remain intact
                                with gr.Row(elem_classes=["sr-only"]):
                                    btn_vid_pause_1s = gr.Button("[nghỉ 1s]", elem_id="legacy-vid-p1")
                                    btn_vid_pause_25s = gr.Button("[nghỉ 2.5s]", elem_id="legacy-vid-p25")
                                    btn_vid_pause_sec = gr.Button("---", elem_id="legacy-vid-psec")
                                    btn_vid_sigh = gr.Button("[thở dài]", elem_id="legacy-vid-sigh")
                                    btn_vid_med = gr.Button("Mẫu thiền", elem_id="legacy-vid-med")
                                    btn_vid_clear = gr.Button("Xóa", elem_id="legacy-vid-clear")

                        # ---- BƯỚC ④ HÌNH ẢNH, PHỤ ĐỀ & NHẠC NỀN (Spec 4.6 — collapsed by default) ----
                        with gr.Column(elem_id="vid-step-4", elem_classes=["studio-card", "step4-card"]):
                            gr.HTML(
                                """
<button type="button" id="vid-step-4-toggle" class="step4-summary-btn" aria-expanded="false" aria-controls="vid-step-4-body">
  <span class="studio-section-title">
    <span class="step-badge" aria-hidden="true">4</span>
    <span>Hình ảnh, phụ đề &amp; nhạc nền</span>
  </span>
  <span class="step4-expand-meta">
    <span id="vid-step-4-toggle-lbl">Mở rộng</span>
    <svg id="vid-step-4-chevron" aria-hidden="true" width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><polyline points="6 9 12 15 18 9"></polyline></svg>
  </span>
</button>
                                """
                            )
                            with gr.Column(elem_id="vid-step-4-body", elem_classes=["step4-body"]):
                                with gr.Row():
                                    vid_aspect_dd = gr.Dropdown(
                                        choices=list(ASPECT_PRESETS.keys()),
                                        value=list(ASPECT_PRESETS.keys())[0],
                                        label="Tỷ lệ khung hình nền tảng",
                                        scale=1,
                                    )
                                    vid_theme_dd = gr.Dropdown(
                                        choices=list(VISUAL_THEMES.keys()),
                                        value=list(VISUAL_THEMES.keys())[0],
                                        label="Chủ đề cảnh nền chuyển động",
                                        scale=1,
                                    )

                                vid_custom_bg_file = gr.File(
                                    label="Tải lên Ảnh (.jpg/.png/.webp) hoặc Video (.mp4) làm nền",
                                    file_types=[".jpg", ".jpeg", ".png", ".webp", ".mp4", ".mov", ".webm"],
                                    file_count="single",
                                    type="filepath",
                                    visible=False,
                                )

                                with gr.Row():
                                    vid_caption_style_dd = gr.Dropdown(
                                        choices=list(CAPTION_STYLES.keys()),
                                        value=list(CAPTION_STYLES.keys())[0],
                                        label="Kiểu chữ phụ đề động",
                                        scale=1,
                                    )
                                    vid_quality_dd = gr.Dropdown(
                                        choices=list(RENDER_QUALITIES.keys()),
                                        value=list(RENDER_QUALITIES.keys())[1],
                                        label="Chất lượng xuất MP4",
                                        info="Draft nhanh ~1.5× · Master nét nhất nhưng chậm nhất.",
                                        scale=1,
                                    )

                                with gr.Row():
                                    vid_bgm_dd = gr.Dropdown(
                                        choices=list(BGM_PRESETS.keys()),
                                        value=list(BGM_PRESETS.keys())[0],
                                        label="Nhạc nền",
                                        info="Tự fade-in đầu bài & nhỏ dần cuối bài.",
                                        scale=3,
                                        min_width=240,
                                    )
                                    vid_bgm_vol = gr.Slider(
                                        minimum=0,
                                        maximum=45,
                                        value=14,
                                        step=1,
                                        label="Âm lượng nhạc nền (%)",
                                        info="Êm nhất: 12–16%.",
                                        scale=2,
                                        min_width=220,
                                    )

                                vid_custom_bgm_file = gr.Audio(
                                    label="Chọn file nhạc nền (.mp3 / .wav)",
                                    type="filepath",
                                    visible=False,
                                )

                                with gr.Row():
                                    vid_badge_input = gr.Textbox(
                                        label="Nhãn nhỏ đầu video (tùy chọn)",
                                        value="Tâm Từ · Phút Bình Yên Cuối Ngày",
                                        placeholder="Để trống nếu không muốn hiện nhãn",
                                        max_lines=1,
                                        scale=1,
                                        min_width=260,
                                    )
                                    vid_title_input = gr.Textbox(
                                        label="Tiêu đề trên video (tùy chọn)",
                                        value="Buông Bỏ Gánh Nặng · Ngủ Thật An Lành",
                                        placeholder="Để trống nếu chỉ muốn hiện phụ đề",
                                        max_lines=1,
                                        scale=1,
                                        min_width=260,
                                    )

                        with gr.Row(elem_id="vid-legacy-actions-row", elem_classes=["sr-only"]):
                            btn_preview_video = gr.Button(
                                "Xem thử 5s đầu (nhanh)",
                                variant="secondary",
                                interactive=False,
                                scale=1,
                                min_width=200,
                                elem_id="btn-preview-video",
                            )
                            btn_generate_video = gr.Button(
                                "Tạo video",
                                variant="primary",
                                interactive=False,
                                elem_classes=["primary-action-btn"],
                                scale=2,
                                min_width=260,
                                elem_id="btn-generate-video",
                            )
                        vid_estimate_md = gr.Markdown(visible=True, elem_id="vid-estimate-src", elem_classes=["sr-only"])

                generation_mode = gr.Radio(
                    ["Standard (Một lần)"],
                    value="Standard (Một lần)",
                    visible=False
                )

                # Shared Audio Pacing, Loudness & Pronunciation Settings (Collapsed cleanly by default)
                with gr.Accordion(
                    "Tùy chỉnh giọng đọc nâng cao: Nhịp ngắt nghỉ · Chuẩn âm lượng (-16 LUFS) · Từ điển phát âm",
                    open=False,
                    elem_id="shared-audio-accordion",
                ):
                    with gr.Row():
                        pause_profile_dd = gr.Dropdown(
                            choices=list(PAUSE_PROFILES.keys()),
                            value="Thiền / Hít thở chậm",
                            label="Nhịp ngắt nghỉ (dấu '...' · xuống dòng · '---')",
                            info="Tự động ngắt nhịp ở dấu '...', xuống đoạn, '---' và thẻ [nghỉ 2.5s].",
                            scale=1,
                            min_width=240,
                        )
                        loudness_preset_dd = gr.Dropdown(
                            choices=list(LOUDNESS_PRESETS.keys()),
                            value=list(LOUDNESS_PRESETS.keys())[0],
                            label="Chuẩn âm lượng & Chống rè (Mastering)",
                            info="Chuẩn TikTok/YouTube -16 LUFS, giới hạn đỉnh -1.5 dBTP không bị rè.",
                            scale=1,
                            min_width=240,
                        )
                    gr.Markdown("**Chỉnh chi tiết thời gian nghỉ (giây):** *(tự động cập nhật khi đổi Nhịp ngắt nghỉ phía trên)*")
                    with gr.Row():
                        pause_sentence_slider = gr.Slider(
                            minimum=0.10, maximum=1.50, value=0.65, step=0.05,
                            label="Nghỉ hết câu (.!?)",
                        )
                        pause_ellipsis_slider = gr.Slider(
                            minimum=0.20, maximum=3.50, value=1.80, step=0.05,
                            label="Nghỉ dấu lửng (... / …)",
                        )
                    with gr.Row():
                        pause_paragraph_slider = gr.Slider(
                            minimum=0.20, maximum=3.50, value=1.50, step=0.05,
                            label="Nghỉ xuống dòng (Đoạn mới)",
                        )
                        pause_section_slider = gr.Slider(
                            minimum=0.50, maximum=5.00, value=2.80, step=0.10,
                            label="Nghỉ chuyển mục (---)",
                        )
                    pronunciation_rules_box = gr.Textbox(
                        label="Từ điển phát âm tùy chỉnh (chỉ áp dụng khi đọc, phụ đề .SRT vẫn giữ chữ gốc)",
                        lines=2,
                        value="Ajahn Brahm = A gian Bờ ram",
                        placeholder="Mỗi dòng 1 quy tắc, ví dụ:\nTikTok = tích tóc\nan yên = an. yên",
                    )
                    with gr.Row():
                        use_batch = gr.Checkbox(
                            value=True,
                            label="Batch Processing (GPU)",
                            info="Xử lý song song nhiều đoạn cùng lúc khi có GPU."
                        )
                        max_batch_size_run = gr.Slider(
                            minimum=1,
                            maximum=32,
                            value=default_batch_size,
                            step=1,
                            label="Batch Size",
                            info="Số đoạn xử lý song song trên GPU."
                        )
                    with gr.Row():
                        temperature_slider = gr.Slider(
                            minimum=0.1, maximum=1.5, value=default_temp, step=0.1,
                            label="Temperature (Độ biểu cảm)",
                            info="0.7–0.8 là cân bằng nhất giữa tự nhiên và ổn định."
                        )
                        max_chars_chunk_slider = gr.Slider(
                            minimum=128, maximum=512,
                            value=256, step=32,
                            label="Max ký tự mỗi đoạn",
                            info="Mặc định 256 ký tự/đoạn để tránh ngắt nghỉ bất thường."
                        )

                # State to track current mode, latest SRT file & latest HyperFrames project dir
                current_mode_state = gr.State("video_mode")
                srt_file_state = gr.State(None)
                hf_proj_dir_state = gr.State(None)

            # --- RIGHT COLUMN (flex: 1 1 420px) ---
            with gr.Column(scale=2, elem_id="studio-right-col", elem_classes=["studio-right-col"]):
                # ---- 4.7 THẺ "ĐANG DỰNG VIDEO" (Gộp Tiến độ + Ước tính + Dừng · 4 trạng thái) ----
                gr.HTML(
                    """
<section id="studio-progress-card" class="studio-card progress-card" data-state="idle" aria-labelledby="prog-card-heading">
  <div class="prog-announce sr-only" id="prog-sr-live" aria-live="polite" aria-atomic="true"></div>

  <!-- STATE: IDLE -->
  <div class="prog-view prog-view-idle">
    <div class="studio-section-head">
      <h2 id="prog-card-heading" class="studio-section-title">Ước tính thời gian</h2>
      <span id="prog-idle-model-pill" class="prog-step-pill is-subtle">Đang nạp mô hình...</span>
    </div>
    <div class="metrics-grid">
      <div class="metric-cell">
        <span class="metric-lbl">Độ dài video</span>
        <strong id="idle-vid-dur" class="metric-val">~0 phút 22s</strong>
      </div>
      <div class="metric-cell">
        <span class="metric-lbl">Ước tính xử lý</span>
        <strong id="idle-est-dur" class="metric-val">~2 phút 13s</strong>
      </div>
      <div class="metric-cell">
        <span class="metric-lbl">Luồng song song</span>
        <strong id="idle-threads" class="metric-val">4 luồng</strong>
      </div>
    </div>
    <p id="idle-cap-note" class="prog-cap-note">
      Chỉ dừng khi một luồng treo &gt;3 phút 00s · trần tổng 30 phút 00s
    </p>
    <div id="idle-video-ctas" class="prog-cta-stack">
      <button type="button" id="ui-btn-create-video" class="studio-primary-cta" disabled>
        <svg aria-hidden="true" width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><polygon points="5 3 19 12 5 21 5 3"></polygon></svg>
        <span id="ui-btn-create-video-lbl">Tạo video</span>
      </button>
      <button type="button" id="ui-btn-preview-video" class="studio-secondary-cta" disabled>
        <svg aria-hidden="true" width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><path d="M1 12s4-8 11-8 11 8 11 8-4 8-11 8-11-8-11-8z"></path><circle cx="12" cy="12" r="3"></circle></svg>
        <span id="ui-btn-preview-video-lbl">Xem thử 5s đầu (Draft nhanh)</span>
      </button>
    </div>
  </div>

  <!-- STATE: RUNNING -->
  <div class="prog-view prog-view-running" hidden>
    <div class="studio-section-head">
      <h2 id="run-heading" class="studio-section-title">Đang dựng video</h2>
      <span id="run-step-pill" class="prog-step-pill">
        <span class="pulse-dot" aria-hidden="true"></span>
        <span id="run-step-text">Bước 2/2 · Dựng Video</span>
      </span>
    </div>
    <div class="run-phase-row">
      <div class="run-phase-titles">
        <div id="run-phase-label" class="run-phase-main">Đang xuất MP4</div>
        <div id="run-subphase-label" class="run-phase-sub">Kết xuất khung hình chuyển động</div>
      </div>
      <div id="run-pct-big" class="run-pct-big">0%</div>
    </div>
    <progress id="run-native-progress" class="sr-only" max="100" value="0">0%</progress>
    <div class="run-bar-track" role="progressbar" aria-label="Tiến độ xử lý" aria-valuemin="0" aria-valuemax="100" aria-valuenow="0" id="run-bar-aria">
      <div id="run-bar-fill" class="run-bar-fill" style="width: 0%"></div>
    </div>
    <div class="run-bar-meta">
      <span id="run-frames-text">Đang chuẩn bị khung hình</span>
      <span id="run-threads-text">4 luồng song song</span>
    </div>
    <div class="metrics-grid">
      <div class="metric-cell">
        <span class="metric-lbl">Đã chạy</span>
        <strong id="run-elapsed" class="metric-val">0 phút 00s</strong>
      </div>
      <div class="metric-cell">
        <span class="metric-lbl">Còn lại</span>
        <strong id="run-remaining" class="metric-val">Đang tính...</strong>
      </div>
      <div class="metric-cell">
        <span class="metric-lbl">Ước tính ban đầu</span>
        <strong id="run-est-init" class="metric-val">~2 phút 13s</strong>
      </div>
    </div>
    <div id="run-warn-banner" class="prog-warn-banner">
      <svg aria-hidden="true" width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M10.29 3.86L1.82 18a2 2 0 0 0 1.71 3h16.94a2 2 0 0 0 1.71-3L13.71 3.86a2 2 0 0 0-3.42 0z"></path><line x1="12" y1="9" x2="12" y2="13"></line><line x1="12" y1="17" x2="12.01" y2="17"></line></svg>
      <span id="run-warn-text">Chỉ tự dừng khi một luồng treo &gt;3 phút 00s · trần tổng 30 phút 00s.</span>
    </div>
    <button type="button" id="ui-btn-stop" class="studio-stop-btn">
      <svg aria-hidden="true" width="14" height="14" viewBox="0 0 24 24" fill="currentColor"><rect x="4" y="4" width="16" height="16" rx="2"></rect></svg>
      <span>Dừng xử lý</span>
    </button>
  </div>

  <!-- STATE: DONE -->
  <div class="prog-view prog-view-done" hidden>
    <div class="studio-section-head">
      <h2 class="studio-section-title">Hoàn tất</h2>
      <span id="done-time-pill" class="engine-pill is-ready">
        <span class="engine-dot" aria-hidden="true"></span>
        <span id="done-time-text">Hoàn thành</span>
      </span>
    </div>
    <p id="done-summary-text" class="prog-done-desc">
      Đã xử lý xong. Bạn có thể nghe thử và tải file ở khung Kết quả xuất bản bên dưới.
    </p>
    <div id="done-video-ctas" class="prog-cta-stack">
      <button type="button" id="ui-btn-again-video" class="studio-primary-cta">
        <svg aria-hidden="true" width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><polygon points="5 3 19 12 5 21 5 3"></polygon></svg>
        <span>Tạo video lại</span>
      </button>
    </div>
  </div>

  <!-- STATE: ERROR / STOPPED -->
  <div class="prog-view prog-view-error" hidden>
    <div class="studio-section-head">
      <h2 id="err-heading" class="studio-section-title is-danger-title">Chưa hoàn tất</h2>
      <span id="err-badge" class="engine-pill is-error">
        <span class="engine-dot" aria-hidden="true"></span>
        <span id="err-badge-text">Đã dừng</span>
      </span>
    </div>
    <div id="err-message-box" class="prog-error-box">
      Đã dừng xử lý.
    </div>
    <button type="button" id="ui-btn-retry" class="studio-primary-cta">
      <svg aria-hidden="true" width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><polyline points="23 4 23 10 17 10"></polyline><path d="M20.49 15a9 9 0 1 1-2.12-9.36L23 10"></path></svg>
      <span>Thử lại</span>
    </button>
  </div>
</section>
                    """,
                    elem_id="studio-progress-host",
                )
                btn_open_hf_editor = gr.Button(
                    "Mở chỉnh sửa chi tiết trong HyperFrames Timeline Editor",
                    variant="secondary",
                    size="sm",
                    visible=False,
                    elem_id="btn-open-hf-editor",
                )
                hf_editor_link_md = gr.Markdown(visible=False, elem_id="hf-editor-link-md")

                # ---- 4.8 KẾT QUẢ XUẤT BẢN (Player + 3 Slot tải xuống) ----
                with gr.Column(elem_id="studio-results-card", elem_classes=["studio-card", "results-card"]):
                    gr.HTML(
                        """
<div class="studio-section-head results-head">
  <h2 class="studio-section-title">Kết quả xuất bản</h2>
  <span class="results-spec-meta">48kHz · -16 LUFS</span>
</div>
                        """
                    )
                    video_output = gr.Video(
                        label="Xem trước Video MP4",
                        visible=False,
                        autoplay=True,
                        elem_id="video-output-player",
                    )
                    gr.HTML(
                        """
<div id="audio-empty-placeholder" class="audio-empty-box" aria-label="Trình phát âm thanh đang chờ kết quả">
  <button type="button" class="audio-play-btn" disabled aria-label="Phát âm thanh">
    <svg aria-hidden="true" width="18" height="18" viewBox="0 0 24 24" fill="currentColor"><polygon points="6 4 20 12 6 20 6 4"></polygon></svg>
  </button>
  <div class="audio-empty-track-col">
    <div class="audio-empty-rail" aria-hidden="true"></div>
    <div class="audio-empty-meta">
      <span class="audio-empty-time">0:00</span>
      <span class="audio-empty-hint">Audio sẵn sàng sau khi xử lý xong</span>
      <span class="audio-empty-time">0:00</span>
    </div>
  </div>
</div>
                        """,
                        elem_id="audio-empty-host",
                    )
                    audio_output = gr.Audio(
                        label="Trình phát Audio chuẩn hóa (48kHz · -16 LUFS)",
                        show_label=False,
                        type="filepath",
                        autoplay=True,
                        elem_id="audio-output-player",
                    )
                    gr.HTML(
                        """
<div class="dl-slots-grid" role="group" aria-label="Tải xuống tệp xuất bản">
  <button type="button" id="ui-dl-mp4" class="dl-slot" disabled>
    <svg aria-hidden="true" width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><rect x="2" y="3" width="20" height="18" rx="3"></rect><polygon points="10 8.5 16 12 10 15.5 10 8.5"></polygon></svg>
    <span class="dl-slot-title">Video .MP4</span>
  </button>
  <button type="button" id="ui-dl-wav" class="dl-slot" disabled>
    <svg aria-hidden="true" width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><path d="M9 18V5l12-2v13"></path><circle cx="6" cy="18" r="3"></circle><circle cx="18" cy="16" r="3"></circle></svg>
    <span class="dl-slot-title">Audio .WAV</span>
  </button>
  <button type="button" id="ui-dl-srt" class="dl-slot" disabled>
    <svg aria-hidden="true" width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><path d="M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8z"></path><polyline points="14 2 14 8 20 8"></polyline><line x1="16" y1="13" x2="8" y2="13"></line><line x1="16" y1="17" x2="8" y2="17"></line></svg>
    <span class="dl-slot-title">Phụ đề .SRT</span>
  </button>
</div>
                        """,
                        elem_id="dl-slots-host",
                    )

                # Hidden data sources feeding the unified Progress & Results cards above
                with gr.Column(elem_classes=["sr-only"]):
                    status_output = gr.Textbox(
                        label="Trạng thái & Tiến độ xử lý",
                        elem_id="status-output-src",
                        elem_classes=["status-box"],
                        value="✨ Sẵn sàng. Chọn giọng, nhập văn bản và nhấn Tạo giọng nói hoặc Xuất Video MP4!",
                        lines=2,
                        interactive=False,
                    )
                    estimate_output = gr.Textbox(
                        label="Ước tính thời gian",
                        elem_id="estimate-output-src",
                        elem_classes=["estimate-box"],
                        lines=1,
                        interactive=False,
                        visible=True,
                    )
                    btn_stop = gr.Button("Dừng", variant="stop", interactive=False, elem_id="btn-stop-real")
                    download_mp4_btn = gr.DownloadButton(
                        "Video .MP4",
                        variant="primary",
                        visible=False,
                        elem_classes="download-btn",
                        elem_id="dl-mp4-real",
                    )
                    download_btn = gr.DownloadButton(
                        "Audio .WAV",
                        variant="primary",
                        visible=False,
                        elem_classes="download-btn",
                        elem_id="dl-wav-real",
                    )
                    download_srt_btn = gr.DownloadButton(
                        "Phụ đề .SRT",
                        variant="secondary",
                        visible=False,
                        elem_classes="download-btn",
                        elem_id="dl-srt-real",
                    )

                # ---- 4.9 HƯỚNG DẪN SẢN XUẤT VIDEO (Collapsed <details> by default) ----
                gr.HTML(
                    """
<details id="studio-guide-details" class="studio-card guide-details">
  <summary class="guide-summary">
    <span class="guide-summary-left">
      <svg aria-hidden="true" width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><circle cx="12" cy="12" r="10"></circle><line x1="12" y1="16" x2="12" y2="12"></line><line x1="12" y1="8" x2="12.01" y2="8"></line></svg>
      <span>Hướng dẫn sản xuất video</span>
    </span>
    <svg class="guide-chevron" aria-hidden="true" width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><polyline points="6 9 12 15 18 9"></polyline></svg>
  </summary>
  <div class="guide-body">
    <ul class="guide-list">
      <li><strong>Ngắt nghỉ tự nhiên:</strong> <code>...</code> để nghỉ nhịp, dòng <code>---</code> để chuyển mục, <code>[nghỉ 2.5s]</code> cho chỗ hít thở.</li>
      <li><strong>Âm lượng TikTok:</strong> tự cân bằng về -16 LUFS, khóa trần -1.5 dBTP.</li>
      <li><strong>Phụ đề .SRT:</strong> khớp kịch bản gốc cho CapCut/Premiere, không lỗi nghe nhầm.</li>
      <li><strong>Cảm xúc AI:</strong> chèn <code>[cười]</code>, <code>[thở dài]</code>, <code>[hắng giọng]</code> vào câu.</li>
    </ul>
    <p class="guide-watermark-note">
      <svg aria-hidden="true" width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><rect x="3" y="11" width="18" height="11" rx="2" ry="2"></rect><path d="M7 11V7a5 5 0 0 1 10 0v4"></path></svg>
      <span>Audio có đóng dấu bản quyền ẩn (Watermarker) để định danh AI.</span>
    </p>
  </div>
</details>
                    """,
                    elem_id="studio-guide-host",
                )
        
        codec_select.change(
            on_codec_change, 
            inputs=[codec_select, current_mode_state], 
            outputs=[tab_custom, tabs, current_mode_state]
        )
        
        # Bind tab events to update state
        tab_custom.select(lambda: "custom_mode", outputs=current_mode_state)
        tab_preset.select(lambda: "preset_mode", outputs=current_mode_state)
        conv_tab.select(lambda: "conv_mode", outputs=current_mode_state)
        video_tab.select(lambda: "video_mode", outputs=current_mode_state)
        
        custom_audio.change(validate_audio_duration, inputs=[custom_audio], outputs=[cloning_warning_msg])
        
        # Connect one-click sample buttons
        btn_sample_binh.click(fn=lambda: load_sample_audio("Bình (Bắc - Nam)"), outputs=[custom_audio, custom_text, cloning_warning_msg])
        btn_sample_ly.click(fn=lambda: load_sample_audio("Ly (Bắc - Nữ)"), outputs=[custom_audio, custom_text, cloning_warning_msg])
        btn_sample_ngoc.click(fn=lambda: load_sample_audio("Ngọc (Bắc - Nữ)"), outputs=[custom_audio, custom_text, cloning_warning_msg])
        btn_sample_vinh.click(fn=lambda: load_sample_audio("Vĩnh (Nam - Nam)"), outputs=[custom_audio, custom_text, cloning_warning_msg])
        btn_sample_doan.click(fn=lambda: load_sample_audio("Đoan (Nam - Nữ)"), outputs=[custom_audio, custom_text, cloning_warning_msg])
        btn_sample_tuyen.click(fn=lambda: load_sample_audio("Tuyên (Bắc - Nam)"), outputs=[custom_audio, custom_text, cloning_warning_msg])

        def append_section_break(text):
            t = (text or "").rstrip()
            return (t + "\n---\n") if t else "---\n"

        def on_pause_profile_change(profile_name):
            s_p, e_p, p_p, sec_p = PAUSE_PROFILES.get(profile_name, (0.28, 0.85, 0.65, 1.60))
            return gr.update(value=s_p), gr.update(value=e_p), gr.update(value=p_p), gr.update(value=sec_p)

        pause_profile_dd.change(
            fn=on_pause_profile_change,
            inputs=[pause_profile_dd],
            outputs=[pause_sentence_slider, pause_ellipsis_slider, pause_paragraph_slider, pause_section_slider],
        )

        # Connect emotion tags, pause tags & quick prompts in Clone tab
        btn_tag_laugh.click(fn=lambda t: append_emotion_tag(t, "[cười]"), inputs=[text_input_clone], outputs=[text_input_clone])
        btn_tag_sigh.click(fn=lambda t: append_emotion_tag(t, "[thở dài]"), inputs=[text_input_clone], outputs=[text_input_clone])
        btn_tag_throat.click(fn=lambda t: append_emotion_tag(t, "[hắng giọng]"), inputs=[text_input_clone], outputs=[text_input_clone])
        btn_pause_1s_clone.click(fn=lambda t: append_emotion_tag(t, "[nghỉ 1s]"), inputs=[text_input_clone], outputs=[text_input_clone])
        btn_pause_25s_clone.click(fn=lambda t: append_emotion_tag(t, "[nghỉ 2.5s]"), inputs=[text_input_clone], outputs=[text_input_clone])
        btn_pause_sec_clone.click(fn=append_section_break, inputs=[text_input_clone], outputs=[text_input_clone])

        btn_prompt_intro.click(fn=lambda: PROMPT_INTRO, outputs=[text_input_clone])
        btn_prompt_med.click(fn=lambda: PROMPT_MEDITATION, outputs=[text_input_clone])
        btn_prompt_news.click(fn=lambda: PROMPT_NEWS, outputs=[text_input_clone])
        btn_prompt_story.click(fn=lambda: PROMPT_STORY, outputs=[text_input_clone])
        btn_clear_clone.click(fn=lambda: "", outputs=[text_input_clone])

        # Connect emotion tags, pause tags & quick prompts in Preset tab
        btn_tag_laugh_preset.click(fn=lambda t: append_emotion_tag(t, "[cười]"), inputs=[text_input_preset], outputs=[text_input_preset])
        btn_tag_sigh_preset.click(fn=lambda t: append_emotion_tag(t, "[thở dài]"), inputs=[text_input_preset], outputs=[text_input_preset])
        btn_tag_throat_preset.click(fn=lambda t: append_emotion_tag(t, "[hắng giọng]"), inputs=[text_input_preset], outputs=[text_input_preset])
        btn_pause_1s_preset.click(fn=lambda t: append_emotion_tag(t, "[nghỉ 1s]"), inputs=[text_input_preset], outputs=[text_input_preset])
        btn_pause_25s_preset.click(fn=lambda t: append_emotion_tag(t, "[nghỉ 2.5s]"), inputs=[text_input_preset], outputs=[text_input_preset])
        btn_pause_sec_preset.click(fn=append_section_break, inputs=[text_input_preset], outputs=[text_input_preset])

        btn_prompt_intro_preset.click(fn=lambda: PROMPT_INTRO, outputs=[text_input_preset])
        btn_prompt_med_preset.click(fn=lambda: PROMPT_MEDITATION, outputs=[text_input_preset])
        btn_prompt_news_preset.click(fn=lambda: PROMPT_NEWS, outputs=[text_input_preset])
        btn_prompt_story_preset.click(fn=lambda: PROMPT_STORY, outputs=[text_input_preset])
        btn_clear_preset.click(fn=lambda: "", outputs=[text_input_preset])

        # Live character/word/chunk counters
        text_input_preset.change(
            fn=format_text_stats,
            inputs=[text_input_preset, max_chars_chunk_slider],
            outputs=[text_stats_preset],
        )
        text_input_clone.change(
            fn=format_text_stats,
            inputs=[text_input_clone, max_chars_chunk_slider],
            outputs=[text_stats_clone],
        )

        # Handle saving cloned voice to presets
        def handle_save_cloned_voice(name, desc, gender, audio_path, denoise, style):
            global tts, PRESET_VOICES_CACHE, CONV_VOICES_CACHE
            no_slot_updates = [gr.update()] * MAX_SPEAKERS

            if not name or not str(name).strip():
                return (
                    gr.update(value='<div class="status-badge warning-badge">⚠️ Vui lòng nhập <strong>Tên giọng đọc</strong> trước khi lưu.</div>', visible=True),
                    gr.update(),
                    *no_slot_updates
                )

            name = str(name).strip()

            if not audio_path or not os.path.exists(audio_path):
                return (
                    gr.update(value='<div class="status-badge warning-badge">⚠️ Vui lòng <strong>thu âm hoặc tải lên file âm thanh mẫu</strong> (3–8 giây) trước khi lưu.</div>', visible=True),
                    gr.update(),
                    *no_slot_updates
                )

            if tts is None:
                return (
                    gr.update(value='<div class="status-badge warning-badge">⚠️ Mô hình chưa sẵn sàng. Vui lòng chờ mô hình nạp xong rồi thử lại.</div>', visible=True),
                    gr.update(),
                    *no_slot_updates
                )

            try:
                gender_val = "male" if gender == "Nam" else ("female" if gender == "Nữ" else "other")
                desc_val = desc.strip() if desc else f"{gender} · Tự nhiên"

                if hasattr(tts, "add_voice"):
                    tts.add_voice(
                        name=name,
                        ref_audio=audio_path,
                        denoise=denoise,
                        description=desc_val,
                        gender=gender_val,
                        style=STYLE_LABEL_TO_KEY.get(style, "tu_nhien"),
                        save=True
                    )
                else:
                    return (
                        gr.update(value=f'<div class="status-badge warning-badge">❌ Backend hiện tại ({type(tts).__name__}) không hỗ trợ lưu giọng.</div>', visible=True),
                        gr.update(),
                        *no_slot_updates
                    )

                # Refresh voice list
                try:
                    voices = tts.list_preset_voices()
                except Exception:
                    voices = []

                if voices:
                    is_tuple = isinstance(voices[0], tuple)
                    if is_tuple:
                        voices.sort(key=lambda x: (0 if "⭐" in str(x[0]) else 1, str(x[0])))
                    else:
                        voices.sort(key=lambda x: (0 if "⭐" in str(x) else 1, str(x)))
                    PRESET_VOICES_CACHE = voices

                    def _check_podcast(v_id):
                        val = tts._preset_voices.get(v_id, {}).get('podcast', True)
                        if isinstance(val, str):
                            return val.strip().lower() == "true"
                        return bool(val)

                    CONV_VOICES_CACHE = [v for v in voices if _check_podcast(v[1] if isinstance(v, tuple) else v)]
                    voice_select_update = gr.update(choices=voices, value=name, interactive=True)
                    slot_updates = [gr.update(choices=CONV_VOICES_CACHE)] * MAX_SPEAKERS
                else:
                    voice_select_update = gr.update()
                    slot_updates = no_slot_updates

                success_html = (
                    f'<div class="status-badge success-badge">'
                    f'✨ <strong>Đã lưu thành công!</strong> Giọng <strong>"{name}"</strong> đã được lưu vĩnh viễn vào hệ thống.<br>'
                    f'💡 Bạn có thể chuyển sang Tab <strong>"👤 Giọng đọc có sẵn"</strong> hoặc <strong>"🎭 Hội thoại đa nhân vật"</strong> để sử dụng ngay!'
                    f'</div>'
                )
                return (
                    gr.update(value=success_html, visible=True),
                    voice_select_update,
                    *slot_updates
                )

            except Exception as e:
                import traceback
                traceback.print_exc()
                err_html = f'<div class="status-badge warning-badge">❌ Lỗi khi lưu giọng: {str(e)}</div>'
                return (
                    gr.update(value=err_html, visible=True),
                    gr.update(),
                    *no_slot_updates
                )

        btn_save_cloned_voice.click(
            fn=handle_save_cloned_voice,
            inputs=[
                save_voice_name_input,
                save_voice_desc_input,
                save_voice_gender_input,
                custom_audio,
                denoise_checkbox,
                style_dropdown
            ],
            outputs=[
                save_voice_status,
                voice_select,
                *speaker_voice_dds
            ]
        )

        # --- Custom Model Event Handlers ---

        def on_backbone_change(choice):
            is_custom = (choice == "Custom Model")
            is_v3 = "v3" in (choice or "").lower()
            is_v2_gpu = (choice == "VieNeu-TTS-v2 (GPU)")
            clone_ok = is_v3 or is_v2_gpu
            print(f"   🔄 Backbone changed to: {choice}")
            
            # 1. Device logic
            is_hw_accel_supported = "(GPU)" in choice or "v2-Turbo" in choice or "v3" in choice.lower() or is_custom
            if is_hw_accel_supported:
                dev_choices = get_available_devices()
                initial_dev = "Auto"
            else:
                dev_choices = ["CPU"]
                initial_dev = "CPU"
            
            # 2. Parameter logic
            if is_v3:
                codec_update = gr.update(value="VieNeu-Codec", interactive=False)
                text_update = gr.update(value=DEFAULT_TEXT_V3)
                temp_update = gr.update(value=0.7)
            elif "Turbo" in choice:
                codec_update = gr.update(value="VieNeu-Codec", interactive=False)
                text_update = gr.update(value=DEFAULT_TEXT_TURBO)
                temp_update = gr.update(value=0.4)
            elif "(CPU)" in choice:
                codec_update = gr.update(value="NeuCodec (ONNX)", interactive=False)
                text_update = gr.update(value=DEFAULT_TEXT_GPU)
                temp_update = gr.update(value=0.7)
            else:
                codec_update = gr.update(value="NeuCodec (Distill)", interactive=False)
                text_update = gr.update(value=DEFAULT_TEXT_GPU)
                temp_update = gr.update(value=0.7)

            if is_v2_gpu:
                clone_info_update = gr.update(value=(
                    "ℹ️ **Voice Cloning (VieNeu-TTS v2).** Tải lên audio mẫu 3–5 giây "
                    "và **nhập đúng nội dung** của audio đó (kể cả dấu câu) — v2 cần "
                    "reference transcript để clone giọng."
                ))
            else:
                clone_info_update = gr.update(value=(
                    "🎙️ **Nhân bản giọng nói tức thì (Zero-shot Voice Cloning):** "
                    "Thu âm trực tiếp từ micro hoặc tải lên file âm thanh mẫu (3–8 giây). "
                    "VieNeu-TTS v3 sẽ tự động phân tích và sao chép ngữ điệu của người nói."
                ))

            return (
                gr.update(visible=is_custom),
                codec_update,
                text_update,
                temp_update,
                gr.update(choices=dev_choices, value=initial_dev),
                gr.update(visible=clone_ok),   # tab_custom
                gr.update(value=32 if is_v3 else 4),  # max_batch_size_run
                gr.update(visible=not is_v3),  # use_lmdeploy_cb
                gr.update(visible=is_v2_gpu),  # custom_text
                clone_info_update,             # clone_info_md
                gr.update(value=256),  # max_chars_chunk_slider
            )

        backbone_select.change(
            on_backbone_change,
            inputs=[backbone_select],
            outputs=[
                custom_model_group,
                codec_select,
                text_input_preset,
                temperature_slider,
                device_choice,
                tab_custom,
                max_batch_size_run,
                use_lmdeploy_cb,
                custom_text,
                clone_info_md,
                max_chars_chunk_slider,
            ]
        )
        
        custom_backbone_model_id.change(
            on_custom_id_change,
            inputs=[custom_backbone_model_id],
            outputs=[custom_backbone_base_model, custom_audio, custom_text]
        )

        btn_load.click(
            fn=load_model,
            inputs=[backbone_select, codec_select, device_choice, use_lmdeploy_cb,
                    custom_backbone_model_id, custom_backbone_base_model, custom_backbone_hf_token],
            outputs=[model_status, btn_generate_clone, btn_generate_preset, btn_generate_conv, btn_load, btn_stop, voice_select,
                     tab_preset, tab_custom, tabs, current_mode_state,
                     conv_tab,
                     *speaker_voice_dds]
        )
        
        # --- PDF Upload Event Handlers ---
        def on_pdf_upload(pdf_file):
            """Extract text from uploaded PDF and populate text input."""
            if not pdf_file:
                return gr.update(), gr.update(visible=False)
            extracted = extract_text_from_pdf(pdf_file)
            if extracted.startswith("⚠️"):
                return gr.update(), gr.update(value=extracted, visible=True)
            char_count = len(extracted)
            return (
                gr.update(value=extracted),
                gr.update(
                    value=f"✅ Đã trích xuất **{char_count:,}** ký tự từ file PDF. Bạn có thể chỉnh sửa văn bản bên dưới.",
                    visible=True
                )
            )

        pdf_upload.change(
            fn=on_pdf_upload,
            inputs=[pdf_upload],
            outputs=[text_input_preset, pdf_status]
        )
        btn_extract_pdf.click(
            fn=on_pdf_upload,
            inputs=[pdf_upload],
            outputs=[text_input_preset, pdf_status]
        )

        # --- Conversation Event Handlers ---
        btn_detect_speakers.click(
            fn=extract_speakers_from_script,
            inputs=[conv_script_input],
            outputs=speaker_name_boxes + speaker_voice_dds + speaker_slot_rows
        )
        
        def _prepare_generation_ui():
            return gr.update(visible=False), gr.update(visible=False), gr.update(interactive=True)

        def _finish_generation_ui(audio_path, srt_path):
            has_audio = bool(audio_path and os.path.exists(audio_path))
            has_srt = bool(srt_path and os.path.exists(srt_path))
            return (
                gr.update(value=audio_path, visible=has_audio) if has_audio else gr.update(visible=False),
                gr.update(value=srt_path, visible=has_srt) if has_srt else gr.update(visible=False),
                gr.update(interactive=False),
            )

        conv_start_ev = btn_generate_conv.click(
            fn=_prepare_generation_ui,
            outputs=[download_btn, download_srt_btn, btn_stop],
            queue=False,
        )
        conv_gen_event = conv_start_ev.then(
            fn=synthesize_conversation_with_empty_estimate,
            inputs=[conv_script_input,
                    *speaker_name_boxes,
                    *speaker_voice_dds,
                    silence_slider, temperature_slider, max_chars_chunk_slider,
                    session_id_state, loudness_preset_dd, pronunciation_rules_box],
            outputs=[audio_output, status_output, estimate_output, srt_file_state],
            concurrency_limit=1,
        )
        conv_gen_event.then(
            fn=_finish_generation_ui,
            inputs=[audio_output, srt_file_state],
            outputs=[download_btn, download_srt_btn, btn_stop],
            queue=False,
        )

        # --- Auto-adjust Temperature on Tab Switch ---
        conv_tab.select(
            fn=lambda bb: gr.update(value=0.8 if "v3" in (bb or "").lower() else 1.0),
            inputs=backbone_select,
            outputs=temperature_slider
        )
        tab_custom.select(
            fn=lambda bb: gr.update(value=0.7 if "v3" in (bb or "").lower() else default_temp),
            inputs=backbone_select,
            outputs=temperature_slider
        )
        tab_preset.select(
            fn=lambda bb: gr.update(value=0.7 if "v3" in (bb or "").lower() else default_temp),
            inputs=backbone_select,
            outputs=temperature_slider
        )

        # --- Voice Cloning Generation Handler ---
        clone_start_ev = btn_generate_clone.click(
            fn=_prepare_generation_ui,
            outputs=[download_btn, download_srt_btn, btn_stop],
            queue=False,
        )
        gen_event_clone = clone_start_ev.then(
            fn=synthesize_speech_with_estimate,
            inputs=[text_input_clone, voice_select, custom_audio, custom_text, gr.State("custom_mode"),
                    generation_mode, use_batch, max_batch_size_run,
                    temperature_slider, max_chars_chunk_slider,
                    style_dropdown, denoise_checkbox, session_id_state,
                    pause_sentence_slider, pause_ellipsis_slider, pause_paragraph_slider, pause_section_slider,
                    loudness_preset_dd, pronunciation_rules_box],
            outputs=[audio_output, status_output, estimate_output, srt_file_state],
            concurrency_limit=1,
        )
        gen_event_clone.then(
            fn=_finish_generation_ui,
            inputs=[audio_output, srt_file_state],
            outputs=[download_btn, download_srt_btn, btn_stop],
            queue=False,
        )

        # --- Preset Voice Generation Handler ---
        preset_start_ev = btn_generate_preset.click(
            fn=_prepare_generation_ui,
            outputs=[download_btn, download_srt_btn, btn_stop],
            queue=False,
        )
        gen_event_preset = preset_start_ev.then(
            fn=synthesize_speech_with_estimate,
            inputs=[text_input_preset, voice_select, custom_audio, custom_text, gr.State("preset_mode"),
                    generation_mode, use_batch, max_batch_size_run,
                    temperature_slider, max_chars_chunk_slider,
                    style_dropdown_preset, denoise_checkbox, session_id_state,
                    pause_sentence_slider, pause_ellipsis_slider, pause_paragraph_slider, pause_section_slider,
                    loudness_preset_dd, pronunciation_rules_box],
            outputs=[audio_output, status_output, estimate_output, srt_file_state],
            concurrency_limit=1,
        )
        gen_event_preset.then(
            fn=_finish_generation_ui,
            inputs=[audio_output, srt_file_state],
            outputs=[download_btn, download_srt_btn, btn_stop],
            queue=False,
        )

        def _sync_video_tab_ready(mode_val=None):
            """Sync Tab 4 voice dropdown & button readiness whenever model loads or voices update."""
            global model_loaded, tts, PRESET_VOICES_CACHE
            default_v = _pick_default_voice(
                PRESET_VOICES_CACHE, getattr(tts, "_default_voice", None) if tts is not None else None
            )
            # "Use existing WAV" mode never needs the model; "Generate new" needs it loaded.
            is_new = "Tạo mới" in (mode_val or "")
            ready = bool(model_loaded) or not is_new
            return (
                gr.update(choices=PRESET_VOICES_CACHE, value=default_v, interactive=True) if PRESET_VOICES_CACHE else gr.update(),
                gr.update(interactive=ready),
                gr.update(interactive=ready),
            )

        # --- Tab 4: Video Studio UI Toggles & Chip Wiring ---
        def _on_vid_source_mode_change(mode_val):
            is_new = "Tạo mới" in (mode_val or "")
            btn_lbl = "Tạo video"
            ready = bool(model_loaded) or not is_new
            return (
                gr.update(visible=is_new),
                gr.update(visible=not is_new),
                gr.update(value=btn_lbl, interactive=ready),
                gr.update(interactive=ready),
            )

        vid_source_mode.change(
            fn=_on_vid_source_mode_change,
            inputs=[vid_source_mode],
            outputs=[vid_script_group, vid_existing_group, btn_generate_video, btn_preview_video],
        )

        vid_theme_dd.change(
            fn=lambda th: (
                gr.update(visible=True)
                if VISUAL_THEMES.get(th) == "custom_media"
                else gr.update(visible=False, value=None)
            ),
            inputs=[vid_theme_dd],
            outputs=[vid_custom_bg_file],
        )

        vid_bgm_dd.change(
            fn=lambda bm: gr.update(visible=(BGM_PRESETS.get(bm) == "custom_bgm")),
            inputs=[vid_bgm_dd],
            outputs=[vid_custom_bgm_file],
        )

        btn_vid_pause_1s.click(fn=lambda t: append_emotion_tag(t, "[nghỉ 1s]"), inputs=[vid_script_input], outputs=[vid_script_input])
        btn_vid_pause_25s.click(fn=lambda t: append_emotion_tag(t, "[nghỉ 2.5s]"), inputs=[vid_script_input], outputs=[vid_script_input])
        btn_vid_pause_sec.click(fn=append_section_break, inputs=[vid_script_input], outputs=[vid_script_input])
        btn_vid_sigh.click(fn=lambda t: append_emotion_tag(t, "[thở dài]"), inputs=[vid_script_input], outputs=[vid_script_input])
        btn_vid_med.click(fn=lambda: PROMPT_MEDITATION, outputs=[vid_script_input])
        btn_vid_clear.click(fn=lambda: "", outputs=[vid_script_input])

        def _copy_latest_audio_to_video_tab(latest_wav, latest_srt):
            return gr.update(value=latest_wav), gr.update(value=latest_srt)

        btn_use_latest_audio.click(
            fn=_copy_latest_audio_to_video_tab,
            inputs=[audio_output, srt_file_state],
            outputs=[vid_existing_wav, vid_existing_srt],
        )

        def generate_full_video_pipeline(
            source_mode,
            script_text,
            voice_choice,
            style_choice,
            existing_wav,
            existing_srt,
            aspect_label,
            theme_label,
            custom_bg_file,
            caption_style_label,
            quality_label,
            bgm_label,
            bgm_vol_pct,
            custom_bgm_file,
            badge_text,
            title_text,
            use_batch_val,
            max_bs_val,
            temp_val,
            max_chars_val,
            p_sent,
            p_ell,
            p_para,
            p_sec,
            loudness_mode_val,
            pronun_rules_val,
            preview=False,
        ):
            """1-click end-to-end pipeline: (Optional VieNeu-TTS + SRT) -> HyperFrames HTML/GSAP -> MP4.

            With `preview=True` only the opening of the script is voiced and the first
            `PREVIEW_SECONDS` are rendered at Draft quality.
            """
            _STOP_EVENT.clear()
            wav_to_use = None
            srt_to_use = None
            step_tag = "Xem thử" if preview else "Bước"
            if preview:
                script_text = _preview_script_excerpt(script_text)

            # Fail fast (before spending minutes on TTS) if the render toolchain is missing
            hf_ok, hf_msg = check_hyperframes_ready()
            if not hf_ok:
                yield gr.update(visible=False), gr.update(), hf_msg, "", None, None
                return
            if VISUAL_THEMES.get(theme_label) == "custom_media" and not (custom_bg_file and os.path.exists(custom_bg_file)):
                yield gr.update(visible=False), gr.update(), "⚠️ Bạn chọn chủ đề '🖼️ Ảnh / Video nền của bạn' nhưng chưa tải file nền lên.", "", None, None
                return
            if VISUAL_THEMES.get(theme_label) != "custom_media":
                custom_bg_file = None
            if BGM_PRESETS.get(bgm_label) == "custom_bgm" and not (custom_bgm_file and os.path.exists(custom_bgm_file)):
                yield gr.update(visible=False), gr.update(), "⚠️ Bạn chọn '📂 File nhạc của bạn' nhưng chưa chọn file nhạc.", "", None, None
                return

            if "Tạo mới" in (source_mode or ""):
                if not model_loaded:
                    yield gr.update(visible=False), gr.update(), "⚠️ Model chưa được tải. Hãy nhấn 'Tải Model' trước, hoặc chọn chế độ 'Dùng sẵn file Audio + Phụ đề'.", "", None, None
                    return
                # Step A: Synthesize voiceover WAV (-16 LUFS) + exact SRT
                for a_path, st_txt, est_txt, s_path in synthesize_speech_with_estimate(
                    script_text,
                    voice_choice,
                    None,
                    "",
                    "preset_mode",
                    "Standard (Một lần)",
                    use_batch_val,
                    max_bs_val,
                    temp_val,
                    max_chars_val,
                    style_choice,
                    True,
                    None,
                    p_sent,
                    p_ell,
                    p_para,
                    p_sec,
                    loudness_mode_val,
                    pronun_rules_val,
                ):
                    if _STOP_EVENT.is_set():
                        yield gr.update(visible=False), None, "⏹️ Đã dừng quá trình tạo video.", "", None, None
                        return
                    wav_to_use = a_path
                    srt_to_use = s_path
                    yield gr.update(visible=False), a_path, f"[{step_tag} 1/2 · Tạo giọng đọc] {st_txt}", est_txt, s_path, None

                if not wav_to_use or not os.path.exists(wav_to_use):
                    return
            else:
                if not existing_wav or not os.path.exists(existing_wav):
                    yield gr.update(visible=False), None, "⚠️ Vui lòng chọn file Audio (.WAV) hoặc bấm 'Lấy tự động file vừa tạo'!", "", None, None
                    return
                wav_to_use = existing_wav
                srt_to_use = existing_srt if (existing_srt and os.path.exists(existing_srt)) else None

            # Publish the voiceover once; re-sending it on every progress tick makes the
            # autoplaying audio player reload/restart while the video renders.
            try:
                video_sec = sf.info(wav_to_use).duration + 2.4
            except Exception:
                video_sec = 0.0
            if preview:
                video_sec = min(video_sec, PREVIEW_SECONDS)
                q_flag, q_fps = "draft", 24
            else:
                q_flag, q_fps = RENDER_QUALITIES.get(quality_label, ("looks", 30))
            workers_lbl = resolve_hyperframes_workers()
            stall_t, wall_t = compute_render_timeouts(video_sec, q_fps, q_flag)
            render_est = (
                f"⏱️ Video ~{format_eta(video_sec)} · Ước tính ~{format_eta(estimate_render_seconds(video_sec, q_flag))} "
                f"· ⚡ {workers_lbl} luồng · 🛡️ Treo >{format_eta(stall_t)} mới dừng (trần {format_eta(wall_t)})"
                if video_sec > 0 else ""
            )
            yield gr.update(visible=False), wav_to_use, f"[{step_tag} 2/2 · Dựng Video] Đang chuẩn bị...", render_est, srt_to_use, None
            for mp4_path, hf_status, proj_dir in render_hyperframes_mp4(
                voice_wav_path=wav_to_use,
                srt_path=srt_to_use,
                aspect_label=aspect_label,
                theme_label=theme_label,
                caption_style_label=caption_style_label,
                bgm_label=bgm_label,
                bgm_volume_pct=bgm_vol_pct,
                custom_bgm_path=custom_bgm_file,
                custom_bg_media_path=custom_bg_file,
                title_text=title_text,
                subtitle_badge=badge_text,
                quality_label=quality_label,
                output_dir=TEMP_AUDIO_DIR,
                stop_check=_STOP_EVENT.current().is_set,
                preview_seconds=PREVIEW_SECONDS if preview else None,
            ):
                if mp4_path and os.path.exists(mp4_path):
                    yield gr.update(value=mp4_path, visible=True), gr.update(), hf_status, "", srt_to_use, proj_dir
                else:
                    yield gr.update(visible=False), gr.update(), f"[{step_tag} 2/2 · Dựng Video] {hf_status}", render_est, srt_to_use, proj_dir

        def generate_preview_pipeline(*args):
            """Same pipeline, but only the first few seconds at Draft quality."""
            yield from generate_full_video_pipeline(*args, preview=True)

        def _estimate_video_md(mode_val, script_text, existing_wav, quality_label):
            """Live 'how long will this take' hint shown under the export buttons."""
            q_flag, q_fps = RENDER_QUALITIES.get(quality_label, ("looks", 30))
            if "Tạo mới" in (mode_val or ""):
                # ~11 spoken chars/s for calm Vietnamese narration, plus explicit/structural pauses
                clean = re.sub(r"\[[^\]]*\]", " ", script_text or "")
                voice_sec = len(clean.strip()) / 11.0
                voice_sec += 1.5 * (clean.count("...") + clean.count("…")) + 2.5 * clean.count("---")
                src_note = "theo độ dài kịch bản"
            else:
                try:
                    voice_sec = sf.info(existing_wav).duration if existing_wav else 0.0
                except Exception:
                    voice_sec = 0.0
                src_note = "theo file WAV"
            if voice_sec <= 0:
                return gr.update(value="")
            video_sec = voice_sec + 2.4
            full = format_eta(estimate_render_seconds(video_sec, q_flag))
            prev = format_eta(estimate_render_seconds(min(video_sec, PREVIEW_SECONDS), "draft"))
            workers_lbl = resolve_hyperframes_workers()
            stall_t, wall_t = compute_render_timeouts(video_sec, q_fps, q_flag)
            return gr.update(
                value=(
                    f"⏱️ Video ≈ {format_eta(video_sec)} ({src_note}) · Render ước tính **≈ {full}** (**⚡ {workers_lbl} luồng**) "
                    f"· Xem thử 5s **≈ {prev}** · 🛡️ Tự dừng nếu đứng im **>{format_eta(stall_t)}** (trần tối đa **{format_eta(wall_t)}**)"
                )
            )

        def _prepare_video_ui():
            return (
                gr.update(visible=False),
                gr.update(visible=False),
                gr.update(visible=False),
                gr.update(visible=False),
                gr.update(visible=False),
                gr.update(interactive=True),
            )

        def _finish_video_ui(mp4_val, wav_val, srt_val, proj_dir_val):
            # In Gradio 5/6, gr.Video value can be a filepath str or dict
            mp4_p = mp4_val.get("path") if isinstance(mp4_val, dict) else mp4_val
            has_mp4 = bool(mp4_p and os.path.exists(mp4_p))
            has_wav = bool(wav_val and os.path.exists(wav_val))
            has_srt = bool(srt_val and os.path.exists(srt_val))
            has_proj = bool(proj_dir_val and os.path.isdir(proj_dir_val))
            return (
                gr.update(value=mp4_p, visible=has_mp4) if has_mp4 else gr.update(visible=False),
                gr.update(value=wav_val, visible=has_wav) if has_wav else gr.update(visible=False),
                gr.update(value=srt_val, visible=has_srt) if has_srt else gr.update(visible=False),
                gr.update(visible=has_proj),
                gr.update(interactive=False),
            )

        vid_start_ev = btn_generate_video.click(
            fn=_prepare_video_ui,
            outputs=[download_mp4_btn, download_btn, download_srt_btn, btn_open_hf_editor, hf_editor_link_md, btn_stop],
            queue=False,
        )
        vid_gen_event_inputs = [
            vid_source_mode,
            vid_script_input,
            vid_voice_select,
            vid_style_dd,
            vid_existing_wav,
            vid_existing_srt,
            vid_aspect_dd,
            vid_theme_dd,
            vid_custom_bg_file,
            vid_caption_style_dd,
            vid_quality_dd,
            vid_bgm_dd,
            vid_bgm_vol,
            vid_custom_bgm_file,
            vid_badge_input,
            vid_title_input,
            use_batch,
            max_batch_size_run,
            temperature_slider,
            max_chars_chunk_slider,
            pause_sentence_slider,
            pause_ellipsis_slider,
            pause_paragraph_slider,
            pause_section_slider,
            loudness_preset_dd,
            pronunciation_rules_box,
        ]
        vid_gen_event = vid_start_ev.then(
            fn=generate_full_video_pipeline,
            inputs=vid_gen_event_inputs,
            outputs=[video_output, audio_output, status_output, estimate_output, srt_file_state, hf_proj_dir_state],
            concurrency_limit=1,
            concurrency_id="video_render",
        )
        vid_gen_event.then(
            fn=_finish_video_ui,
            inputs=[video_output, audio_output, srt_file_state, hf_proj_dir_state],
            outputs=[download_mp4_btn, download_btn, download_srt_btn, btn_open_hf_editor, btn_stop],
            queue=False,
        )

        # --- 👀 5-second Draft preview (same inputs, trimmed script + render) ---
        vid_preview_start_ev = btn_preview_video.click(
            fn=_prepare_video_ui,
            outputs=[download_mp4_btn, download_btn, download_srt_btn, btn_open_hf_editor, hf_editor_link_md, btn_stop],
            queue=False,
        )
        vid_preview_event = vid_preview_start_ev.then(
            fn=generate_preview_pipeline,
            inputs=vid_gen_event_inputs,
            outputs=[video_output, audio_output, status_output, estimate_output, srt_file_state, hf_proj_dir_state],
            concurrency_limit=1,
            concurrency_id="video_render",
        )
        vid_preview_event.then(
            fn=_finish_video_ui,
            inputs=[video_output, audio_output, srt_file_state, hf_proj_dir_state],
            outputs=[download_mp4_btn, download_btn, download_srt_btn, btn_open_hf_editor, btn_stop],
            queue=False,
        )

        # --- Live render-time estimate under the export buttons ---
        _est_inputs = [vid_source_mode, vid_script_input, vid_existing_wav, vid_quality_dd]
        for _comp in _est_inputs:
            _comp.change(fn=_estimate_video_md, inputs=_est_inputs, outputs=[vid_estimate_md], queue=False)

        def _on_open_hf_editor(proj_dir):
            ok, res = launch_hyperframes_preview(proj_dir, port=3002)
            if ok:
                return gr.update(
                    value=f"🟢 **Đã mở trình dựng HyperFrames Timeline!** Nhấn vào đây để chỉnh sửa trực quan: [{res}]({res})",
                    visible=True,
                )
            return gr.update(value=res, visible=True)

        btn_open_hf_editor.click(
            fn=_on_open_hf_editor,
            inputs=[hf_proj_dir_state],
            outputs=[hf_editor_link_md],
        )

        # --- Stop Button ---
        def request_stop():
            print("🛑 STOP REQUESTED via button click.")
            _STOP_EVENT.set()
            return (
                gr.update(visible=False),
                None,
                "⏹️ Đã dừng xử lý.",
                "",
                gr.update(interactive=False),
                gr.update(visible=False),
                gr.update(visible=False),
                gr.update(visible=False),
            )

        btn_stop.click(
            fn=request_stop,
            outputs=[video_output, audio_output, status_output, estimate_output, btn_stop, download_mp4_btn, download_btn, download_srt_btn],
            cancels=[gen_event_clone, gen_event_preset, conv_gen_event, vid_gen_event, vid_preview_event],
            queue=False,
        )

        # Auto-load or restore state on startup
        init_load_ev = demo.load(
            fn=load_model,
            inputs=[backbone_select, codec_select, device_choice, use_lmdeploy_cb,
                    custom_backbone_model_id, custom_backbone_base_model, custom_backbone_hf_token],
            outputs=[model_status, btn_generate_clone, btn_generate_preset, btn_generate_conv, btn_load, btn_stop, voice_select,
                     tab_preset, tab_custom, tabs, current_mode_state,
                     conv_tab,
                     *speaker_voice_dds],
            concurrency_limit=1,
        )
        init_load_ev.then(fn=_sync_video_tab_ready, inputs=[vid_source_mode], outputs=[vid_voice_select, btn_generate_video, btn_preview_video], queue=False)
        btn_load.click(fn=_sync_video_tab_ready, inputs=[vid_source_mode], outputs=[vid_voice_select, btn_generate_video, btn_preview_video], queue=False)
        btn_save_cloned_voice.click(fn=_sync_video_tab_ready, inputs=[vid_source_mode], outputs=[vid_voice_select, btn_generate_video, btn_preview_video], queue=False)
        demo.load(fn=lambda: gr.update(value=check_hyperframes_ready()[1]), outputs=[vid_hf_status_md], queue=False)
        demo.load(fn=_estimate_video_md, inputs=[vid_source_mode, vid_script_input, vid_existing_wav, vid_quality_dd], outputs=[vid_estimate_md], queue=False)

def main():
    # Support Railway ($PORT) and Docker ($GRADIO_SERVER_PORT / $GRADIO_SERVER_NAME)
    port_env = os.getenv("PORT") or os.getenv("GRADIO_SERVER_PORT") or "7860"
    server_port = int(port_env)
    default_host = "0.0.0.0" if os.getenv("PORT") else "127.0.0.1"
    server_name = os.getenv("GRADIO_SERVER_NAME", default_host)

    # Check running in Colab
    is_on_colab = os.getenv("COLAB_RELEASE_TAG") is not None

    share = env_bool("GRADIO_SHARE", default=is_on_colab)
    if server_name == "0.0.0.0" and os.getenv("GRADIO_SHARE") is None:
        share = False

    print(f"🚀 Starting VieNeu-TTS Studio on http://{server_name}:{server_port}")
    launch_kwargs = {
        "server_name": server_name,
        "server_port": server_port,
        "share": share,
        "allowed_paths": [SAMPLES_DIR, TEMP_AUDIO_DIR],
    }
    if _GRADIO_MAJOR >= 6:
        launch_kwargs.update({"theme": theme, "css": css, "head": head_html})
    demo.queue(default_concurrency_limit=2).launch(**launch_kwargs)

if __name__ == "__main__":
    main()
