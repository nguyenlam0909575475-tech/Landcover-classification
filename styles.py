"""
Hệ thống Design Tokens 3 tầng (Primitive -> Semantic -> Component) & CSS tinh chỉnh cho Gradio 6.
Áp dụng triết lý thiết kế từ frontend-design, design-system và emil-design-eng.
"""

GOOGLE_FONTS_HEAD = """
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?family=Be+Vietnam+Pro:wght@400;500;600;700&family=JetBrains+Mono:wght@400;500;600&display=swap" rel="stylesheet">
"""

CUSTOM_CSS = """
/* ==========================================================================
   LAYER 1: PRIMITIVE TOKENS
   ========================================================================== */
:root {
  --p-mist-100: #EEF2F6;
  --p-white: #FFFFFF;
  --p-slate-50: #F7F9FC;
  --p-slate-100: #EFF3F8;
  --p-slate-200: #DCE4EE;
  --p-slate-300: #C4D0DE;
  --p-slate-500: #647687;
  --p-slate-700: #334554;
  --p-slate-900: #0F1D28;

  --p-pine-900: #0F3A32;
  --p-pine-800: #164E43;
  --p-pine-700: #1E6456;
  --p-pine-100: #E3F1EE;
  --p-pine-50: #F1F8F6;

  --p-green-700: #15603A;
  --p-green-100: #E5F5EC;
  --p-red-700: #9E2A2B;
  --p-red-100: #FCEAEA;

  --font-sans: 'Be Vietnam Pro', -apple-system, BlinkMacSystemFont, 'Segoe UI', sans-serif;
  --font-mono: 'JetBrains Mono', ui-monospace, SFMono-Regular, Consolas, monospace;

  --ease-out-strong: cubic-bezier(0.23, 1, 0.32, 1);

  --radius-xl: 20px;
  --radius-lg: 14px;
  --radius-md: 10px;
  --radius-sm: 8px;

  /* ==========================================================================
     LAYER 2: SEMANTIC TOKENS
     ========================================================================== */
  --bg-canvas: var(--p-mist-100);
  --bg-surface: var(--p-white);
  --bg-subtle: var(--p-slate-50);
  --bg-track: var(--p-slate-100);

  --border-card: var(--p-slate-200);
  --border-control: var(--p-slate-300);

  --text-primary: var(--p-slate-900);
  --text-secondary: var(--p-slate-700);
  --text-muted: var(--p-slate-500);

  --accent-primary: var(--p-pine-800);
  --accent-primary-hover: var(--p-pine-700);
  --accent-primary-active: var(--p-pine-900);
  --accent-soft: var(--p-pine-100);
  --accent-wash: var(--p-pine-50);

  --status-ok-bg: var(--p-green-100);
  --status-ok-fg: var(--p-green-700);
  --status-err-bg: var(--p-red-100);
  --status-err-fg: var(--p-red-700);

  /* ==========================================================================
     LAYER 3: COMPONENT TOKENS
     ========================================================================== */
  --card-shadow: 0 1px 2px rgba(15, 29, 40, 0.04), 0 8px 24px rgba(15, 29, 40, 0.035);
  --pill-shadow: 0 1px 3px rgba(15, 29, 40, 0.09), 0 1px 1px rgba(15, 29, 40, 0.05);
}

/* ==========================================================================
   BASE RESET & GRADIO CHROME CLEANUP
   ========================================================================== */
body,
.gradio-container {
  background-color: var(--bg-canvas) !important;
  color: var(--text-primary) !important;
  font-family: var(--font-sans) !important;
  -webkit-font-smoothing: antialiased;
}

.gradio-container {
  max-width: 1360px !important;
  margin: 0 auto !important;
  padding: 20px 24px 36px 24px !important;
}

footer {
  display: none !important;
}

.mono-num {
  font-family: var(--font-mono);
  font-variant-numeric: tabular-nums;
}

/* ==========================================================================
   HERO BANNER (DARK PINE + EMBEDDED EUROSAT SCENE + GRID)
   ========================================================================== */
.es-hero-banner {
  position: relative;
  display: flex;
  align-items: stretch;
  justify-content: space-between;
  min-height: 256px;
  border-radius: var(--radius-xl);
  background-color: #133A2C;
  overflow: hidden;
  margin-bottom: 18px;
  box-shadow: 0 10px 28px rgba(13, 38, 29, 0.14);
}

.es-hero-content {
  position: relative;
  z-index: 3;
  padding: 32px 0 32px 36px;
  display: flex;
  flex-direction: column;
  justify-content: center;
  gap: 11px;
  flex: 1 1 auto;
  min-width: 0;
}

.es-hero-eyebrow,
.es-hero-eyebrow span {
  display: inline-flex;
  align-items: center;
  gap: 8px;
  font-family: var(--font-mono) !important;
  font-size: 11.5px !important;
  font-weight: 600 !important;
  letter-spacing: 0.08em !important;
  color: #9ED0BA !important;
}

.es-hero-content h1 {
  margin: 0 !important;
  font-size: 27.5px !important;
  line-height: 1.22 !important;
  font-weight: 700 !important;
  letter-spacing: -0.02em !important;
  color: #FFFFFF !important;
}

.es-hero-content p {
  margin: 2px 0 0 0 !important;
  font-size: 13.5px !important;
  line-height: 1.5 !important;
  color: #BDDBD0 !important;
  max-width: 540px;
}

.es-hero-visual {
  position: relative;
  z-index: 1;
  display: flex;
  align-items: center;
  justify-content: flex-end;
  flex-shrink: 0;
  margin-left: -40px;
}

.es-hero-scene-img {
  height: 260px !important;
  width: auto !important;
  max-width: none !important;
  display: block;
  object-fit: cover !important;
  border-radius: 0 !important;
}

.es-hero-corner-tag {
  position: absolute;
  right: 18px;
  bottom: 16px;
  z-index: 4;
  display: inline-block;
  padding: 5px 11px;
  border-radius: 7px;
  background: rgba(14, 43, 34, 0.82);
  border: 1px solid rgba(158, 208, 186, 0.38);
  color: #E2F2EB !important;
  font-size: 11px;
  font-weight: 500;
  letter-spacing: 0.04em;
  white-space: nowrap;
  backdrop-filter: blur(4px);
}

/* ==========================================================================
   WHITE STRUCTURAL CARDS (01 / 02 / 03)
   ========================================================================== */
.es-white-card {
  background: var(--bg-surface) !important;
  border: 1px solid var(--border-card) !important;
  border-radius: var(--radius-xl) !important;
  padding: 22px !important;
  box-shadow: var(--card-shadow) !important;
  gap: 14px !important;
}

.es-white-card .block,
.es-white-card .form {
  border: none !important;
  box-shadow: none !important;
  background: transparent !important;
  padding: 0 !important;
}

.es-card-head {
  display: flex;
  align-items: flex-start;
  justify-content: space-between;
  gap: 12px;
  margin-bottom: 2px;
}

.es-card-head-left {
  display: flex;
  align-items: center;
  gap: 12px;
}

.es-step-num {
  width: 34px;
  height: 34px;
  border-radius: 9px;
  background: var(--accent-soft);
  color: var(--accent-primary);
  font-family: var(--font-mono);
  font-size: 13px;
  font-weight: 600;
  display: flex;
  align-items: center;
  justify-content: center;
  flex-shrink: 0;
}

.es-card-title {
  margin: 0;
  font-size: 17px;
  font-weight: 600;
  line-height: 1.25;
  color: var(--text-primary);
}

.es-card-sub {
  margin: 2px 0 0 0;
  font-size: 12.5px;
  color: var(--text-muted);
}

/* ==========================================================================
   CARD 01: DOTTED SAGE IMAGE BOX (STYLE ẢNH SỐ 3) & INLINE 10-CLASS LEGEND
   ========================================================================== */
.es-white-card .es-dropzone-wrap {
  border: 1.5px dashed #B5CABE !important;
  border-radius: var(--radius-lg) !important;
  background-color: #EFF5F1 !important;
  background-image: radial-gradient(#C2D4CA 1.1px, transparent 1.1px) !important;
  background-size: 12px 12px !important;
  padding: 14px !important;
  transition: border-color 160ms ease, background-color 160ms ease;
}

@media (hover: hover) and (pointer: fine) {
  .es-white-card .es-dropzone-wrap:hover {
    border-color: var(--accent-primary) !important;
  }
}

.es-dropzone-wrap .image-frame {
  display: flex !important;
  align-items: center !important;
  justify-content: center !important;
}

/* Đưa thẳng ảnh vuông sắc nét vào khung chấm giống hệt bố cục ảnh số 3 */
.es-dropzone-wrap .image-frame img {
  width: 148px !important;
  height: 148px !important;
  max-width: 148px !important;
  max-height: 148px !important;
  image-rendering: pixelated;
  border-radius: 10px !important;
  object-fit: contain !important;
  box-shadow: 0 6px 18px rgba(15, 29, 40, 0.14) !important;
}

/* Nút Tải ảnh lên phong cách tối giản giống mẫu ảnh 2 */
button.es-upload-btn,
.es-upload-btn button {
  display: inline-flex !important;
  align-items: center !important;
  justify-content: center !important;
  gap: 8px !important;
  width: 100% !important;
  background-color: #EAEFEA !important;
  color: #173830 !important;
  border: 1px solid #C8D6CD !important;
  border-radius: 10px !important;
  padding: 9px 16px !important;
  font-family: var(--font-sans) !important;
  font-size: 13.5px !important;
  font-weight: 600 !important;
  box-shadow: none !important;
  transition: transform 140ms var(--ease-out-strong), background-color 150ms ease, border-color 150ms ease !important;
}

button.es-upload-btn::before,
.es-upload-btn button::before {
  content: "";
  display: inline-block;
  width: 16px;
  height: 16px;
  flex-shrink: 0;
  background-repeat: no-repeat;
  background-position: center;
  background-size: contain;
  background-image: url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' width='16' height='16' viewBox='0 0 24 24' fill='none' stroke='%23173830' stroke-width='2.2' stroke-linecap='round' stroke-linejoin='round'%3E%3Cpath d='M21 15v4a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-4'/%3E%3Cpolyline points='17 8 12 3 7 8'/%3E%3Cline x1='12' y1='3' x2='12' y2='15'/%3E%3C/svg%3E");
}

@media (hover: hover) and (pointer: fine) {
  button.es-upload-btn:hover,
  .es-upload-btn button:hover {
    background-color: #E0EAE3 !important;
    border-color: var(--accent-primary) !important;
  }
}

button.es-upload-btn:active,
.es-upload-btn button:active {
  transform: scale(0.98) !important;
}

/* Chú giải 10 lớp mục đích sử dụng & lớp phủ mặt đất ngay bên dưới khung ảnh 01 */
.es-inline-legend-wrap {
  margin-top: 2px;
}

.es-inline-legend-heading {
  font-size: 13px;
  font-weight: 600;
  color: var(--text-secondary);
  margin: 0 0 9px 0;
}

.es-inline-legend-grid {
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  gap: 8px;
}

.es-inline-legend-card {
  display: flex;
  align-items: center;
  gap: 10px;
  padding: 7px 9px;
  border-radius: 10px;
  background: var(--bg-subtle);
  border: 1px solid var(--border-card);
  min-width: 0;
}

.es-inline-legend-thumb {
  width: 42px !important;
  height: 42px !important;
  min-width: 42px !important;
  min-height: 42px !important;
  border-radius: 7px;
  image-rendering: pixelated;
  border: 1px solid var(--border-control);
  object-fit: cover;
  flex-shrink: 0;
}

.es-inline-legend-text {
  min-width: 0;
  display: flex;
  flex-direction: column;
  gap: 2px;
}

.es-inline-legend-en {
  display: flex;
  align-items: center;
  gap: 6px;
  font-size: 12.5px;
  font-weight: 700;
  color: var(--text-primary);
  line-height: 1.2;
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
}

.es-inline-legend-vi {
  font-size: 11.5px;
  font-weight: 400;
  color: var(--text-muted);
  line-height: 1.25;
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
}

/* ==========================================================================
   CARD 02: SEGMENTED MODEL PICKER, DROPDOWN & PRIMARY CTA
   ========================================================================== */
.es-segmented,
.es-segmented > div {
  width: 100% !important;
  overflow: visible !important;
}

.es-segmented .wrap {
  display: grid !important;
  grid-template-columns: minmax(0, 1fr) minmax(0, 0.96fr) minmax(0, 1.28fr) !important;
  gap: 7px !important;
  width: 100% !important;
  box-sizing: border-box !important;
  overflow: visible !important;
  background: #E3EFEA !important;
  padding: 7px !important;
  border-radius: 13px !important;
  border: 1.5px solid #82AC9B !important;
  box-shadow: 0 3px 10px rgba(19, 58, 44, 0.08), inset 0 1px 0 rgba(255, 255, 255, 0.7) !important;
}

.es-segmented label {
  display: flex !important;
  align-items: center !important;
  justify-content: center !important;
  text-align: center !important;
  min-width: 0 !important;
  overflow: visible !important;
  margin: 0 !important;
  padding: 10px 8px !important;
  border-radius: 9px !important;
  border: 1.5px solid #C2D6CD !important;
  background: #FFFFFF !important;
  color: #16362C !important;
  font-weight: 600 !important;
  font-size: 12.5px !important;
  line-height: 1.25 !important;
  white-space: normal !important;
  box-shadow: 0 1px 2px rgba(15, 29, 40, 0.05) !important;
  cursor: pointer !important;
  transition: transform 140ms var(--ease-out-strong), background-color 160ms ease, color 160ms ease, border-color 160ms ease, box-shadow 160ms ease !important;
}

.es-segmented label span {
  color: inherit !important;
  font-weight: inherit !important;
  white-space: normal !important;
  overflow: visible !important;
  text-overflow: unset !important;
  line-height: 1.25 !important;
}

@media (hover: hover) and (pointer: fine) {
  .es-segmented label:hover {
    border-color: #164E43 !important;
    background: #F4FAF7 !important;
  }
}

.es-segmented label input[type="radio"] {
  display: none !important;
}

.es-segmented label.selected,
.es-segmented label:has(input:checked) {
  background: #133A2C !important;
  border-color: #0E2B20 !important;
  color: #FFFFFF !important;
  font-weight: 700 !important;
  box-shadow: 0 4px 12px rgba(19, 58, 44, 0.28) !important;
}

.es-segmented label.selected span,
.es-segmented label:has(input:checked) span {
  color: #FFFFFF !important;
  font-weight: 700 !important;
}

.es-segmented label:active {
  transform: scale(0.98) !important;
}

.es-variant-dd .wrap {
  border: 1px solid var(--border-control) !important;
  border-radius: 11px !important;
  background: var(--bg-subtle) !important;
  min-height: 44px !important;
}

.es-btn-primary {
  background: var(--accent-primary) !important;
  color: var(--p-white) !important;
  border: none !important;
  border-radius: 12px !important;
  padding: 12px 18px !important;
  font-size: 14.5px !important;
  font-weight: 600 !important;
  letter-spacing: -0.01em !important;
  box-shadow: 0 2px 6px rgba(22, 78, 67, 0.18) !important;
  transition: transform 140ms var(--ease-out-strong), background-color 160ms ease !important;
}

@media (hover: hover) and (pointer: fine) {
  .es-btn-primary:hover {
    background: var(--accent-primary-hover) !important;
  }
}

.es-btn-primary:active {
  transform: scale(0.98) !important;
  background: var(--accent-primary-active) !important;
}

.es-btn-secondary {
  background: var(--bg-subtle) !important;
  color: var(--text-secondary) !important;
  border: 1px solid var(--border-control) !important;
  border-radius: 12px !important;
  padding: 12px 16px !important;
  font-size: 13.5px !important;
  font-weight: 600 !important;
  transition: transform 140ms var(--ease-out-strong), background-color 160ms ease, border-color 160ms ease !important;
}

@media (hover: hover) and (pointer: fine) {
  .es-btn-secondary:hover {
    background: var(--accent-wash) !important;
    border-color: var(--accent-primary) !important;
    color: var(--accent-primary) !important;
  }
}

.es-btn-secondary:active {
  transform: scale(0.98) !important;
}

/* ==========================================================================
   RESULT PANEL (EMPTY / PREDICTION / TOP-5 BARS / EXPLANATION)
   ========================================================================== */
.es-result-box {
  border: 1px solid var(--border-card);
  border-radius: var(--radius-lg);
  background: var(--bg-subtle);
  padding: 18px 20px;
  min-height: 335px;
  display: flex;
  flex-direction: column;
  justify-content: space-between;
  opacity: 1;
  transform: scale(1);
  transition: opacity 180ms var(--ease-out-strong), transform 180ms var(--ease-out-strong);
}

@starting-style {
  .es-result-box {
    opacity: 0;
    transform: scale(0.985);
  }
}

.es-empty-state {
  min-height: 295px;
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  text-align: center;
  gap: 8px;
  color: var(--text-muted);
}

.es-empty-icon {
  width: 44px;
  height: 44px;
  border-radius: 12px;
  background: var(--accent-soft);
  color: var(--accent-primary);
  display: flex;
  align-items: center;
  justify-content: center;
  margin-bottom: 4px;
}

.es-pred-header {
  display: flex;
  align-items: flex-start;
  justify-content: space-between;
  gap: 14px;
  padding-bottom: 14px;
  border-bottom: 1px solid var(--border-card);
}

.es-pred-main {
  display: flex;
  align-items: center;
  gap: 12px;
}

.es-swatch-lg {
  width: 44px;
  height: 44px;
  border-radius: 11px;
  flex-shrink: 0;
  box-shadow: inset 0 0 0 1px rgba(15, 29, 40, 0.12);
}

.es-kicker {
  font-size: 11.5px;
  font-weight: 600;
  color: var(--text-muted);
  margin-bottom: 2px;
}

.es-pred-name {
  font-size: 21px;
  font-weight: 700;
  color: var(--text-primary);
  line-height: 1.2;
}

.es-pred-vi-sub {
  font-size: 12.5px;
  font-weight: 400;
  color: var(--text-muted);
  margin-top: 2px;
}

.es-conf-block {
  text-align: right;
  flex-shrink: 0;
}

.es-conf-value {
  font-family: var(--font-mono);
  font-variant-numeric: tabular-nums;
  font-size: 28px;
  font-weight: 700;
  line-height: 1.1;
  color: var(--text-primary);
}

.es-match-row {
  display: flex;
  align-items: center;
  gap: 8px;
  flex-wrap: wrap;
  margin: 11px 0;
}

.es-badge {
  display: inline-flex;
  align-items: center;
  gap: 6px;
  padding: 4px 10px;
  border-radius: 999px;
  font-size: 11.5px;
  font-weight: 600;
  white-space: nowrap;
  flex-shrink: 0;
}

.es-badge-ok {
  background: var(--status-ok-bg);
  color: var(--status-ok-fg);
}

.es-badge-err {
  background: var(--status-err-bg);
  color: var(--status-err-fg);
}

.es-badge-neutral {
  background: var(--p-slate-100);
  color: var(--text-secondary);
}

/* Top-5 Probability Rows */
.es-top5-title {
  display: flex;
  justify-content: space-between;
  align-items: center;
  font-size: 12px;
  font-weight: 600;
  color: var(--text-secondary);
  margin-bottom: 8px;
}

.es-top5-list {
  display: flex;
  flex-direction: column;
  gap: 8px;
}

.es-prob-row {
  display: grid;
  grid-template-columns: 185px 1fr 62px;
  align-items: center;
  gap: 10px;
  font-size: 12.5px;
}

.es-prob-label {
  display: flex;
  align-items: center;
  gap: 8px;
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
  color: var(--text-secondary);
  font-weight: 500;
}

.es-prob-row.is-top1 .es-prob-label {
  color: var(--text-primary);
  font-weight: 700;
}

.es-dot-sm {
  width: 8px;
  height: 8px;
  border-radius: 50%;
  flex-shrink: 0;
}

.es-bar-track {
  height: 9px;
  border-radius: 999px;
  background: var(--p-slate-200);
  overflow: hidden;
}

.es-bar-fill {
  height: 100%;
  border-radius: 999px;
  transition: width 240ms var(--ease-out-strong);
}

.es-prob-pct {
  text-align: right;
  font-family: var(--font-mono);
  font-variant-numeric: tabular-nums;
  font-size: 12.5px;
  font-weight: 600;
  color: var(--text-primary);
}

/* Collapsible Expand Button & Full K-Neighbors Grid */
.es-more-details {
  margin-top: 10px;
}

.es-more-btn {
  list-style: none;
  display: inline-flex;
  align-items: center;
  justify-content: center;
  gap: 6px;
  width: 100%;
  padding: 8px 12px;
  border-radius: 9px;
  background: var(--bg-surface);
  border: 1px solid var(--border-card);
  color: var(--text-secondary);
  font-size: 12px;
  font-weight: 600;
  cursor: pointer;
  user-select: none;
  transition: transform 140ms var(--ease-out-strong), background-color 150ms ease, border-color 150ms ease, color 150ms ease;
}

.es-more-btn::-webkit-details-marker {
  display: none;
}

@media (hover: hover) and (pointer: fine) {
  .es-more-btn:hover {
    background: var(--accent-wash);
    border-color: var(--accent-primary);
    color: var(--accent-primary);
  }
}

.es-more-btn:active {
  transform: scale(0.985);
}

.es-more-label-open {
  display: none;
}

.es-more-details[open] .es-more-label-closed {
  display: none;
}

.es-more-details[open] .es-more-label-open {
  display: inline;
}

.es-more-chevron {
  transition: transform 180ms var(--ease-out-strong);
  flex-shrink: 0;
}

.es-more-details[open] .es-more-chevron {
  transform: rotate(180deg);
}

.es-more-body {
  margin-top: 10px;
  padding-top: 10px;
  border-top: 1px dashed var(--border-control);
}

.es-knn-expanded-wrap {
  margin-top: 12px;
  padding-top: 11px;
  border-top: 1px dashed var(--border-control);
}

.es-knn-expanded-title {
  font-size: 12px;
  font-weight: 600;
  color: var(--text-secondary);
}

.es-evidence-head {
  display: flex;
  align-items: center;
  justify-content: space-between;
  flex-wrap: wrap;
  gap: 8px;
  margin-bottom: 9px;
}

.es-param-pills {
  display: inline-flex;
  align-items: center;
  flex-wrap: wrap;
  gap: 5px;
}

.es-param-chip {
  display: inline-block;
  padding: 2px 8px;
  border-radius: 6px;
  background: var(--bg-surface);
  border: 1px solid var(--border-card);
  font-size: 11px;
  color: var(--text-secondary);
  white-space: nowrap;
}

/* Random Forest 300-tree voting cards */
.es-rf-vote-grid {
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  gap: 7px;
}

.es-rf-vote-card {
  background: var(--bg-surface);
  border: 1px solid var(--border-card);
  border-radius: 8px;
  padding: 7px 10px;
  font-size: 12px;
}

.es-rf-vote-top {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 8px;
}

.es-rf-vote-count {
  font-size: 11.5px;
  font-weight: 600;
  color: var(--text-secondary);
  white-space: nowrap;
}

.es-sub-Note-row {
  margin-top: 9px;
  padding-top: 8px;
  border-top: 1px solid var(--border-card);
  display: flex;
  align-items: center;
  justify-content: space-between;
  flex-wrap: wrap;
  gap: 8px;
  font-size: 11.5px;
  color: var(--text-muted);
}

/* SVM Bipolar Hyperplane Margin Chart (- / 0 / +) */
.es-svm-list {
  display: flex;
  flex-direction: column;
  gap: 6px;
}

.es-svm-row {
  display: grid;
  grid-template-columns: 185px 1fr 56px;
  align-items: center;
  gap: 10px;
  font-size: 12px;
}

.es-svm-row.is-top1 .es-prob-label {
  color: var(--text-primary);
  font-weight: 700;
}

.es-bipolar-track {
  position: relative;
  height: 9px;
  border-radius: 999px;
  background: var(--p-slate-200);
  overflow: hidden;
}

.es-bipolar-zero {
  position: absolute;
  top: 0;
  bottom: 0;
  left: 50%;
  width: 1.5px;
  background: var(--p-slate-700);
  z-index: 2;
}

.es-bipolar-fill {
  position: absolute;
  top: 0;
  bottom: 0;
  border-radius: 999px;
}

.es-svm-score {
  text-align: right;
  font-size: 12px;
  font-weight: 600;
}

.es-svm-score.is-pos {
  color: var(--status-ok-fg);
}

.es-svm-score.is-neg {
  color: var(--text-muted);
}

.es-knn-grid-full {
  display: grid;
  grid-template-columns: repeat(3, minmax(0, 1fr));
  gap: 7px;
}

.es-knn-card {
  display: flex;
  align-items: center;
  gap: 8px;
  background: var(--bg-surface);
  border: 1px solid var(--border-card);
  border-radius: 8px;
  padding: 6px 8px;
  min-width: 0;
}

.es-knn-card img {
  width: 34px !important;
  height: 34px !important;
  min-width: 34px !important;
  border-radius: 5px;
  image-rendering: pixelated;
  border: 1px solid var(--border-card);
  flex-shrink: 0;
}

.es-knn-card-info {
  min-width: 0;
  display: flex;
  flex-direction: column;
  gap: 2px;
}

.es-knn-card-cls {
  font-size: 11.5px;
  font-weight: 600;
  color: var(--text-primary);
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
}

.es-knn-card-dist {
  font-size: 10.5px;
  color: var(--text-muted);
}

/* Explainability strip */
.es-explain-strip {
  margin-top: 12px;
  padding-top: 11px;
  border-top: 1px dashed var(--border-control);
  font-size: 12px;
  color: var(--text-secondary);
}

.es-result-footer {
  margin-top: 12px;
  padding-top: 10px;
  border-top: 1px solid var(--border-card);
  display: flex;
  align-items: center;
  justify-content: space-between;
  flex-wrap: wrap;
  gap: 8px;
  font-size: 11.5px;
  color: var(--text-muted);
}

/* ==========================================================================
   CARD 03: DYNAMIC VISUAL FEATURE EXTRACTION (1 / 2 / 3 BLOCKS)
   ========================================================================== */
.es-feat-grid {
  display: grid;
  gap: 16px;
  margin-top: 8px;
  align-items: stretch;
}

.es-feat-cols-1 {
  grid-template-columns: minmax(0, 1fr);
}

.es-feat-cols-2 {
  grid-template-columns: repeat(2, minmax(0, 1fr));
}

.es-feat-cols-3 {
  grid-template-columns: repeat(3, minmax(0, 1fr));
}

.es-feat-card {
  background: var(--bg-subtle);
  border: 1px solid var(--border-card);
  border-radius: var(--radius-lg);
  padding: 16px;
  display: flex;
  flex-direction: column;
  gap: 12px;
  min-width: 0;
}

@supports (grid-template-rows: subgrid) {
  @media (min-width: 1101px) {
    .es-feat-cols-2,
    .es-feat-cols-3 {
      grid-template-rows: auto auto auto;
    }
    .es-feat-cols-2 > .es-feat-card,
    .es-feat-cols-3 > .es-feat-card {
      display: grid;
      grid-row: 1 / span 3;
      grid-template-rows: subgrid;
      row-gap: 12px;
    }
  }
}

.es-feat-head {
  display: flex;
  align-items: flex-start;
  justify-content: space-between;
  gap: 8px;
  min-width: 0;
}

.es-feat-head > div {
  min-width: 0;
  width: 100%;
}

.es-feat-name {
  font-size: 14.5px;
  font-weight: 700;
  color: var(--text-primary);
  line-height: 1.25;
  margin: 0 !important;
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
}

.es-feat-sub {
  font-size: 11.5px;
  color: var(--text-muted);
  line-height: 1.35;
  margin: 2px 0 0 0 !important;
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
}

.es-feat-visuals {
  display: flex;
  align-items: flex-start;
  flex-wrap: nowrap;
  gap: 8px;
  min-height: 84px;
  min-width: 0;
}

.es-feat-desc {
  font-size: 11.5px;
  color: var(--text-secondary);
  line-height: 1.42;
  padding-top: 2px;
  margin: 0 !important;
  min-width: 0;
}

.es-feat-card svg {
  display: block;
  margin-top: auto;
}

.es-vis-tile {
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 4px;
  flex-shrink: 0;
  margin: 0 !important;
  padding: 0 !important;
}

.es-vis-tile img,
.prose .es-vis-tile img {
  display: block !important;
  margin: 0 !important;
  padding: 0 !important;
  width: 64px !important;
  height: 64px !important;
  min-width: 64px !important;
  min-height: 64px !important;
  max-width: 64px !important;
  max-height: 64px !important;
  aspect-ratio: 1 / 1;
  border-radius: 6px !important;
  border: 1px solid var(--border-card) !important;
  image-rendering: pixelated;
  background: var(--p-slate-900);
  object-fit: cover !important;
  flex-shrink: 0;
}

.es-vis-caption {
  font-size: 10.5px;
  line-height: 1.2;
  color: var(--text-muted);
  font-family: var(--font-mono);
  white-space: nowrap;
  margin: 0 !important;
}

.es-zscore-bar {
  margin-top: 14px;
  padding: 12px 16px;
  border-radius: var(--radius-md);
  background: var(--accent-wash);
  border: 1px solid #C5DFD9;
  display: flex;
  align-items: center;
  justify-content: space-between;
  flex-wrap: wrap;
  gap: 12px;
  font-size: 12.5px;
  color: var(--text-secondary);
}

/* ==========================================================================
   9-MODEL COMPARISON TABLE
   ========================================================================== */
.es-comp-table-wrap {
  overflow-x: auto;
  margin-top: 6px;
}

.es-comp-table {
  width: 100%;
  border-collapse: collapse;
  font-size: 13px;
}

.es-comp-table th {
  text-align: left;
  padding: 10px 12px;
  background: var(--bg-subtle);
  color: var(--text-secondary);
  font-weight: 600;
  font-size: 12px;
  border-bottom: 1px solid var(--border-control);
}

.es-comp-table td {
  padding: 10px 12px;
  border-bottom: 1px solid var(--border-card);
  color: var(--text-primary);
  vertical-align: middle;
}

.es-comp-table tr.is-selected-row {
  background: var(--accent-wash);
}

/* ==========================================================================
   RESPONSIVE & REDUCED MOTION
   ========================================================================== */
@media (max-width: 1100px) {
  .es-hero-banner {
    flex-direction: column;
  }
  .es-hero-content {
    padding: 28px 28px 12px 28px;
  }
  .es-hero-visual {
    margin-left: 0;
    justify-content: center;
  }
  .es-feat-cols-2,
  .es-feat-cols-3 {
    grid-template-columns: 1fr;
  }
}

@media (max-width: 640px) {
  .es-hero-content h1 {
    font-size: 24px;
  }
  .es-hero-grid-col {
    display: none;
  }
  .es-inline-legend-grid {
    grid-template-columns: 1fr;
  }
  .es-prob-row {
    grid-template-columns: 145px 1fr 54px;
  }
}

@media (prefers-reduced-motion: reduce) {
  *,
  *::before,
  *::after {
    transition-duration: 0.01ms !important;
    animation-duration: 0.01ms !important;
  }
}
"""
