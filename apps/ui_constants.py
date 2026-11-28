import gradio as gr

theme = gr.themes.Soft(
    primary_hue="indigo",
    secondary_hue="sky",
    neutral_hue="slate",
    font=[gr.themes.GoogleFont("Inter"), "ui-sans-serif", "system-ui", "sans-serif"],
).set(
    button_primary_background_fill="linear-gradient(135deg, #4f46e5 0%, #0284c7 100%)",
    button_primary_background_fill_hover="linear-gradient(135deg, #4338ca 0%, #0369a1 100%)",
    button_primary_text_color="#ffffff",
    button_primary_border_color="transparent",
    button_secondary_background_fill="*neutral_100",
    button_secondary_background_fill_hover="*neutral_200",
    block_radius="14px",
    button_large_radius="12px",
    input_radius="10px",
)

css = """
/* Container & Global */
.container { max-width: 1320px; margin: 0 auto; padding: 8px 14px 24px; }
body { font-family: 'Inter', system-ui, -apple-system, sans-serif; }

/* Modern Hero Header */
.header-box {
    text-align: center;
    margin-bottom: 16px;
    padding: 22px 20px 18px;
    background: linear-gradient(135deg, #0f172a 0%, #1e1b4b 55%, #0c4a6e 100%);
    border-radius: 18px;
    color: #f8fafc !important;
    box-shadow: 0 12px 28px -8px rgba(15, 23, 42, 0.35);
    border: 1px solid rgba(255, 255, 255, 0.1);
}
.header-title {
    font-size: 2.1rem;
    font-weight: 800;
    letter-spacing: -0.025em;
    margin: 0 0 6px 0;
    color: #ffffff !important;
    display: flex;
    align-items: center;
    justify-content: center;
    gap: 10px;
    flex-wrap: wrap;
}
.gradient-text {
    background: linear-gradient(135deg, #38bdf8 0%, #a5b4fc 50%, #e879f9 100%);
    -webkit-background-clip: text;
    -webkit-text-fill-color: transparent;
}
.header-subtitle {
    font-size: 0.95rem;
    color: #cbd5e1 !important;
    margin: 0 auto 14px;
    max-width: 680px;
    line-height: 1.5;
}
.quick-steps {
    display: flex;
    flex-wrap: wrap;
    justify-content: center;
    gap: 8px;
    margin-bottom: 12px;
}
.step-pill {
    display: inline-flex;
    align-items: center;
    gap: 6px;
    padding: 5px 12px;
    border-radius: 9999px;
    background: rgba(255, 255, 255, 0.08);
    border: 1px solid rgba(255, 255, 255, 0.14);
    color: #e2e8f0 !important;
    font-size: 0.82rem;
    font-weight: 500;
}
.model-card-content {
    display: flex;
    flex-wrap: wrap;
    justify-content: center;
    align-items: center;
    gap: 14px;
    font-size: 0.8rem;
    color: #94a3b8 !important;
    padding-top: 8px;
    border-top: 1px solid rgba(255, 255, 255, 0.08);
}
.model-card-item {
    display: flex;
    align-items: center;
    gap: 5px;
}
.model-card-link {
    color: #7dd3fc !important;
    text-decoration: none;
    font-weight: 600;
    transition: color 0.15s ease;
}
.model-card-link:hover {
    color: #bae6fd !important;
    text-decoration: underline;
}

/* Status Badges */
.status-badge {
    padding: 10px 14px;
    border-radius: 10px;
    font-size: 0.86rem;
    line-height: 1.45;
    margin: 6px 0;
    display: flex;
    align-items: center;
    gap: 8px;
}
.success-badge {
    background: rgba(16, 185, 129, 0.12);
    border: 1px solid rgba(16, 185, 129, 0.32);
    color: #059669;
}
.warning-badge {
    background: rgba(245, 158, 11, 0.12);
    border: 1px solid rgba(245, 158, 11, 0.35);
    color: #d97706;
}
.info-badge {
    background: rgba(59, 130, 246, 0.12);
    border: 1px solid rgba(59, 130, 246, 0.32);
    color: #2563eb;
}

/* Model Readiness Bar */
.model-status-bar {
    padding: 10px 14px;
    border-radius: 12px;
    border: 1px solid var(--border-color-primary);
    background: var(--block-background-fill);
    font-size: 0.9rem;
    margin-bottom: 12px;
}

/* Text Stats Pill */
.text-stats-bar {
    font-size: 0.8rem;
    color: var(--body-text-color-subdued);
    text-align: right;
    margin-top: -6px;
    margin-bottom: 4px;
}

/* Quick Prompt & Emotion Chips */
.chip-btn {
    font-size: 0.82rem !important;
    padding: 4px 10px !important;
    border-radius: 9999px !important;
    border: 1px solid rgba(99, 102, 241, 0.25) !important;
    background: rgba(99, 102, 241, 0.06) !important;
    transition: all 0.15s ease !important;
    min-width: auto !important;
}
.chip-btn:hover {
    background: rgba(99, 102, 241, 0.16) !important;
    border-color: rgba(99, 102, 241, 0.45) !important;
    transform: translateY(-1px);
}
.emotion-btn {
    font-size: 0.82rem !important;
    padding: 4px 10px !important;
    border-radius: 9999px !important;
    background: rgba(236, 72, 153, 0.08) !important;
    border: 1px solid rgba(236, 72, 153, 0.28) !important;
    color: #db2777 !important;
    transition: all 0.15s ease !important;
    min-width: auto !important;
}
.emotion-btn:hover {
    background: rgba(236, 72, 153, 0.18) !important;
    transform: translateY(-1px);
}
.pause-btn {
    font-size: 0.82rem !important;
    padding: 4px 10px !important;
    border-radius: 9999px !important;
    background: rgba(14, 165, 233, 0.08) !important;
    border: 1px solid rgba(14, 165, 233, 0.30) !important;
    color: #0284c7 !important;
    transition: all 0.15s ease !important;
    min-width: auto !important;
}
.pause-btn:hover {
    background: rgba(14, 165, 233, 0.18) !important;
    transform: translateY(-1px);
}

/* Output & Action Styling */
.output-panel {
    border-radius: 16px;
    border: 1px solid var(--border-color-primary);
    background: var(--block-background-fill);
    padding: 16px;
}
.status-box, .estimate-box {
    font-weight: 500;
    border-radius: 10px;
}
.status-box textarea, .estimate-box textarea {
    font-family: inherit;
    font-size: 0.9rem;
}
.script-box textarea {
    font-family: 'Inter', sans-serif;
    line-height: 1.6;
}
.primary-action-btn {
    font-size: 1rem !important;
    font-weight: 700 !important;
    padding: 12px 18px !important;
    box-shadow: 0 6px 18px -4px rgba(79, 70, 229, 0.45) !important;
}
.download-btn {
    font-weight: 600 !important;
}

/* Tips Card */
.tips-card {
    border-radius: 12px;
    border: 1px solid var(--border-color-primary);
    background: var(--background-fill-secondary);
    padding: 12px 14px;
    margin-top: 10px;
    font-size: 0.83rem;
    line-height: 1.55;
    color: var(--body-text-color-subdued);
}
.tips-card b {
    color: var(--body-text-color);
}

/* Save Voice Card */
.btn-save-voice {
    background: linear-gradient(135deg, #4f46e5 0%, #0284c7 100%) !important;
    color: #ffffff !important;
    font-weight: 600 !important;
    border-radius: 10px !important;
}

@media (max-width: 768px) {
    .header-title { font-size: 1.6rem; }
    .header-box { padding: 16px 12px; }
    .container { padding: 6px 8px 16px; }
}

/* ---- 2×2 studio tab picker (replaces Gradio 5 & 6 overflowing tab bar) ---- */
#main-tabs > .tab-wrapper,
#main-tabs > .tab-nav,
#main-tabs > div > .tab-nav {
    display: none !important;
}
#studio-tab-nav-host { padding: 0 !important; border: none !important; background: transparent !important; }
.studio-tab-nav {
    display: grid;
    grid-template-columns: repeat(2, minmax(0, 1fr));
    grid-auto-rows: 1fr;
    gap: 8px;
    margin: 2px 0 10px;
}
.studio-tab-btn {
    display: flex;
    align-items: center;
    justify-content: center;
    gap: 8px;
    min-height: 48px;
    padding: 10px 12px;
    border-radius: 12px;
    border: 1px solid var(--border-color-primary, rgba(148,163,184,0.35));
    background: var(--block-background-fill, rgba(30,41,59,0.6));
    color: var(--body-text-color, #e2e8f0);
    font-weight: 600;
    font-size: 0.95rem;
    line-height: 1.25;
    text-align: center;
    cursor: pointer;
    transition: background 0.15s, border-color 0.15s, transform 0.05s;
}
.studio-tab-btn:hover { border-color: var(--color-accent, #6366f1); }
.studio-tab-btn:active { transform: translateY(1px); }
.studio-tab-btn:focus-visible { outline: 2px solid var(--color-accent, #6366f1); outline-offset: 2px; }
.studio-tab-btn[aria-selected="true"] {
    background: linear-gradient(135deg, #4f46e5 0%, #7c3aed 100%);
    border-color: transparent;
    color: #ffffff;
    box-shadow: 0 6px 18px rgba(79, 70, 229, 0.35);
}
.studio-tab-btn[hidden] { display: none; }
@media (max-width: 480px) {
    .studio-tab-btn { font-size: 0.82rem; min-height: 56px; padding: 8px; }
}
"""

# Order = layout: row 1 → Đọc văn bản | Tạo Video ; row 2 → Nhân bản giọng | Podcast.
# `data-tab` is the Gradio Tab elem_id; its button is rendered with id "<elem_id>-button".
STUDIO_TAB_NAV_HTML = """
<div class="studio-tab-nav" role="tablist" aria-label="Chọn chức năng">
  <button type="button" class="studio-tab-btn" role="tab" data-tab="tab-preset" aria-selected="true">👤 Đọc văn bản (Giọng có sẵn)</button>
  <button type="button" class="studio-tab-btn" role="tab" data-tab="tab-video" aria-selected="false">🎬 Tạo Video TikTok / YouTube (.MP4)</button>
  <button type="button" class="studio-tab-btn" role="tab" data-tab="tab-clone" aria-selected="false">🎙️ Nhân bản giọng nói (Voice Cloning)</button>
  <button type="button" class="studio-tab-btn" role="tab" data-tab="tab-podcast" aria-selected="false">🎭 Hội thoại / Podcast</button>
</div>
"""

# Drives Gradio's real (hidden) tabs so all Tab.select handlers keep working, and mirrors
# which tabs exist/are selected back onto the picker (backbones can hide Clone/Podcast).
STUDIO_TAB_NAV_JS = """
<script>
(() => {
  const realTabButton = (tabId) => {
    const root = document.getElementById('main-tabs');
    if (!root) return null;
    // Supports both Gradio 5 (#<id>-button / .overflow-dropdown) and Gradio 6 ([role="tab"] / aria-controls)
    const byId = [
      ...root.querySelectorAll('#' + tabId + '-button'),
      ...root.querySelectorAll('[role="tab"][aria-controls="' + tabId + '"]'),
      ...root.querySelectorAll('[data-tab-id="' + tabId + '"]'),
    ];
    const label = (document.querySelector('.studio-tab-btn[data-tab="' + tabId + '"]') || {}).textContent;
    const byLabel = label
      ? [...root.querySelectorAll('.overflow-dropdown button, .tab-nav button, [role="tab"]')]
          .filter(b => b.textContent && b.textContent.trim() === label.trim())
      : [];
    const usable = [...byId.filter(b => !b.closest('[aria-hidden="true"]')), ...byLabel, ...byId];
    return usable[0] || null;
  };
  const panel = (tabId) => document.getElementById(tabId);
  const isShown = (el) => !!el && getComputedStyle(el).display !== 'none';

  const sync = () => {
    const nav = document.querySelector('.studio-tab-nav');
    if (!nav) return;
    nav.querySelectorAll('.studio-tab-btn').forEach((btn) => {
      const tabId = btn.dataset.tab;
      const p = panel(tabId);
      const exists = !!realTabButton(tabId) && !!p;
      btn.hidden = !exists;
      const selected = exists && isShown(p);
      btn.setAttribute('aria-selected', selected ? 'true' : 'false');
      btn.tabIndex = selected ? 0 : -1;
    });
  };

  document.addEventListener('click', (ev) => {
    const btn = ev.target.closest && ev.target.closest('.studio-tab-btn');
    if (!btn) return;
    const real = realTabButton(btn.dataset.tab);
    if (real) real.click();
    setTimeout(sync, 60);
  });

  let pending = false;
  const schedule = () => {
    if (pending) return;
    pending = true;
    requestAnimationFrame(() => { pending = false; sync(); });
  };
  const start = () => {
    new MutationObserver(schedule).observe(document.body, {
      subtree: true, childList: true, attributes: true, attributeFilter: ['style', 'class'],
    });
    schedule();
  };
  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', start);
  else start();
})();
</script>
"""

head_html = """
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<link rel="icon" href="data:image/svg+xml,<svg xmlns=%22http://www.w3.org/2000/svg%22 viewBox=%220 0 100 100%22><text y=%22.9em%22 font-size=%2290%22>🎙️</text></svg>">
""" + STUDIO_TAB_NAV_JS

DEFAULT_TEXT_GPU = (
    "Hà Nội, trái tim của Việt Nam, là một thành phố ngàn năm văn hiến với bề dày lịch sử "
    "và văn hóa độc đáo. Bước chân trên những con phố cổ kính quanh Hồ Hoàn Kiếm, du khách "
    "như được du hành ngược thời gian, chiêm ngưỡng kiến trúc Pháp cổ điển hòa quyện với nét "
    "kiến trúc truyền thống Việt Nam."
)

DEFAULT_TEXT_TURBO = (
    "Trước đây, hệ thống điện chủ yếu sử dụng direct current, nhưng Tesla đã chứng minh rằng "
    "alternating current is more efficient for long-distance transmission. Nhờ đó, điện có thể "
    "được truyền đi xa hơn với ít tổn thất năng lượng hơn."
)

DEFAULT_TEXT_V3 = (
    "Xin chào mọi người! [hắng giọng] Đây là VieNeu-TTS v3 Turbo — công cụ chuyển văn bản "
    "thành giọng nói tiếng Việt siêu tự nhiên với chất lượng âm thanh 48kHz. "
    "Bạn có thể chọn giọng đọc có sẵn, nhân bản giọng của chính mình chỉ từ vài giây thu âm, "
    "hoặc tạo cả một đoạn hội thoại podcast cực kỳ sống động! [cười]"
)
