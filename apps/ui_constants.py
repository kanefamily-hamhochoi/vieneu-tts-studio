import gradio as gr

theme = gr.themes.Base(
    primary_hue="violet",
    secondary_hue="slate",
    neutral_hue="slate",
    font=[gr.themes.GoogleFont("Inter"), "system-ui", "-apple-system", "sans-serif"],
    font_mono=[gr.themes.GoogleFont("JetBrains Mono"), "ui-monospace", "monospace"],
).set(
    body_background_fill="#0E121B",
    body_background_fill_dark="#0E121B",
    body_text_color="#E7EAF1",
    body_text_color_dark="#E7EAF1",
    body_text_color_subdued="#A3ABBD",
    body_text_color_subdued_dark="#A3ABBD",
    background_fill_primary="#161B27",
    background_fill_primary_dark="#161B27",
    background_fill_secondary="#1A2030",
    background_fill_secondary_dark="#1A2030",
    block_background_fill="#161B27",
    block_background_fill_dark="#161B27",
    block_border_color="#232A3A",
    block_border_color_dark="#232A3A",
    block_label_background_fill="transparent",
    block_label_background_fill_dark="transparent",
    block_label_text_color="#A3ABBD",
    block_label_text_color_dark="#A3ABBD",
    block_title_text_color="#E7EAF1",
    block_title_text_color_dark="#E7EAF1",
    input_background_fill="#1A2030",
    input_background_fill_dark="#1A2030",
    input_border_color="#2A3245",
    input_border_color_dark="#2A3245",
    input_border_color_focus="#6D4AFF",
    input_border_color_focus_dark="#6D4AFF",
    input_placeholder_color="#8A93A6",
    input_placeholder_color_dark="#8A93A6",
    border_color_primary="#232A3A",
    border_color_primary_dark="#232A3A",
    border_color_accent="#3A2F70",
    border_color_accent_dark="#3A2F70",
    color_accent="#6D4AFF",
    color_accent_soft="#1D1838",
    color_accent_soft_dark="#1D1838",
    button_primary_background_fill="#6D4AFF",
    button_primary_background_fill_dark="#6D4AFF",
    button_primary_background_fill_hover="#7C5CFF",
    button_primary_background_fill_hover_dark="#7C5CFF",
    button_primary_text_color="#FFFFFF",
    button_primary_text_color_dark="#FFFFFF",
    button_primary_border_color="transparent",
    button_primary_border_color_dark="transparent",
    button_secondary_background_fill="#1A2030",
    button_secondary_background_fill_dark="#1A2030",
    button_secondary_background_fill_hover="#232B40",
    button_secondary_background_fill_hover_dark="#232B40",
    button_secondary_text_color="#E7EAF1",
    button_secondary_text_color_dark="#E7EAF1",
    button_secondary_border_color="#2A3245",
    button_secondary_border_color_dark="#2A3245",
    block_radius="14px",
    button_large_radius="10px",
    button_small_radius="7px",
    input_radius="10px",
)

css = """
/* ==========================================================================
   Design Tokens — Studio Tạo Giọng + Dựng Video MP4 (Spec Section 2)
   ========================================================================== */
:root,
.dark,
body,
.gradio-container {
    --bg: #0E121B;
    --surface: #161B27;
    --surface-2: #1A2030;
    --surface-3: #11151F;
    --border: #232A3A;
    --border-strong: #2A3245;
    --text: #E7EAF1;
    --text-muted: #A3ABBD;
    --text-subtle: #8A93A6;
    --accent: #6D4AFF;
    --accent-hover: #7C5CFF;
    --accent-focus: #8B6CFF;
    --accent-soft-bg: #1D1838;
    --accent-soft-bg-2: #231C47;
    --accent-text: #C9BCFF;
    --accent-border: #3A2F70;
    --success-bg: #12261F;
    --success-text: #6EE7B7;
    --success-dot: #34D399;
    --warn-bg: #2A1F0E;
    --warn-border: #574019;
    --warn-text: #FCD34D;
    --danger-bg: #24161A;
    --danger-border: #5B2A2E;
    --danger-text: #FCA5A5;
    --tag-pause-bg: #1A2030;
    --tag-pause-border: #2E3650;
    --tag-pause-text: #C9D4FF;
    --tag-emotion-bg: #24182A;
    --tag-emotion-border: #4A2E3E;
    --tag-emotion-text: #F9B4D0;

    --font-sans: 'Inter', system-ui, -apple-system, sans-serif;
    --font-mono: 'JetBrains Mono', ui-monospace, SFMono-Regular, Menlo, monospace;

    --radius-card: 14px;
    --radius-input: 10px;
    --radius-chip: 7px;
    --radius-pill: 999px;

    /* Sync Gradio internal CSS variables to dark tokens regardless of OS theme */
    --body-background-fill: var(--bg) !important;
    --background-fill-primary: var(--surface) !important;
    --background-fill-secondary: var(--surface-2) !important;
    --block-background-fill: var(--surface) !important;
    --block-border-color: var(--border) !important;
    --border-color-primary: var(--border) !important;
    --input-background-fill: var(--surface-2) !important;
    --input-border-color: var(--border-strong) !important;
    --body-text-color: var(--text) !important;
    --body-text-color-subdued: var(--text-muted) !important;
    --block-label-text-color: var(--text-muted) !important;
    --block-title-text-color: var(--text) !important;
    --color-accent: var(--accent) !important;
    --color-accent-soft: var(--accent-soft-bg) !important;
    color-scheme: dark;
}

html,
body,
.gradio-container {
    background: var(--bg) !important;
    color: var(--text) !important;
    font-family: var(--font-sans) !important;
    font-size: 15px;
    line-height: 1.6;
    font-variant-numeric: tabular-nums;
    -webkit-font-smoothing: antialiased;
}

.gradio-container {
    max-width: 100% !important;
    padding: 0 !important;
    margin: 0 !important;
}

/* Container & Global */
.container {
    max-width: 1440px !important;
    margin: 0 auto !important;
    padding: 20px 32px 36px !important;
}

/* Screen-reader only helper (Spec Section 6) */
.sr-only {
    position: absolute !important;
    width: 1px !important;
    height: 1px !important;
    padding: 0 !important;
    margin: -1px !important;
    overflow: hidden !important;
    clip: rect(0, 0, 0, 0) !important;
    white-space: nowrap !important;
    border: 0 !important;
}

/* Accessible Focus Ring (Spec Section 6) */
button:focus-visible,
a:focus-visible,
input:focus-visible,
select:focus-visible,
textarea:focus-visible,
summary:focus-visible,
[tabindex]:focus-visible {
    outline: 2px solid var(--accent-focus) !important;
    outline-offset: 2px !important;
}

/* Global Gradio label / prose readability on dark surfaces */
.gradio-container label span,
.gradio-container .label-wrap span {
    color: var(--text-muted);
    font-size: 13px;
    font-weight: 500;
}
.gradio-container .prose,
.gradio-container .prose p,
.gradio-container .prose li {
    color: var(--text);
    font-size: 14px;
    line-height: 1.6;
}
.gradio-container .prose code {
    font-family: var(--font-mono);
    background: var(--surface-2);
    border: 1px solid var(--border-strong);
    color: var(--accent-text);
    padding: 1px 6px;
    border-radius: 5px;
    font-size: 12.5px;
}
.gradio-container input:not([type="radio"]):not([type="checkbox"]):not([type="range"]),
.gradio-container select,
.gradio-container textarea {
    background: var(--surface-2) !important;
    color: var(--text) !important;
    border-color: var(--border-strong) !important;
    border-radius: var(--radius-input) !important;
}


/* Studio Header & Hardware Drawer (Spec Section 4.1) */
#studio-header-host {
    padding: 0 !important;
    border: none !important;
    background: transparent !important;
    margin-bottom: 14px !important;
}
.studio-header {
    display: flex;
    align-items: center;
    justify-content: space-between;
    gap: 16px 24px;
    flex-wrap: wrap;
    padding: 4px 0 14px;
    border-bottom: 1px solid var(--border);
}
.studio-header-left {
    min-width: 0;
    flex: 1 1 420px;
}
.studio-h1 {
    margin: 0 0 4px 0 !important;
    font-size: 24px !important;
    font-weight: 700 !important;
    line-height: 1.3 !important;
    letter-spacing: -0.015em;
    color: var(--text) !important;
}
.studio-subtitle {
    margin: 0 !important;
    font-size: 14px !important;
    line-height: 1.5 !important;
    color: var(--text-muted) !important;
}
.studio-header-right {
    display: flex;
    align-items: center;
    gap: 10px;
    flex-wrap: wrap;
}
.engine-pill {
    display: inline-flex;
    align-items: center;
    gap: 8px;
    min-height: 36px;
    padding: 6px 14px;
    border-radius: var(--radius-pill);
    font-size: 13px;
    font-weight: 500;
    line-height: 1.35;
    border: 1px solid rgba(52, 211, 153, 0.25);
    background: var(--success-bg);
    color: var(--success-text);
}
.engine-pill .engine-dot {
    width: 8px;
    height: 8px;
    border-radius: 50%;
    background: var(--success-dot);
    flex-shrink: 0;
}
.engine-pill.is-error {
    background: var(--danger-bg);
    border-color: var(--danger-border);
    color: var(--danger-text);
}
.engine-pill.is-error .engine-dot {
    background: var(--danger-text);
}
.hw-toggle-btn {
    display: inline-flex;
    align-items: center;
    justify-content: center;
    gap: 8px;
    min-height: 44px;
    padding: 0 16px;
    border-radius: var(--radius-input);
    border: 1px solid var(--border-strong);
    background: var(--surface-2);
    color: var(--text);
    font-family: var(--font-sans);
    font-size: 13px;
    font-weight: 500;
    cursor: pointer;
    transition: background 0.15s ease, border-color 0.15s ease;
}
.hw-toggle-btn:hover {
    background: #22293D;
    border-color: var(--accent);
}
.hw-toggle-btn[aria-expanded="true"] {
    background: var(--accent-soft-bg);
    border-color: var(--accent);
    color: var(--accent-text);
}
.hw-drawer {
    background: var(--surface) !important;
    border: 1px solid var(--border-strong) !important;
    border-radius: var(--radius-card) !important;
    padding: 20px 22px !important;
    margin-bottom: 16px !important;
}
.hw-drawer:not(.is-open) {
    display: none !important;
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

/* ---- 2-Column Responsive Layout & Studio Cards (Spec Section 2.3, 3, 7) ---- */
#studio-main-grid {
    display: flex !important;
    flex-wrap: wrap !important;
    gap: 24px !important;
    align-items: flex-start !important;
}
#studio-left-col {
    flex: 999 1 600px !important;
    min-width: 0 !important;
    gap: 16px !important;
}
#studio-right-col {
    flex: 1 1 420px !important;
    min-width: 0 !important;
    gap: 16px !important;
    background: transparent !important;
    border: none !important;
    padding: 0 !important;
}
.studio-card {
    background: var(--surface) !important;
    border: 1px solid var(--border) !important;
    border-radius: var(--radius-card) !important;
    padding: 22px 24px !important;
}
.studio-card + .studio-card {
    margin-top: 0;
}
.studio-section-head {
    display: flex;
    align-items: center;
    justify-content: space-between;
    gap: 12px;
    flex-wrap: wrap;
    margin-bottom: 14px;
}
.studio-section-title {
    display: inline-flex;
    align-items: center;
    gap: 10px;
    margin: 0 !important;
    font-size: 16px !important;
    font-weight: 600 !important;
    line-height: 1.4 !important;
    color: var(--text) !important;
}
.step-badge {
    display: inline-flex;
    align-items: center;
    justify-content: center;
    width: 26px;
    height: 26px;
    border-radius: 50%;
    background: #2A2350;
    color: var(--accent-text);
    font-size: 13px;
    font-weight: 600;
    flex-shrink: 0;
}

@media (max-width: 1099px) {
    #studio-left-col,
    #studio-right-col {
        flex: 1 1 100% !important;
        width: 100% !important;
    }
}

@media (max-width: 699px) {
    .container {
        padding: 14px 16px 28px !important;
    }
    .studio-card {
        padding: 18px 16px !important;
    }
    .studio-header {
        flex-direction: column;
        align-items: flex-start;
        gap: 12px;
    }
    .studio-header-right {
        width: 100%;
    }
}

@media (max-width: 420px) {
    .container {
        padding: 12px 12px 24px !important;
    }
}

/* ---- Segmented Mode Tabs (Spec Section 4.2) ---- */
#main-tabs > .tab-wrapper,
#main-tabs > .tab-nav,
#main-tabs > div > .tab-nav {
    display: none !important;
}
#main-tabs,
#main-tabs > .tabitem,
#main-tabs .tabitem {
    padding: 0 !important;
    border: none !important;
    background: transparent !important;
}
#studio-tab-nav-host {
    padding: 0 !important;
    border: none !important;
    background: transparent !important;
    margin: 0 0 20px 0 !important;
}
.studio-tab-nav {
    display: flex;
    flex-wrap: wrap;
    gap: 4px;
    padding: 4px;
    border-radius: 12px;
    background: var(--surface);
    border: 1px solid var(--border);
}
.studio-tab-btn {
    flex: 1 1 200px;
    display: inline-flex;
    align-items: center;
    justify-content: center;
    gap: 8px;
    min-height: 44px;
    padding: 8px 14px;
    border-radius: 9px;
    border: 1px solid transparent;
    background: transparent;
    color: var(--text-muted);
    font-family: var(--font-sans);
    font-weight: 500;
    font-size: 14px;
    line-height: 1.3;
    text-align: center;
    cursor: pointer;
    transition: background 0.15s ease, color 0.15s ease, border-color 0.15s ease;
}
.studio-tab-btn svg {
    flex-shrink: 0;
    opacity: 0.88;
}
.studio-tab-btn:hover {
    color: var(--text);
    background: rgba(255, 255, 255, 0.04);
}
.studio-tab-btn[aria-selected="true"] {
    background: var(--accent);
    border-color: transparent;
    color: #FFFFFF;
    font-weight: 600;
}
.studio-tab-btn[aria-selected="true"] svg {
    opacity: 1;
}
.studio-tab-btn[hidden] {
    display: none !important;
}
@media (max-width: 699px) {
    .studio-tab-btn {
        flex: 1 1 calc(50% - 4px);
        font-size: 13px;
        padding: 8px 10px;
    }
}
@media (max-width: 380px) {
    .studio-tab-btn {
        flex: 1 1 100%;
    }
}
"""

STUDIO_TAB_NAV_HTML = """
<div class="studio-tab-nav" role="tablist" aria-label="Chế độ Studio">
  <button type="button" class="studio-tab-btn" role="tab" data-tab="tab-preset" aria-selected="false">
    <svg aria-hidden="true" width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><path d="M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8z"/><polyline points="14 2 14 8 20 8"/><line x1="16" y1="13" x2="8" y2="13"/><line x1="16" y1="17" x2="8" y2="17"/></svg>
    <span>Đọc văn bản</span>
  </button>
  <button type="button" class="studio-tab-btn" role="tab" data-tab="tab-video" aria-selected="true" aria-current="page">
    <svg aria-hidden="true" width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><rect x="2" y="3" width="20" height="18" rx="3"/><polygon points="10 8.5 16 12 10 15.5 10 8.5"/></svg>
    <span>Tạo Video TikTok / YouTube</span>
  </button>
  <button type="button" class="studio-tab-btn" role="tab" data-tab="tab-clone" aria-selected="false">
    <svg aria-hidden="true" width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><rect x="9" y="2" width="6" height="11" rx="3"/><path d="M5 10a7 7 0 0 0 14 0"/><line x1="12" y1="17" x2="12" y2="21"/><line x1="8" y1="21" x2="16" y2="21"/></svg>
    <span>Nhân bản giọng nói</span>
  </button>
  <button type="button" class="studio-tab-btn" role="tab" data-tab="tab-podcast" aria-selected="false">
    <svg aria-hidden="true" width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><path d="M21 15a2 2 0 0 1-2 2H7l-4 4V5a2 2 0 0 1 2-2h14a2 2 0 0 1 2 2z"/></svg>
    <span>Hội thoại / Podcast</span>
  </button>
</div>
"""

STUDIO_TAB_NAV_JS = """
<script>
(() => {
  const TAB_HINTS = {
    'tab-preset': 'Đọc văn bản',
    'tab-video': 'Tạo Video',
    'tab-clone': 'Nhân bản',
    'tab-podcast': 'Hội thoại',
  };
  const realTabButton = (tabId) => {
    const root = document.getElementById('main-tabs');
    if (!root) return null;
    const byId = [
      ...root.querySelectorAll('#' + tabId + '-button'),
      ...root.querySelectorAll('[role="tab"][aria-controls="' + tabId + '"]'),
      ...root.querySelectorAll('[data-tab-id="' + tabId + '"]'),
    ];
    const hint = TAB_HINTS[tabId] || '';
    const byLabel = hint
      ? [...root.querySelectorAll('.overflow-dropdown button, .tab-nav button, [role="tab"]')]
          .filter(b => b.textContent && b.textContent.includes(hint))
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
      if (selected) btn.setAttribute('aria-current', 'page');
      else btn.removeAttribute('aria-current');
      btn.tabIndex = 0;
    });
  };

  document.addEventListener('click', (ev) => {
    const hwBtn = ev.target.closest && ev.target.closest('#btn-hw-toggle');
    if (hwBtn) {
      const drawer = document.getElementById('hw-settings-drawer');
      if (drawer) {
        const nextOpen = !drawer.classList.contains('is-open');
        drawer.classList.toggle('is-open', nextOpen);
        hwBtn.setAttribute('aria-expanded', nextOpen ? 'true' : 'false');
      }
      return;
    }
    const btn = ev.target.closest && ev.target.closest('.studio-tab-btn');
    if (!btn) return;
    const real = realTabButton(btn.dataset.tab);
    if (real) real.click();
    setTimeout(sync, 60);
  });

  document.addEventListener('keydown', (ev) => {
    if (ev.key === 'Escape') {
      const drawer = document.getElementById('hw-settings-drawer');
      const hwBtn = document.getElementById('btn-hw-toggle');
      if (drawer && drawer.classList.contains('is-open')) {
        drawer.classList.remove('is-open');
        if (hwBtn) {
          hwBtn.setAttribute('aria-expanded', 'false');
          hwBtn.focus();
        }
      }
    }
  });

  const syncEnginePill = () => {
    const src = document.getElementById('vid-hf-status-src');
    const pill = document.getElementById('hf-engine-pill');
    const txtEl = document.getElementById('hf-engine-pill-text');
    if (!src || !pill || !txtEl) return;
    const raw = (src.textContent || '').trim();
    if (!raw || raw.includes('Đang kiểm tra')) return;
    const isErr = raw.includes('⚠️') || raw.includes('❌') || raw.toLowerCase().includes('thiếu');
    pill.classList.toggle('is-error', isErr);
    pill.classList.toggle('is-ready', !isErr);
    if (!isErr) {
      txtEl.textContent = 'HyperFrames sẵn sàng · Node.js · FFmpeg · CLI';
    } else {
      const cleaned = raw.replace(/^[^\p{L}\p{N}]+/u, '').split('.')[0].trim();
      txtEl.textContent = cleaned || 'Thiếu công cụ HyperFrames';
    }
  };

  let pending = false;
  const schedule = () => {
    if (pending) return;
    pending = true;
    requestAnimationFrame(() => { pending = false; sync(); syncEnginePill(); });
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
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&family=JetBrains+Mono:wght@400;500;600&display=swap" rel="stylesheet">
<link rel="icon" href="data:image/svg+xml,<svg xmlns=%22http://www.w3.org/2000/svg%22 viewBox=%220 0 24 24%22 fill=%22none%22 stroke=%22%236D4AFF%22 stroke-width=%222%22><rect x=%229%22 y=%222%22 width=%226%22 height=%2211%22 rx=%223%22/><path d=%22M5 10a7 7 0 0 0 14 0M12 17v4M8 21h8%22/></svg>">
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
