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
    flex: 1 1 440px !important;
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

/* ---- Tab Video Steps 1-3: Radio Cards, Voice Row, Script Editor (Spec 4.3-4.5) ---- */
#tab-video {
    display: flex;
    flex-direction: column;
    gap: 16px;
}
#vid-script-steps {
    gap: 16px !important;
}
#vid-source-radio {
    padding: 0 !important;
    border: none !important;
    background: transparent !important;
}
#vid-source-radio .wrap {
    display: grid !important;
    grid-template-columns: repeat(2, minmax(0, 1fr)) !important;
    gap: 12px !important;
}
#vid-source-radio label {
    display: flex !important;
    align-items: flex-start !important;
    gap: 12px !important;
    min-height: 76px;
    padding: 14px 16px !important;
    margin: 0 !important;
    border-radius: 12px !important;
    border: 1.5px solid var(--border-strong) !important;
    background: var(--surface-2) !important;
    cursor: pointer !important;
    transition: background 0.15s ease, border-color 0.15s ease !important;
}
#vid-source-radio label:hover {
    border-color: #424D68 !important;
}
#vid-source-radio label:has(input:checked),
#vid-source-radio label.selected {
    background: var(--accent-soft-bg) !important;
    border-color: var(--accent) !important;
}
#vid-source-radio input[type="radio"] {
    margin-top: 3px !important;
    width: 18px !important;
    height: 18px !important;
    accent-color: var(--accent) !important;
    flex-shrink: 0 !important;
}
#vid-source-radio .rc-body {
    display: flex;
    flex-direction: column;
    gap: 3px;
    min-width: 0;
}
#vid-source-radio .rc-title {
    font-size: 14px;
    font-weight: 600;
    color: var(--text);
    line-height: 1.35;
}
#vid-source-radio .rc-desc {
    font-size: 12.5px;
    font-weight: 400;
    color: var(--text-muted);
    line-height: 1.45;
}
#vid-existing-box {
    margin-top: 14px !important;
    padding-top: 14px !important;
    border-top: 1px solid var(--border) !important;
    gap: 12px !important;
}
#btn-use-latest-audio {
    min-height: 44px !important;
}

/* Step 2: Voice Row (46px inputs, full width without Gradio .form box) */
#vid-voice-row,
#vid-voice-row > .form {
    display: flex !important;
    flex-wrap: wrap !important;
    width: 100% !important;
    gap: 14px !important;
    align-items: flex-end !important;
    background: transparent !important;
    border: none !important;
    padding: 0 !important;
}
#vid-voice-select {
    flex: 3 1 280px !important;
    min-width: 0 !important;
    background: transparent !important;
    border: none !important;
    padding: 0 !important;
}
#vid-style-dd {
    flex: 1 1 150px !important;
    min-width: 140px !important;
    background: transparent !important;
    border: none !important;
    padding: 0 !important;
}
#vid-voice-select .wrap,
#vid-style-dd .wrap,
#vid-voice-select .wrap-inner,
#vid-style-dd .wrap-inner {
    min-height: 46px !important;
    background: var(--surface-2) !important;
    border: 1px solid var(--border-strong) !important;
    border-radius: var(--radius-input) !important;
}

/* Step 3: Script Header Actions & Editor Shell */
.script-head-actions {
    display: inline-flex;
    align-items: center;
    gap: 8px;
    flex-wrap: wrap;
}
.script-action-btn {
    display: inline-flex;
    align-items: center;
    justify-content: center;
    gap: 6px;
    min-height: 38px;
    padding: 6px 12px;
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
.script-action-btn:hover {
    background: #22293D;
    border-color: var(--accent);
}
.script-action-btn.is-danger {
    background: var(--danger-bg);
    border-color: var(--danger-border);
    color: var(--danger-text);
}
.script-action-btn.is-danger:hover {
    background: #311C22;
    border-color: #7F3940;
}

.script-editor-shell {
    background: var(--surface-3) !important;
    border: 1px solid var(--border-strong) !important;
    border-radius: 12px !important;
    padding: 0 !important;
    overflow: hidden !important;
    gap: 0 !important;
}
.script-editor-shell > div {
    border: none !important;
    background: transparent !important;
    padding: 0 !important;
    margin: 0 !important;
}
.script-toolbar {
    display: flex;
    align-items: center;
    flex-wrap: wrap;
    gap: 6px;
    padding: 10px 14px;
    background: var(--surface);
    border-bottom: 1px solid var(--border);
}
.script-toolbar-lbl {
    font-size: 12px;
    font-weight: 500;
    color: var(--text-muted);
    margin-right: 2px;
}
.script-chip-group {
    display: inline-flex;
    align-items: center;
    flex-wrap: wrap;
    gap: 6px;
}
.script-toolbar-sep {
    width: 1px;
    height: 18px;
    background: var(--border-strong);
    margin: 0 2px;
}
.tag-chip {
    display: inline-flex;
    align-items: center;
    justify-content: center;
    height: 32px;
    padding: 0 9px;
    border-radius: var(--radius-chip);
    font-family: var(--font-mono);
    font-size: 12px;
    font-weight: 500;
    cursor: pointer;
    transition: filter 0.15s ease, border-color 0.15s ease;
}
.tag-chip.is-pause {
    background: var(--tag-pause-bg);
    border: 1px solid var(--tag-pause-border);
    color: var(--tag-pause-text);
}
.tag-chip.is-pause:hover {
    border-color: var(--accent);
    filter: brightness(1.12);
}
.tag-chip.is-emotion {
    background: var(--tag-emotion-bg);
    border: 1px solid var(--tag-emotion-border);
    color: var(--tag-emotion-text);
}
.tag-chip.is-emotion:hover {
    border-color: #8A4F6E;
    filter: brightness(1.12);
}

#vid-script-input,
#vid-script-input label,
#vid-script-input .container {
    background: transparent !important;
    border: none !important;
    box-shadow: none !important;
    padding: 0 !important;
}
#vid-script-input textarea {
    background: transparent !important;
    border: none !important;
    border-radius: 0 !important;
    box-shadow: none !important;
    padding: 16px 18px !important;
    font-family: var(--font-sans) !important;
    font-size: 15px !important;
    line-height: 1.75 !important;
    color: var(--text) !important;
    resize: vertical !important;
    min-height: 295px !important;
}
#vid-script-input textarea:focus,
#vid-script-input textarea:focus-visible {
    outline: none !important;
    background: rgba(109, 74, 255, 0.03) !important;
}
.script-editor-shell:focus-within {
    border-color: var(--accent-focus) !important;
    box-shadow: 0 0 0 2px var(--accent-focus) !important;
}
.script-editor-footer {
    display: flex;
    align-items: center;
    justify-content: space-between;
    flex-wrap: wrap;
    gap: 8px 16px;
    padding: 10px 14px;
    border-top: 1px solid var(--border);
    background: rgba(22, 27, 39, 0.65);
    font-size: 12px;
    color: var(--text-muted);
}
.script-footer-hint code {
    font-family: var(--font-mono);
    font-size: 11.5px;
    color: var(--accent-text);
    background: var(--surface-2);
    border: 1px solid var(--border-strong);
    border-radius: 4px;
    padding: 1px 5px;
}
.script-footer-dur {
    font-weight: 500;
    color: var(--text);
}

/* Accessible Confirmation Modal (for Clear Script & Stop Render) */
.studio-modal-backdrop {
    position: fixed;
    inset: 0;
    z-index: 9999;
    background: rgba(8, 10, 16, 0.76);
    display: flex;
    align-items: center;
    justify-content: center;
    padding: 16px;
}
.studio-modal-backdrop[hidden] {
    display: none !important;
}
.studio-modal-dialog {
    width: 100%;
    max-width: 400px;
    background: var(--surface);
    border: 1px solid var(--border-strong);
    border-radius: var(--radius-card);
    padding: 22px 24px;
    box-shadow: 0 20px 50px rgba(0, 0, 0, 0.55);
}
.studio-modal-title {
    margin: 0 0 8px 0;
    font-size: 16px;
    font-weight: 600;
    color: var(--text);
}
.studio-modal-desc {
    margin: 0 0 18px 0;
    font-size: 14px;
    color: var(--text-muted);
    line-height: 1.55;
}
.studio-modal-actions {
    display: flex;
    justify-content: flex-end;
    gap: 10px;
}
.studio-modal-btn {
    min-height: 44px;
    padding: 0 16px;
    border-radius: var(--radius-input);
    font-family: var(--font-sans);
    font-size: 14px;
    font-weight: 500;
    cursor: pointer;
    border: 1px solid var(--border-strong);
    background: var(--surface-2);
    color: var(--text);
}
.studio-modal-btn.is-danger {
    background: var(--danger-bg);
    border-color: var(--danger-border);
    color: var(--danger-text);
    font-weight: 600;
}

@media (max-width: 699px) {
    #vid-source-radio .wrap {
        grid-template-columns: 1fr !important;
    }
    #vid-voice-row {
        flex-direction: column !important;
        align-items: stretch !important;
    }
}

/* ---- Step 4: Collapsible Visuals, Captions & BGM Card (Spec Section 4.6) ---- */
.step4-card {
    padding: 0 !important;
    overflow: visible !important;
}
.step4-card > div {
    border: none !important;
    background: transparent !important;
    padding: 0 !important;
}
.step4-summary-btn {
    width: 100%;
    min-height: 58px;
    padding: 16px 24px;
    border: none;
    border-radius: var(--radius-card);
    background: transparent;
    color: var(--text);
    display: flex;
    align-items: center;
    justify-content: space-between;
    gap: 12px;
    cursor: pointer;
    font-family: var(--font-sans);
    text-align: left;
    transition: background 0.15s ease;
}
.step4-summary-btn:hover {
    background: rgba(255, 255, 255, 0.025);
}
.step4-expand-meta {
    display: inline-flex;
    align-items: center;
    gap: 6px;
    font-size: 13px;
    font-weight: 500;
    color: var(--text-muted);
    flex-shrink: 0;
}
.step4-summary-btn[aria-expanded="true"] #vid-step-4-chevron {
    transform: rotate(180deg);
}
#vid-step-4-chevron {
    transition: transform 0.2s ease;
}
.step4-body {
    padding: 4px 24px 22px !important;
    border-top: 1px solid var(--border) !important;
    gap: 14px !important;
}
.step4-body:not(.is-open) {
    display: none !important;
}
#shared-audio-accordion {
    background: var(--surface) !important;
    border: 1px solid var(--border) !important;
    border-radius: var(--radius-card) !important;
    padding: 4px 18px !important;
}
#shared-audio-accordion button.label-wrap {
    min-height: 46px !important;
    color: var(--text-muted) !important;
    font-size: 13px !important;
}

/* ---- 4.7 Unified 4-State Progress Card (idle / running / done / error) ---- */
#studio-progress-host {
    padding: 0 !important;
    border: none !important;
    background: transparent !important;
    margin: 0 !important;
    overflow: visible !important;
}
.progress-card {
    overflow: visible !important;
    transition: border-color 0.2s ease, box-shadow 0.2s ease;
}
.progress-card[data-state="running"] {
    border-color: var(--accent-border) !important;
    box-shadow: 0 10px 30px rgba(109, 74, 255, 0.12);
}
.progress-card[data-state="error"] {
    border-color: var(--danger-border) !important;
}
.prog-view[hidden] {
    display: none !important;
}
.prog-step-pill {
    display: inline-flex;
    align-items: center;
    gap: 7px;
    padding: 5px 12px;
    border-radius: var(--radius-pill);
    background: var(--accent-soft-bg-2);
    border: 1px solid var(--accent-border);
    color: var(--accent-text);
    font-size: 12.5px;
    font-weight: 500;
    line-height: 1.3;
}
.prog-step-pill.is-subtle {
    background: var(--surface-2);
    border-color: var(--border-strong);
    color: var(--text-muted);
}
.prog-step-pill.is-ready-pill {
    background: var(--success-bg);
    border-color: rgba(52, 211, 153, 0.28);
    color: var(--success-text);
}
.pulse-dot {
    width: 7px;
    height: 7px;
    border-radius: 50%;
    background: #9F85FF;
    animation: studioPulse 1.4s ease-in-out infinite;
    flex-shrink: 0;
}
@keyframes studioPulse {
    0%, 100% { opacity: 1; transform: scale(1); }
    50% { opacity: 0.35; transform: scale(0.85); }
}

.metrics-grid {
    display: grid;
    grid-template-columns: repeat(3, minmax(0, 1fr));
    gap: 10px;
    margin: 0 0 14px 0;
}
.metric-cell {
    background: var(--surface-2);
    border: 1px solid var(--border);
    border-radius: var(--radius-input);
    padding: 10px 11px;
    display: flex;
    flex-direction: column;
    justify-content: space-between;
    gap: 4px;
    min-width: 0;
}
.metric-lbl {
    font-size: 11.5px;
    font-weight: 400;
    color: var(--text-muted);
    line-height: 1.35;
    overflow-wrap: anywhere;
}
.metric-val {
    font-size: 14px;
    font-weight: 600;
    color: var(--text);
    line-height: 1.35;
    font-variant-numeric: tabular-nums;
    white-space: nowrap;
}

.prog-cap-note {
    margin: 0 0 16px 0 !important;
    font-size: 12.5px !important;
    line-height: 1.5 !important;
    color: var(--text-muted) !important;
    overflow-wrap: anywhere;
}

.prog-cta-stack {
    display: flex;
    flex-direction: column;
    gap: 10px;
}
.prog-cta-stack[hidden] {
    display: none !important;
}
.studio-primary-cta {
    width: 100%;
    min-height: 48px;
    padding: 0 18px;
    border-radius: var(--radius-input);
    border: 1px solid transparent;
    background: var(--accent);
    color: #FFFFFF;
    font-family: var(--font-sans);
    font-size: 15px;
    font-weight: 600;
    display: inline-flex;
    align-items: center;
    justify-content: center;
    gap: 8px;
    cursor: pointer;
    transition: background 0.15s ease, opacity 0.15s ease;
}
.studio-primary-cta:hover:not(:disabled) {
    background: var(--accent-hover);
}
.studio-primary-cta:disabled {
    opacity: 0.52;
    cursor: not-allowed;
}
.studio-secondary-cta {
    width: 100%;
    min-height: 44px;
    padding: 0 14px;
    border-radius: var(--radius-input);
    border: 1px solid var(--border-strong);
    background: var(--surface-2);
    color: var(--text);
    font-family: var(--font-sans);
    font-size: 13.5px;
    font-weight: 500;
    display: inline-flex;
    align-items: center;
    justify-content: center;
    gap: 8px;
    cursor: pointer;
    transition: background 0.15s ease, border-color 0.15s ease, opacity 0.15s ease;
}
.studio-secondary-cta:hover:not(:disabled) {
    background: #22293D;
    border-color: var(--accent);
}
.studio-secondary-cta:disabled {
    opacity: 0.48;
    cursor: not-allowed;
}

/* Running state typography & animated striped progress bar */
.run-phase-row {
    display: flex;
    align-items: flex-end;
    justify-content: space-between;
    gap: 12px;
    margin-bottom: 10px;
}
.run-phase-titles {
    min-width: 0;
    flex: 1 1 auto;
}
.run-phase-main {
    font-size: 15px;
    font-weight: 600;
    color: var(--text);
    line-height: 1.4;
    overflow-wrap: anywhere;
}
.run-phase-sub {
    font-size: 13px;
    font-weight: 400;
    color: var(--text-muted);
    line-height: 1.45;
    margin-top: 2px;
    overflow-wrap: anywhere;
}
.run-pct-big {
    font-size: 44px;
    font-weight: 700;
    line-height: 1;
    letter-spacing: -0.02em;
    color: var(--text);
    font-variant-numeric: tabular-nums;
    flex-shrink: 0;
}
.run-bar-track {
    width: 100%;
    height: 12px;
    border-radius: var(--radius-pill);
    background: #262E40;
    overflow: hidden;
    margin-bottom: 8px;
}
.run-bar-fill {
    height: 100%;
    border-radius: var(--radius-pill);
    background-color: var(--accent);
    background-image: linear-gradient(
        45deg,
        rgba(255, 255, 255, 0.16) 25%,
        transparent 25%,
        transparent 50%,
        rgba(255, 255, 255, 0.16) 50%,
        rgba(255, 255, 255, 0.16) 75%,
        transparent 75%,
        transparent
    );
    background-size: 24px 24px;
    animation: studioBarStripes 1s linear infinite;
    transition: width 0.4s ease;
}
@keyframes studioBarStripes {
    from { background-position: 0 0; }
    to { background-position: 24px 0; }
}
.run-bar-meta {
    display: flex;
    align-items: center;
    justify-content: space-between;
    flex-wrap: wrap;
    gap: 6px 12px;
    font-size: 12px;
    color: var(--text-muted);
    margin-bottom: 14px;
}

.prog-warn-banner {
    display: flex;
    align-items: flex-start;
    gap: 9px;
    padding: 11px 13px;
    border-radius: var(--radius-input);
    background: var(--warn-bg);
    border: 1px solid var(--warn-border);
    color: var(--warn-text);
    font-size: 12.5px;
    line-height: 1.5;
    margin-bottom: 14px;
    overflow-wrap: anywhere;
}
.prog-warn-banner svg {
    flex-shrink: 0;
    margin-top: 2px;
}
.prog-warn-banner.is-danger {
    background: var(--danger-bg);
    border-color: var(--danger-border);
    color: var(--danger-text);
}

.studio-stop-btn {
    width: 100%;
    min-height: 46px;
    padding: 0 16px;
    border-radius: var(--radius-input);
    background: var(--danger-bg);
    border: 1px solid var(--danger-border);
    color: var(--danger-text);
    font-family: var(--font-sans);
    font-size: 14px;
    font-weight: 600;
    display: inline-flex;
    align-items: center;
    justify-content: center;
    gap: 8px;
    cursor: pointer;
    transition: background 0.15s ease, border-color 0.15s ease;
}
.studio-stop-btn:hover {
    background: #311C22;
    border-color: #823A40;
}

.prog-done-desc {
    margin: 0 0 16px 0 !important;
    font-size: 13.5px !important;
    line-height: 1.55 !important;
    color: var(--text-muted) !important;
    overflow-wrap: anywhere;
}
.is-danger-title {
    color: var(--danger-text) !important;
}
.prog-error-box {
    padding: 12px 14px;
    border-radius: var(--radius-input);
    background: var(--danger-bg);
    border: 1px solid var(--danger-border);
    color: var(--danger-text);
    font-size: 13.5px;
    line-height: 1.55;
    margin-bottom: 14px;
    overflow-wrap: anywhere;
}
#btn-open-hf-editor {
    min-height: 44px !important;
}

@media (max-width: 699px) {
    .metric-val {
        font-size: 14px;
    }
    .run-pct-big {
        font-size: 36px;
    }
}
@media (max-width: 480px) {
    .metrics-grid {
        grid-template-columns: 1fr;
    }
    .metric-val {
        white-space: normal;
    }
}

/* ---- 4.8 Publish Results Card: Audio Player & 3 Download Slots ---- */
.results-card {
    gap: 14px !important;
}
.results-card > div {
    border: none !important;
    background: transparent !important;
    padding: 0 !important;
    margin: 0 !important;
}
.results-head {
    margin-bottom: 2px !important;
}
.results-spec-meta {
    font-size: 12.5px;
    font-weight: 500;
    color: var(--text-muted);
    font-variant-numeric: tabular-nums;
}
.audio-empty-box {
    display: flex;
    align-items: center;
    gap: 14px;
    padding: 12px 14px;
    border-radius: var(--radius-input);
    background: var(--surface-2) !important;
    border: 1px solid var(--border) !important;
}
.audio-empty-box[hidden] {
    display: none !important;
}
.audio-play-btn {
    width: 44px;
    height: 44px;
    border-radius: 50%;
    border: 1px solid var(--border-strong);
    background: #232A3C;
    color: var(--text-subtle);
    display: inline-flex;
    align-items: center;
    justify-content: center;
    flex-shrink: 0;
    cursor: not-allowed;
}
.audio-empty-track-col {
    flex: 1 1 auto;
    min-width: 0;
    display: flex;
    flex-direction: column;
    gap: 8px;
}
.audio-empty-rail {
    width: 100%;
    height: 6px;
    border-radius: var(--radius-pill);
    background: var(--border-strong);
}
.audio-empty-meta {
    display: flex;
    align-items: center;
    justify-content: space-between;
    gap: 8px;
    font-size: 12px;
    color: var(--text-subtle);
}
.audio-empty-time {
    font-variant-numeric: tabular-nums;
    flex-shrink: 0;
}
.audio-empty-hint {
    text-align: center;
    color: var(--text-muted);
    overflow-wrap: anywhere;
}

#audio-output-player:not(.has-loaded-audio) {
    display: none !important;
}
#audio-output-player.has-loaded-audio {
    background: var(--surface-2) !important;
    border: 1px solid var(--border-strong) !important;
    border-radius: var(--radius-input) !important;
    padding: 10px 12px !important;
}
#video-output-player {
    background: var(--surface-2) !important;
    border: 1px solid var(--border-strong) !important;
    border-radius: var(--radius-input) !important;
    overflow: hidden !important;
}

.dl-slots-grid {
    display: grid;
    grid-template-columns: repeat(3, minmax(0, 1fr));
    gap: 10px;
}
.dl-slot {
    min-height: 48px;
    padding: 10px 8px;
    border-radius: var(--radius-input);
    border: 1.5px dashed var(--border-strong);
    background: rgba(26, 32, 48, 0.35);
    color: var(--text-subtle);
    font-family: var(--font-sans);
    font-size: 12.5px;
    font-weight: 500;
    display: inline-flex;
    align-items: center;
    justify-content: center;
    gap: 6px;
    white-space: nowrap;
    cursor: not-allowed;
    transition: border-color 0.15s ease, background 0.15s ease, color 0.15s ease;
    text-align: center;
}
.dl-slot svg {
    flex-shrink: 0;
}
.dl-slot.is-ready:not(:disabled) {
    border-style: solid;
    border-color: var(--border-strong);
    background: var(--surface-2);
    color: var(--text);
    font-weight: 600;
    cursor: pointer;
}
.dl-slot.is-ready:not(:disabled):hover {
    border-color: var(--accent);
    background: var(--accent-soft-bg);
    color: #FFFFFF;
}
@media (max-width: 440px) {
    .dl-slots-grid {
        grid-template-columns: 1fr;
    }
}

/* ---- 4.9 Collapsible Production Guide (<details>) ---- */
#studio-guide-host {
    padding: 0 !important;
    border: none !important;
    background: transparent !important;
    margin: 0 !important;
}
.guide-details {
    padding: 0 !important;
}
.guide-summary {
    list-style: none;
    min-height: 52px;
    padding: 14px 22px;
    display: flex;
    align-items: center;
    justify-content: space-between;
    gap: 12px;
    cursor: pointer;
    color: var(--text);
    font-size: 14.5px;
    font-weight: 600;
    user-select: none;
    border-radius: var(--radius-card);
}
.guide-summary::-webkit-details-marker {
    display: none;
}
.guide-summary:hover {
    background: rgba(255, 255, 255, 0.025);
}
.guide-summary-left {
    display: inline-flex;
    align-items: center;
    gap: 9px;
}
.guide-summary-left svg {
    color: var(--accent-text);
    flex-shrink: 0;
}
.guide-chevron {
    color: var(--text-muted);
    transition: transform 0.2s ease;
    flex-shrink: 0;
}
.guide-details[open] .guide-chevron {
    transform: rotate(180deg);
}
.guide-body {
    padding: 4px 22px 18px;
    border-top: 1px solid var(--border);
}
.guide-list {
    margin: 12px 0 12px 0 !important;
    padding-left: 18px !important;
    display: flex;
    flex-direction: column;
    gap: 8px;
    font-size: 13.5px;
    line-height: 1.55;
    color: var(--text-muted);
}
.guide-list strong {
    color: var(--text);
    font-weight: 600;
}
.guide-list code {
    font-family: var(--font-mono);
    font-size: 12px;
    background: var(--surface-2);
    border: 1px solid var(--border-strong);
    color: var(--accent-text);
    padding: 1px 6px;
    border-radius: 4px;
}
.guide-watermark-note {
    margin: 0 !important;
    padding-top: 10px;
    border-top: 1px solid var(--border);
    display: flex;
    align-items: center;
    gap: 7px;
    font-size: 12px !important;
    color: var(--text-subtle) !important;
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

STUDIO_TAB_NAV_JS = r"""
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

  // Accessible Confirmation Dialog helper (used for Clear Script & Stop Render)
  let confirmCallback = null;
  let lastTriggerEl = null;
  const ensureConfirmModal = () => {
    let modal = document.getElementById('studio-confirm-modal');
    if (modal) return modal;
    modal = document.createElement('div');
    modal.id = 'studio-confirm-modal';
    modal.className = 'studio-modal-backdrop';
    modal.hidden = true;
    modal.innerHTML = `
      <div class="studio-modal-dialog" role="alertdialog" aria-modal="true" aria-labelledby="studio-modal-title" aria-describedby="studio-modal-desc">
        <h3 id="studio-modal-title" class="studio-modal-title">Xác nhận</h3>
        <p id="studio-modal-desc" class="studio-modal-desc"></p>
        <div class="studio-modal-actions">
          <button type="button" id="studio-modal-cancel" class="studio-modal-btn">Hủy</button>
          <button type="button" id="studio-modal-ok" class="studio-modal-btn is-danger">Xác nhận</button>
        </div>
      </div>
    `;
    document.body.appendChild(modal);
    const close = () => {
      modal.hidden = true;
      confirmCallback = null;
      if (lastTriggerEl && typeof lastTriggerEl.focus === 'function') lastTriggerEl.focus();
    };
    modal.querySelector('#studio-modal-cancel').addEventListener('click', close);
    modal.addEventListener('click', (e) => { if (e.target === modal) close(); });
    modal.querySelector('#studio-modal-ok').addEventListener('click', () => {
      const fn = confirmCallback;
      close();
      if (fn) fn();
    });
    return modal;
  };

  window.__studioConfirm = ({ title, desc, okLabel, triggerEl, onConfirm }) => {
    const modal = ensureConfirmModal();
    lastTriggerEl = triggerEl || document.activeElement;
    confirmCallback = onConfirm;
    modal.querySelector('#studio-modal-title').textContent = title || 'Xác nhận';
    modal.querySelector('#studio-modal-desc').textContent = desc || '';
    const okBtn = modal.querySelector('#studio-modal-ok');
    okBtn.textContent = okLabel || 'Xác nhận';
    modal.hidden = false;
    setTimeout(() => okBtn.focus(), 20);
  };

  const setGradioTextareaValue = (ta, nextVal, caretPos) => {
    if (!ta) return;
    const setter = Object.getOwnPropertyDescriptor(window.HTMLTextAreaElement.prototype, 'value')?.set;
    if (setter) setter.call(ta, nextVal);
    else ta.value = nextVal;
    ta.dispatchEvent(new Event('input', { bubbles: true }));
    ta.dispatchEvent(new Event('change', { bubbles: true }));
    if (typeof caretPos === 'number') {
      ta.selectionStart = caretPos;
      ta.selectionEnd = caretPos;
    }
    ta.focus();
    scheduleScriptDurationCalc();
  };

  const insertTagAtCursor = (tagStr, isSectionBreak) => {
    const ta = document.querySelector('#vid-script-input textarea');
    if (!ta) return;
    const val = ta.value || '';
    const start = typeof ta.selectionStart === 'number' ? ta.selectionStart : val.length;
    const end = typeof ta.selectionEnd === 'number' ? ta.selectionEnd : val.length;
    const before = val.slice(0, start);
    const after = val.slice(end);
    let insert = tagStr;
    if (isSectionBreak) {
      const prefix = before.length === 0 ? '' : (before.endsWith('\n') ? '' : '\n');
      const suffix = after.startsWith('\n') ? '' : '\n';
      insert = prefix + '---' + suffix;
    } else if (before.length > 0 && !/\s$/.test(before)) {
      insert = ' ' + insert;
    }
    const nextVal = before + insert + after;
    setGradioTextareaValue(ta, nextVal, before.length + insert.length);
  };

  const fmtMinSec = (sec, approx = false) => {
    const s = Math.max(0, Math.round(Number(sec) || 0));
    const pfx = approx ? '~' : '';
    if (s >= 60) {
      const m = Math.floor(s / 60);
      const rem = String(s % 60).padStart(2, '0');
      return `${pfx}${m} phút ${rem}s`;
    }
    return `${pfx}${s}s`;
  };

  let durTimer = null;
  const updateScriptDurationNow = () => {
    const ta = document.querySelector('#vid-script-input textarea');
    const out = document.getElementById('vid-footer-dur');
    if (!ta || !out) return;
    const raw = (ta.value || '').trim();
    if (!raw) {
      out.textContent = 'Độ dài video ước tính ~0s';
      return;
    }
    const clean = raw.replace(/\[[^\]]*\]/g, ' ');
    let explicitPause = 0;
    const pauseMatches = raw.matchAll(/\[nghỉ\s*([\d.]+)\s*s?\]/gi);
    for (const m of pauseMatches) explicitPause += parseFloat(m[1]) || 0;
    const ellipsisCount = (clean.match(/\.\.\.|…/g) || []).length;
    const secBreakCount = (clean.match(/---/g) || []).length;
    const voiceSec = clean.trim().length / 11.0 + 1.5 * ellipsisCount + 2.5 * secBreakCount + explicitPause;
    const videoSec = voiceSec + 2.4;
    out.textContent = `Độ dài video ước tính ${fmtMinSec(videoSec, true)}`;
  };
  const scheduleScriptDurationCalc = () => {
    clearTimeout(durTimer);
    durTimer = setTimeout(updateScriptDurationNow, 480);
  };

  const enhanceStepInputs = () => {
    // 1. Transform Step 1 Radio labels into structured 2-line Radio Cards (preserving real <input type="radio">)
    const radioWrap = document.getElementById('vid-source-radio');
    if (radioWrap) {
      const labels = radioWrap.querySelectorAll('label');
      labels.forEach((lbl) => {
        if (lbl.dataset.rcEnhanced === '1') return;
        const span = lbl.querySelector('span');
        const input = lbl.querySelector('input[type="radio"]');
        if (!span || !input) return;
        const txt = span.textContent || '';
        const isNew = txt.includes('Tạo mới');
        span.className = 'rc-body';
        span.innerHTML = isNew
          ? '<strong class="rc-title">Tạo giọng đọc mới từ kịch bản</strong><span class="rc-desc">Sinh giọng + phụ đề, rồi dựng luôn video MP4</span>'
          : '<strong class="rc-title">Dùng file có sẵn</strong><span class="rc-desc">Tải lên Audio (.WAV) + Phụ đề (.SRT)</span>';
        lbl.dataset.rcEnhanced = '1';
      });
    }

    // 2. Wire sr-only <label for="vid-script-ta"> to actual textarea & bind 500ms debounced duration
    const ta = document.querySelector('#vid-script-input textarea');
    if (ta && ta.id !== 'vid-script-ta') {
      ta.id = 'vid-script-ta';
      ta.addEventListener('input', scheduleScriptDurationCalc);
      updateScriptDurationNow();
    }

    // 3. Ensure Step 2 selects/inputs have explicit <label for> pairing
    ['vid-voice-select', 'vid-style-dd'].forEach((cid) => {
      const host = document.getElementById(cid);
      if (!host || host.dataset.lblPaired === '1') return;
      const inp = host.querySelector('input, select');
      const lbl = host.querySelector('label');
      if (inp && lbl) {
        const inpId = inp.id || (cid + '-input');
        inp.id = inpId;
        lbl.setAttribute('for', inpId);
        host.dataset.lblPaired = '1';
      }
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

    const dlSlotBtn = ev.target.closest && ev.target.closest('.dl-slot');
    if (dlSlotBtn && !dlSlotBtn.disabled) {
      const map = {
        'ui-dl-mp4': 'dl-mp4-real',
        'ui-dl-wav': 'dl-wav-real',
        'ui-dl-srt': 'dl-srt-real',
      };
      const realHost = document.getElementById(map[dlSlotBtn.id] || '');
      if (realHost) {
        const anchor = realHost.querySelector('a[href]');
        const innerBtn = realHost.tagName === 'A' || realHost.tagName === 'BUTTON' ? realHost : realHost.querySelector('button');
        if (anchor) anchor.click();
        else if (innerBtn) innerBtn.click();
      }
      return;
    }

    const createVidBtn = ev.target.closest && ev.target.closest('#ui-btn-create-video, #ui-btn-again-video');
    if (createVidBtn) {
      lastActionBtnId = 'btn-generate-video';
      clickRealGradioBtn('btn-generate-video');
      return;
    }

    const prevVidBtn = ev.target.closest && ev.target.closest('#ui-btn-preview-video');
    if (prevVidBtn) {
      lastActionBtnId = 'btn-preview-video';
      clickRealGradioBtn('btn-preview-video');
      return;
    }

    const retryBtn = ev.target.closest && ev.target.closest('#ui-btn-retry');
    if (retryBtn) {
      clickRealGradioBtn(lastActionBtnId || 'btn-generate-video');
      return;
    }

    const stopUiBtn = ev.target.closest && ev.target.closest('#ui-btn-stop');
    if (stopUiBtn) {
      window.__studioConfirm({
        title: 'Dừng xử lý?',
        desc: 'Dừng xử lý? Tiến độ hiện tại sẽ mất.',
        okLabel: 'Dừng xử lý',
        triggerEl: stopUiBtn,
        onConfirm: () => clickRealGradioBtn('btn-stop-real'),
      });
      return;
    }

    const step4Btn = ev.target.closest && ev.target.closest('#vid-step-4-toggle');
    if (step4Btn) {
      const body = document.getElementById('vid-step-4-body');
      const lbl = document.getElementById('vid-step-4-toggle-lbl');
      if (body) {
        const nextOpen = !body.classList.contains('is-open');
        body.classList.toggle('is-open', nextOpen);
        step4Btn.setAttribute('aria-expanded', nextOpen ? 'true' : 'false');
        if (lbl) lbl.textContent = nextOpen ? 'Thu gọn' : 'Mở rộng';
      }
      return;
    }

    const chipBtn = ev.target.closest && ev.target.closest('.tag-chip');
    if (chipBtn) {
      insertTagAtCursor(chipBtn.dataset.insert || '', chipBtn.dataset.sectionBreak === '1');
      return;
    }

    const medBtn = ev.target.closest && ev.target.closest('#ui-btn-sample-med');
    if (medBtn) {
      const legacyMed = document.querySelector('#legacy-vid-med button, #legacy-vid-med');
      if (legacyMed && typeof legacyMed.click === 'function') {
        legacyMed.click();
        setTimeout(updateScriptDurationNow, 180);
      }
      return;
    }

    const clrBtn = ev.target.closest && ev.target.closest('#ui-btn-clear-script');
    if (clrBtn) {
      window.__studioConfirm({
        title: 'Xóa kịch bản video?',
        desc: 'Toàn bộ nội dung kịch bản hiện tại sẽ bị xóa.',
        okLabel: 'Xóa kịch bản',
        triggerEl: clrBtn,
        onConfirm: () => {
          const ta = document.querySelector('#vid-script-input textarea');
          setGradioTextareaValue(ta, '', 0);
        },
      });
      return;
    }

    const btn = ev.target.closest && ev.target.closest('.studio-tab-btn');
    if (!btn) return;
    const real = realTabButton(btn.dataset.tab);
    if (real) real.click();
    setTimeout(sync, 60);
  });

  document.addEventListener('keydown', (ev) => {
    const activeTabBtn = ev.target.closest && ev.target.closest('.studio-tab-btn');
    if (activeTabBtn && (ev.key === 'ArrowRight' || ev.key === 'ArrowLeft')) {
      const visibleTabs = [...document.querySelectorAll('.studio-tab-btn')].filter(b => !b.hidden);
      const idx = visibleTabs.indexOf(activeTabBtn);
      if (idx !== -1 && visibleTabs.length > 1) {
        ev.preventDefault();
        const nextIdx = (idx + (ev.key === 'ArrowRight' ? 1 : visibleTabs.length - 1)) % visibleTabs.length;
        visibleTabs[nextIdx].focus();
        visibleTabs[nextIdx].click();
      }
      return;
    }
    if (ev.key === 'Escape') {
      const modal = document.getElementById('studio-confirm-modal');
      if (modal && !modal.hidden) {
        modal.querySelector('#studio-modal-cancel')?.click();
        return;
      }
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

  // ---- Spec Section 4.7 & 5: Frontend Progress Parser & 4-State Card Sync ----
  const ENABLE_SLOW_WARNING = true;
  let lastActionBtnId = 'btn-generate-video';
  let lastAnnouncedKey = '';
  let cachedInitEstSec = 0;
  let cachedStallSec = 180;
  let cachedHardCapSec = 1800;
  let cachedThreads = '4';

  const parseSec = (str) => {
    if (!str) return 0;
    const s = String(str).trim();
    const m1 = s.match(/(?:(\d+)\s*(?:phút|m)\s*)?(\d+(?:\.\d+)?)\s*s\b/i);
    if (m1) return (parseInt(m1[1] || '0', 10) * 60) + parseFloat(m1[2] || '0');
    const m2 = s.match(/(\d+)\s*phút/i);
    if (m2) return parseInt(m2[1], 10) * 60;
    return 0;
  };

  const fmtPadMinSec = (sec, approx = false) => {
    const total = Math.max(0, Math.round(Number(sec) || 0));
    const m = Math.floor(total / 60);
    const rem = String(total % 60).padStart(2, '0');
    return `${approx ? '~' : ''}${m} phút ${rem}s`;
  };

  const announcePolite = (key, text) => {
    if (!key || key === lastAnnouncedKey) return;
    lastAnnouncedKey = key;
    const live = document.getElementById('prog-sr-live');
    if (live) live.textContent = text;
  };

  const clickRealGradioBtn = (elemId) => {
    const host = document.getElementById(elemId);
    if (!host) return;
    const btn = host.tagName === 'BUTTON' ? host : host.querySelector('button');
    if (btn && !btn.disabled) btn.click();
  };

  const parseIdleEstimate = (rawEst) => {
    if (!rawEst) return null;
    const clean = rawEst.replace(/\*\*/g, '');
    const mVid = clean.match(/Video\s*[≈~]\s*((?:\d+\s*phút\s*)?\d+s)/i);
    const mEst = clean.match(/(?:Render\s+)?Ước tính\s*[≈~]\s*((?:\d+\s*phút\s*)?\d+s)/i);
    const mPrev = clean.match(/Xem thử\s*\d+s\s*[≈~]\s*((?:\d+\s*phút\s*)?\d+s)/i);
    const mThr = clean.match(/(\d+|auto)\s*luồng/i);
    const mStall = clean.match(/(?:đứng im|Treo)\s*>\s*((?:\d+\s*phút\s*)?\d+s)/i);
    const mCap = clean.match(/trần(?:\s*tối đa)?\s*((?:\d+\s*phút\s*)?\d+s)/i);
    return {
      vidSec: mVid ? parseSec(mVid[1]) : 0,
      estSec: mEst ? parseSec(mEst[1]) : 0,
      prevSec: mPrev ? parseSec(mPrev[1]) : 0,
      threads: mThr ? mThr[1] : null,
      stallSec: mStall ? parseSec(mStall[1]) : 0,
      capSec: mCap ? parseSec(mCap[1]) : 0,
    };
  };

  const syncProgressCard = () => {
    const card = document.getElementById('studio-progress-card');
    if (!card) return;

    const isVideoTab = isShown(document.getElementById('tab-video'));
    const statusTa = document.querySelector('#status-output-src textarea, #status-output-src input');
    const runEstTa = document.querySelector('#estimate-output-src textarea, #estimate-output-src input');
    const idleEstEl = document.getElementById('vid-estimate-src');
    const genBtnReal = document.querySelector('#btn-generate-video button, #btn-generate-video');
    const prevBtnReal = document.querySelector('#btn-preview-video button, #btn-preview-video');
    const stopBtnReal = document.querySelector('#btn-stop-real button, #btn-stop-real');

    const rawStatus = (statusTa ? statusTa.value : '').trim();
    const rawRunEst = (runEstTa ? runEstTa.value : '').trim();
    const rawIdleEst = (idleEstEl ? idleEstEl.textContent : '').trim();

    // Update cached baseline estimates from vid_estimate_src & estimate_output
    const parsedIdle = parseIdleEstimate(rawIdleEst);
    const parsedRun = parseIdleEstimate(rawRunEst);
    if (parsedIdle) {
      if (parsedIdle.estSec > 0 && !(stopBtnReal && !stopBtnReal.disabled)) cachedInitEstSec = parsedIdle.estSec;
      if (parsedIdle.stallSec > 0) cachedStallSec = parsedIdle.stallSec;
      if (parsedIdle.capSec > 0) cachedHardCapSec = parsedIdle.capSec;
      if (parsedIdle.threads) cachedThreads = parsedIdle.threads;
    }
    if (parsedRun) {
      if (parsedRun.estSec > 0) cachedInitEstSec = parsedRun.estSec;
      if (parsedRun.stallSec > 0) cachedStallSec = parsedRun.stallSec;
      if (parsedRun.capSec > 0) cachedHardCapSec = parsedRun.capSec;
      if (parsedRun.threads) cachedThreads = parsedRun.threads;
    }

    // Mirror idle CTA button readiness & labels
    const uiCreateBtn = document.getElementById('ui-btn-create-video');
    const uiPrevBtn = document.getElementById('ui-btn-preview-video');
    const uiPrevLbl = document.getElementById('ui-btn-preview-video-lbl');
    const idleCtas = document.getElementById('idle-video-ctas');
    const doneCtas = document.getElementById('done-video-ctas');
    const modelPill = document.getElementById('prog-idle-model-pill');

    const readyToRun = !!(genBtnReal && !genBtnReal.disabled);
    if (uiCreateBtn) uiCreateBtn.disabled = !readyToRun;
    if (uiPrevBtn) uiPrevBtn.disabled = !(prevBtnReal && !prevBtnReal.disabled);
    if (uiPrevLbl && parsedIdle && parsedIdle.prevSec > 0) {
      uiPrevLbl.textContent = `Xem thử 5s đầu · ${fmtPadMinSec(parsedIdle.prevSec, true)}`;
    }
    if (idleCtas) idleCtas.hidden = !isVideoTab;
    if (doneCtas) doneCtas.hidden = !isVideoTab;
    if (modelPill) {
      modelPill.textContent = readyToRun ? 'Sẵn sàng' : 'Đang nạp mô hình...';
      modelPill.classList.toggle('is-ready-pill', readyToRun);
      modelPill.classList.toggle('is-subtle', !readyToRun);
    }

    // Populate IDLE metrics
    if (parsedIdle) {
      const elVid = document.getElementById('idle-vid-dur');
      const elEst = document.getElementById('idle-est-dur');
      const elThr = document.getElementById('idle-threads');
      const elCap = document.getElementById('idle-cap-note');
      if (elVid && parsedIdle.vidSec > 0) elVid.textContent = fmtPadMinSec(parsedIdle.vidSec, true);
      if (elEst && parsedIdle.estSec > 0) elEst.textContent = fmtPadMinSec(parsedIdle.estSec, true);
      if (elThr && cachedThreads) elThr.textContent = `${cachedThreads} luồng`;
      if (elCap) {
        elCap.textContent = `Chỉ dừng khi một luồng treo >${fmtPadMinSec(cachedStallSec)} · trần tổng ${fmtPadMinSec(cachedHardCapSec)}`;
      }
      const footerDur = document.getElementById('vid-footer-dur');
      if (footerDur && parsedIdle.vidSec > 0) {
        footerDur.textContent = `Độ dài video ước tính ${fmtPadMinSec(parsedIdle.vidSec, true)}`;
      }
    }

    // Classify current state: idle | running | done | error
    let state = 'idle';
    const isInitialBanner = !rawStatus || rawStatus.includes('Sẵn sàng. Chọn giọng');
    const isStoppedMsg = rawStatus.startsWith('⏹️') || rawStatus.includes('Đã dừng');
    const isErrorMsg = rawStatus.startsWith('❌') || rawStatus.startsWith('⚠️') || rawStatus.includes('thất bại') || rawStatus.includes('bị treo') || rawStatus.includes('vượt trần');
    const isFinalDone =
      (rawStatus.startsWith('✅') || rawStatus.startsWith('👀')) &&
      !rawStatus.startsWith('[Bước 1/') &&
      !rawStatus.startsWith('[Xem thử 1/');
    const stopActive = !!(stopBtnReal && !stopBtnReal.disabled);

    if (isErrorMsg || isStoppedMsg) {
      state = 'error';
    } else if (isFinalDone && !stopActive) {
      state = 'done';
    } else if (!isInitialBanner || stopActive) {
      state = 'running';
    }

    card.dataset.state = state;
    card.querySelector('.prog-view-idle').hidden = state !== 'idle';
    card.querySelector('.prog-view-running').hidden = state !== 'running';
    card.querySelector('.prog-view-done').hidden = state !== 'done';
    card.querySelector('.prog-view-error').hidden = state !== 'error';

    if (state === 'running') {
      let body = rawStatus;
      let stepLabel = isVideoTab ? 'Bước 1/2 · Chuẩn bị' : 'Đang tạo giọng nói';
      const mStep = body.match(/^\[(Bước|Xem thử)\s+(\d+)\/(\d+)\s*·\s*([^\]]+)\]\s*(.*)$/);
      if (mStep) {
        stepLabel = `${mStep[1]} ${mStep[2]}/${mStep[3]} · ${mStep[4].trim()}`;
        body = mStep[5].trim();
      }
      // Strip leading decorative emoji from backend status text
      const cleanBody = body.replace(/^[^\p{L}\p{N}\[]+/u, '').trim();

      let phaseLabel = mStep && mStep[2] === '1' ? 'Đang tạo giọng đọc' : 'Đang dựng video';
      let subPhase = cleanBody || 'Đang xử lý...';
      let pct = mStep && mStep[2] === '2' ? 8 : 4;
      let framesTxt = mStep && mStep[2] === '1' ? 'Chuẩn hóa kịch bản & âm thanh' : 'Đang chuẩn bị khung hình';
      let elapsedSec = 0;
      let remSec = 0;

      // Match HyperFrames @hf-progress tick
      const mHf = cleanBody.match(/(Đang xuất MP4):\s*(\d+)%\s*—\s*([^·(]+?)(?:\s*\((\d+)\/(\d+)\s*khung\))?\s*·\s*Đã chạy\s*((?:\d+\s*phút\s*)?\d+s)(?:\s*·\s*Còn\s*~?((?:\d+\s*phút\s*)?\d+s))?/i);
      if (mHf) {
        phaseLabel = mHf[1].trim();
        pct = Math.max(0, Math.min(100, parseInt(mHf[2], 10) || 0));
        subPhase = mHf[3].trim();
        if (mHf[4] && mHf[5]) {
          framesTxt = `Khung hình ${mHf[4]} / ${mHf[5]}`;
        } else {
          framesTxt = subPhase;
        }
        elapsedSec = parseSec(mHf[6]);
        remSec = mHf[7] ? parseSec(mHf[7]) : 0;
        const mThrInStatus = cleanBody.match(/(\d+|auto)\s*luồng/i);
        if (mThrInStatus) cachedThreads = mThrInStatus[1];
        const mStallInStatus = cleanBody.match(/treo\s*>\s*((?:\d+\s*phút\s*)?\d+s)/i);
        if (mStallInStatus) cachedStallSec = parseSec(mStallInStatus[1]);
      } else {
        // Match Step 1 TTS segment progress
        const mSeg = cleanBody.match(/(?:Đang xử lý (?:đoạn|batch|lô)|Đã xong)\s+(\d+)\/(\d+)/i);
        if (mSeg) {
          const curS = parseInt(mSeg[1], 10) || 1;
          const totS = Math.max(1, parseInt(mSeg[2], 10) || 1);
          pct = Math.min(96, Math.round((curS / totS) * 100));
          framesTxt = `Đoạn ${curS} / ${totS}`;
          subPhase = `Đang tổng hợp giọng đọc (${curS}/${totS})`;
        }
        const mRemTts = (cleanBody + ' ' + rawRunEst).match(/còn lại:\s*((?:\d+\s*(?:phút|m)\s*)?\d+s)/i);
        if (mRemTts) remSec = parseSec(mRemTts[1]);
      }

      document.getElementById('run-heading').textContent = isVideoTab ? 'Đang dựng video' : 'Đang xử lý âm thanh';
      document.getElementById('run-step-text').textContent = stepLabel;
      document.getElementById('run-phase-label').textContent = phaseLabel;
      document.getElementById('run-subphase-label').textContent = subPhase;
      document.getElementById('run-pct-big').textContent = `${pct}%`;

      const fill = document.getElementById('run-bar-fill');
      const barAria = document.getElementById('run-bar-aria');
      const nativeProg = document.getElementById('run-native-progress');
      if (fill) fill.style.width = `${pct}%`;
      if (barAria) barAria.setAttribute('aria-valuenow', String(pct));
      if (nativeProg) {
        nativeProg.value = pct;
        nativeProg.textContent = `${pct}%`;
      }

      document.getElementById('run-frames-text').textContent = framesTxt;
      document.getElementById('run-threads-text').textContent = `${cachedThreads} luồng song song`;
      document.getElementById('run-elapsed').textContent = fmtPadMinSec(elapsedSec, false);
      document.getElementById('run-remaining').textContent = remSec > 0 ? fmtPadMinSec(remSec, true) : 'Đang tính...';
      document.getElementById('run-est-init').textContent = cachedInitEstSec > 0 ? fmtPadMinSec(cachedInitEstSec, true) : '—';

      // Spec Section 5: Slow warning & Hard-cap danger banner calculation
      const warnBox = document.getElementById('run-warn-banner');
      const warnTxt = document.getElementById('run-warn-text');
      const basePolicy = `Chỉ tự dừng khi một luồng treo >${fmtPadMinSec(cachedStallSec)} · trần tổng ${fmtPadMinSec(cachedHardCapSec)}.`;
      const projected = elapsedSec + remSec;
      const delta = (elapsedSec > 0 && remSec > 0 && cachedInitEstSec > 0) ? (projected - cachedInitEstSec) : 0;
      const nearHardCap = cachedHardCapSec > 0 && projected > cachedHardCapSec * 0.8;

      if (warnBox && warnTxt) {
        warnBox.classList.toggle('is-danger', nearHardCap);
        const prefixes = [];
        if (nearHardCap) {
          prefixes.push('Sắp chạm trần thời gian.');
        } else if (ENABLE_SLOW_WARNING && delta > 60) {
          prefixes.push(`Chậm hơn ước tính ${fmtPadMinSec(delta, true)}.`);
        }
        warnTxt.textContent = prefixes.length ? `${prefixes.join(' ')} ${basePolicy}` : basePolicy;
      }

      announcePolite(`run:${stepLabel}:${phaseLabel}`, `${stepLabel} — ${phaseLabel}: ${subPhase}`);
    } else if (state === 'done') {
      const mDoneSec = rawStatus.match(/(?:Render trong|48kHz\s*·|Thời gian:)\s*([\d.]+)s/i);
      const doneSec = mDoneSec ? parseFloat(mDoneSec[1]) : 0;
      const doneTimeTxt = document.getElementById('done-time-text');
      const doneSummary = document.getElementById('done-summary-text');
      if (doneTimeTxt) {
        doneTimeTxt.textContent = doneSec > 0 ? `Tổng thời gian ${fmtPadMinSec(doneSec)}` : 'Hoàn thành';
      }
      if (doneSummary) {
        doneSummary.textContent = rawStatus.replace(/^[^\p{L}\p{N}]+/u, '').trim();
      }
      announcePolite(`done:${rawStatus.slice(0, 40)}`, 'Đã xử lý hoàn tất.');
    } else if (state === 'error') {
      const errHeading = document.getElementById('err-heading');
      const errBadgeTxt = document.getElementById('err-badge-text');
      const errMsgBox = document.getElementById('err-message-box');
      if (errHeading) errHeading.textContent = isStoppedMsg ? 'Đã dừng xử lý' : 'Lỗi xử lý';
      if (errBadgeTxt) errBadgeTxt.textContent = isStoppedMsg ? 'Đã dừng' : 'Cần kiểm tra';
      if (errMsgBox) errMsgBox.textContent = rawStatus.replace(/^[^\p{L}\p{N}]+/u, '').trim() || 'Đã dừng xử lý.';
      announcePolite(`err:${rawStatus.slice(0, 40)}`, errMsgBox ? errMsgBox.textContent : 'Lỗi xử lý');
    } else {
      lastAnnouncedKey = 'idle';
    }
  };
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

  const syncResultsCard = () => {
    // 1. Toggle empty audio placeholder vs active Gradio audio player
    const audioPlayer = document.getElementById('audio-output-player');
    const emptyBox = document.getElementById('audio-empty-placeholder');
    if (audioPlayer && emptyBox) {
      const hasWaveform = !!(
        audioPlayer.querySelector('audio[src]') ||
        audioPlayer.querySelector('canvas') ||
        audioPlayer.querySelector('[data-testid="waveform-Audio"]') ||
        audioPlayer.querySelector('.controls')
      );
      audioPlayer.classList.toggle('has-loaded-audio', hasWaveform);
      emptyBox.hidden = hasWaveform;
    }

    // 2. Sync 3 download slots with real Gradio DownloadButtons
    const slotPairs = [
      ['ui-dl-mp4', 'dl-mp4-real'],
      ['ui-dl-wav', 'dl-wav-real'],
      ['ui-dl-srt', 'dl-srt-real'],
    ];
    for (const [uiId, realId] of slotPairs) {
      const uiBtn = document.getElementById(uiId);
      const realEl = document.getElementById(realId);
      if (!uiBtn || !realEl) continue;
      const isVisible = !realEl.classList.contains('hide') && !realEl.classList.contains('hidden') && getComputedStyle(realEl).display !== 'none';
      const anchor = realEl.querySelector('a[href]');
      const hasHref = !!(anchor && anchor.getAttribute('href'));
      const ready = isVisible && (hasHref || !realEl.querySelector('button')?.disabled);
      uiBtn.disabled = !ready;
      uiBtn.classList.toggle('is-ready', ready);
    }
  };

  let pending = false;
  const schedule = () => {
    if (pending) return;
    pending = true;
    requestAnimationFrame(() => { pending = false; sync(); syncEnginePill(); enhanceStepInputs(); syncProgressCard(); syncResultsCard(); });
  };
  const start = () => {
    new MutationObserver(schedule).observe(document.body, {
      subtree: true, childList: true, attributes: true, attributeFilter: ['style', 'class', 'disabled', 'href'],
    });
    setInterval(() => { syncProgressCard(); syncResultsCard(); }, 250);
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
