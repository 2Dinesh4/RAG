custom_css = """
@font-face {
  font-family: 'Noto Sans JP';
  src: url('fonts/NotoSansJP-Regular.otf') format('opentype');
  font-weight: 400;
  font-style: normal;
}

@font-face {
  font-family: 'Noto Sans SC';
  src: url('fonts/NotoSansSC-Regular.otf') format('opentype');
  font-weight: 400;
  font-style: normal;
}

@font-face {
  font-family: 'Noto Sans TC';
  src: url('fonts/NotoSansSC-Regular.otf') format('opentype');
  font-weight: 400;
  font-style: normal;
}

@font-face {
  font-family: 'Noto Sans HK';
  src: url('fonts/NotoSansHK-Regular.otf') format('opentype');
  font-weight: 400;
  font-style: normal;
}

@font-face {
  font-family: 'Roboto';
  src: url('fonts/Roboto-Regular.ttf') format('truetype');
  font-weight: 400;
  font-style: normal;
}

:root {
  --global-font-family: 
    "Noto Sans JP", 
    "Noto Sans SC", 
    "Noto Sans TC", 
    "Noto Sans HK", 
    "Roboto", 
    Arial, 
    sans-serif;
    --primary-color: #196fb4;
    --secondary-color: #f38141;
    --color-accent: #2563eb;
    --checkbox-background-color-selected: #2563eb;
    --checkbox-border-color-selected: #2563eb;
    --checkbox-border-color-focus: #2563eb;
    --text-light: #fff;
    --shadow-sm: 0 2px 5px -1px rgba(50, 50, 93, 0.25), 0 1px 3px -1px rgba(0, 0, 0, 0.3);
}

/* ======= Base Styles ======= */
html,
body,
div,
table,
tr,
td,
p,
strong,
button {
  font-family: var(--global-font-family) !important;
}

input,
textarea {
  border-radius: 3px;
}

/* ======= Component Styles ======= */
.app {
  background: #c4c4c440;
}

/* Header Styles */
.main_Header > span > h1,
.main_Header h1 {
  color: #0f172a !important;
  text-align: center;
  margin: 0 auto;
  display: block;
  overflow: hidden;
}

.sub_Header > span > h3,
.sub_Header > span > h2,
.sub_Header > span > h4,
.sub_Header h2,
.sub_Header h3,
.sub_Header h4 {
  color: #334155 !important;
  font-size: 0.8rem;
  font-weight: 400;
  text-align: center;
  margin: 0 auto;
  padding: 5px;
}

.dark .main_Header > span > h1,
.dark .main_Header h1 {
  color: var(--text-light) !important;
}

.dark .sub_Header > span > h3,
.dark .sub_Header > span > h2,
.dark .sub_Header > span > h4,
.dark .sub_Header h2,
.dark .sub_Header h3,
.dark .sub_Header h4 {
  color: var(--text-light) !important;
}

/* Tab Styles */
.tabs {
  background: var(--text-light);
  border-radius: 3px 3px 3px 3px !important;
  box-shadow: var(--shadow-sm);
  gap: unset;
}

.tab-wrapper {
  padding-bottom: 0;
}

.tab-container {
  button[role="tab"] {
    color: #606060;
    font-weight: 500;
    background: var(--text-light);
    padding: 10px 20px;
    border-top: 1px solid #e7e7ea;
    border-right: 4px solid #485C69;
    border-color: #485C69;
    min-width: 150px;

    &.selected {
      color: var(--text-light);
      background: var(--primary-color);
      border-bottom: none;
    }
    
    &.selected:after {
      height: 0;
    }

    &:last-child {
      border-right: 4px solid #485C69;
      border-top-right-radius: 3px;
    }

    &:first-child {
      border-top-left-radius: 3px;
    }
  }
}

/* Table Styles */
#event_tbl {
  .table-wrap {
    border-radius: 3px;
  }

  thead > tr > th {
    background: #bfd1e0;
    min-width: 90px;

    &:first-child { border-radius: 3px 0 0 0; }
    &:last-child { border-radius: 0 3px 0 0; }
  }

  .cell-wrap span {
    font-size: 0.8rem;
  }
}

/* Button Styles */
button.primary{
    border: none;
    background: linear-gradient(to right bottom, rgb(255, 198, 121), rgb(243, 129, 65));
    color: rgb(255, 255, 255);
    box-shadow: rgba(0, 0, 0, 0.12) 2px 2px 2px;
    border-radius: 3px;
}

/* Form Elements */
.container {
  input:focus,
  textarea:focus,
  .wrap .wrap-inner:focus {
    border-color: rgb(249 169 125 / 87%) !important;
    border-radius: 3px;
    box-shadow: 
      rgb(255 246 228 / 63%) 0 0 0 3px,
      rgb(255 248 236 / 12%) 0 2px 4px 0 inset !important;
  }
}

input[type=range] {
    -webkit-appearance: none;
    appearance: none;
    width: 100%;
    accent-color: var(--slider-color);
    height: 4px;
    background: var(--neutral-200);
    border-radius: 5px;
    background-image: var(--checkbox-border-color-selected);
    background-size: 0% 100%;
    background-repeat: no-repeat;
}

/* Responsive Styles */
@media (min-width: 1280px) {
  .app.gradio-container:not(.fill_width) {
    max-width: 1400px;
  }
}

/* Accessibility */
footer { display: none !important; }
.sort-button { display: none !important; }

/* Language Switcher & Help Icon */
.header_top_row {
    display: flex !important;
    align-items: center !important;
    background: transparent !important;
    border: none !important;
    box-shadow: none !important;
    margin-bottom: 0 !important;
}

.header_spacer_col,
.header_title_col,
.header_lang_col {
    background: transparent !important;
    border: none !important;
    box-shadow: none !important;
    padding: 0 !important;
}

.top_lang_bar {
    display: flex !important;
    justify-content: flex-end !important;
    align-items: center !important;
    flex-wrap: nowrap !important;
    gap: 6px !important;
    margin: 0 !important;
    background: transparent !important;
    border: none !important;
    box-shadow: none !important;
}

.top_lang_bar > * {
    flex: 0 0 auto !important;
    width: auto !important;
    min-width: unset !important;
}

.lang_btn {
    min-width: 84px !important;
    width: auto !important;
    height: 32px !important;
    padding: 0 12px !important;
    font-size: 0.85rem !important;
    border-radius: 16px !important;
}

button.lang_btn.lang_btn_active,
button.lang_btn.primary {
    border: none !important;
    background: linear-gradient(to right bottom, rgb(255, 198, 121), rgb(243, 129, 65)) !important;
    color: rgb(255, 255, 255) !important;
    box-shadow: rgba(0, 0, 0, 0.12) 2px 2px 2px !important;
}

button.lang_btn.secondary:not(.lang_btn_active) {
    background: var(--button-secondary-background-fill) !important;
    color: var(--button-secondary-text-color) !important;
    border: 1px solid var(--button-secondary-border-color) !important;
}

.header_top_row,
.header_top_row > *,
.header_spacer_col,
.header_title_col,
.header_title_col > *,
.header_lang_col,
.header_lang_col > *,
.top_lang_bar,
.top_lang_bar > *,
.main_Header,
.main_Header > *,
.sub_Header,
.sub_Header > * {
    overflow: visible !important;
    max-height: none !important;
}

.header_lang_col {
    min-width: max-content !important;
}

.help_circle_btn {
    position: relative !important;
    overflow: visible !important;
    min-width: 32px !important;
    max-width: 32px !important;
    width: 32px !important;
    height: 32px !important;
    padding: 0 !important;
    border-radius: 50% !important;
    font-weight: 700 !important;
    font-size: 0.9rem !important;
    line-height: 1 !important;
}

button.help_circle_btn::after {
    content: "Help";
    position: absolute;
    top: calc(100% + 6px);
    right: 0;
    padding: 4px 8px;
    border-radius: 6px;
    background: rgba(15, 23, 42, 0.92);
    border: 1px solid rgba(255, 255, 255, 0.2);
    color: #f8fafc;
    font-size: 0.75rem;
    font-weight: 500;
    line-height: 1.2;
    white-space: nowrap;
    pointer-events: none;
    z-index: 9999;
    box-shadow: 0 2px 6px rgba(0, 0, 0, 0.25);
    opacity: 0;
    visibility: hidden;
    transition: opacity 0.15s ease 0s, visibility 0s linear 0s;
}

button.help_circle_btn:hover::after,
button.help_circle_btn:focus-visible::after {
    opacity: 1;
    visibility: visible;
    transition: opacity 0.15s ease 2s, visibility 0s linear 2s;
}

.lang_help_box {
    max-width: 440px;
    margin-left: auto !important;
    margin-bottom: 6px !important;
    padding: 10px 14px !important;
    border-radius: 8px !important;
    background: rgba(15, 23, 42, 0.9) !important;
    border: 1px solid rgba(255, 255, 255, 0.22) !important;
    color: #f8fafc !important;
    font-size: 0.85rem !important;
}

.lang_help_box p,
.lang_help_box strong,
.lang_help_box li {
    color: #f8fafc !important;
}

.gradio-container,
.gradio-container .main,
.gradio-container .wrap,
.gradio-container .contain {
    transform: none !important;
    filter: none !important;
}

.user_guide_modal {
    position: fixed !important;
    inset: 0 !important;
    z-index: 10000 !important;
    width: 100vw !important;
    height: 100vh !important;
    max-width: none !important;
    overflow-y: auto !important;
    background: rgba(226, 232, 240, 0.88) !important;
    backdrop-filter: blur(8px) !important;
    padding: 24px 16px 48px !important;
    margin: 0 !important;
    box-sizing: border-box !important;
}

.user_guide_modal.hidden {
    display: none !important;
}

.user_guide_card {
    max-width: 960px !important;
    width: 100% !important;
    margin: 0 auto !important;
    background: #ffffff !important;
    border: 1px solid #cbd5e1 !important;
    border-radius: 14px !important;
    box-shadow: 0 20px 50px rgba(15, 23, 42, 0.16) !important;
    padding: 0 !important;
    gap: 0 !important;
}

.user_guide_topbar {
    position: sticky !important;
    top: -24px !important;
    z-index: 20 !important;
    display: flex !important;
    align-items: center !important;
    justify-content: space-between !important;
    flex-wrap: wrap !important;
    gap: 12px !important;
    padding: 14px 24px !important;
    background: rgba(255, 255, 255, 0.97) !important;
    border-bottom: 1px solid #e2e8f0 !important;
    border-radius: 14px 14px 0 0 !important;
    margin: 0 !important;
    overflow: visible !important;
}

.user_guide_topbar > *,
.user_guide_title_col,
.user_guide_actions_col,
.user_guide_title,
.user_guide_title > *,
.user_guide_actions,
.user_guide_actions > * {
    overflow: visible !important;
    max-height: none !important;
}

.user_guide_title_col {
    flex: 1 1 auto !important;
    min-width: 0 !important;
    background: transparent !important;
    border: none !important;
    box-shadow: none !important;
    padding: 0 !important;
}

.user_guide_actions_col {
    flex: 0 0 auto !important;
    width: auto !important;
    min-width: max-content !important;
    background: transparent !important;
    border: none !important;
    box-shadow: none !important;
    padding: 0 !important;
}

.user_guide_title h1 {
    color: #0f172a !important;
    font-size: 1.35rem !important;
    font-weight: 700 !important;
    margin: 0 !important;
    line-height: 1.3 !important;
}

.user_guide_actions {
    display: flex !important;
    justify-content: flex-end !important;
    align-items: center !important;
    flex-wrap: nowrap !important;
    gap: 8px !important;
    margin: 0 !important;
    background: transparent !important;
    border: none !important;
    box-shadow: none !important;
}

.user_guide_actions > * {
    flex: 0 0 auto !important;
    width: auto !important;
    min-width: unset !important;
}

button.guide_close_btn {
    height: 32px !important;
    padding: 0 14px !important;
    font-size: 0.85rem !important;
    font-weight: 600 !important;
    border-radius: 16px !important;
    border: none !important;
    background: linear-gradient(to right bottom, #2563eb, #196fb4) !important;
    color: #ffffff !important;
    box-shadow: 0 2px 6px rgba(0, 0, 0, 0.2) !important;
}

button.guide_close_btn:hover {
    filter: brightness(1.08) !important;
}

.user_guide_body {
    padding: 24px 32px 16px !important;
    background: transparent !important;
    border: none !important;
    color: #1e293b !important;
    line-height: 1.7 !important;
}

.user_guide_body h2 {
    color: #196fb4 !important;
    font-size: 1.35rem !important;
    font-weight: 700 !important;
    margin: 28px 0 12px !important;
    padding-bottom: 6px !important;
    border-bottom: 1px solid #cbd5e1 !important;
}

.user_guide_body h2:first-child {
    margin-top: 4px !important;
}

.user_guide_body h3 {
    color: #0f172a !important;
    font-size: 1.1rem !important;
    font-weight: 600 !important;
    margin: 20px 0 8px !important;
}

.user_guide_body h4 {
    color: #c2410c !important;
    font-size: 1.0rem !important;
    font-weight: 600 !important;
    margin: 16px 0 6px !important;
}

.user_guide_body p,
.user_guide_body li,
.user_guide_body em {
    color: #334155 !important;
}

.user_guide_body strong {
    color: #0f172a !important;
}

.user_guide_body blockquote {
    margin: 12px 0 !important;
    padding: 10px 14px !important;
    border-left: 4px solid #f38141 !important;
    background: #fff7ed !important;
    border-radius: 0 8px 8px 0 !important;
}

.user_guide_body code {
    background: #f1f5f9 !important;
    color: #196fb4 !important;
    padding: 2px 6px !important;
    border-radius: 4px !important;
    border: 1px solid #cbd5e1 !important;
    font-size: 0.88em !important;
}

.user_guide_body hr {
    border: none !important;
    border-top: 1px solid #e2e8f0 !important;
    margin: 22px 0 !important;
}

.user_guide_body table {
    width: 100% !important;
    border-collapse: collapse !important;
    margin: 12px 0 18px !important;
    font-size: 0.92rem !important;
    background: #ffffff !important;
    border: 1px solid #cbd5e1 !important;
    border-radius: 8px !important;
    overflow: hidden !important;
}

.user_guide_body th {
    background: #bfd1e0 !important;
    color: #0f172a !important;
    font-weight: 600 !important;
    text-align: left !important;
    padding: 10px 12px !important;
    border-bottom: 1px solid #94a3b8 !important;
}

.user_guide_body td {
    color: #1e293b !important;
    padding: 9px 12px !important;
    border-bottom: 1px solid #e2e8f0 !important;
    vertical-align: top !important;
}

.user_guide_body tr:nth-child(even) td {
    background: #f8fafc !important;
}

.user_guide_footer {
    display: flex !important;
    justify-content: flex-end !important;
    padding: 14px 32px 24px !important;
    border-top: 1px solid #e2e8f0 !important;
    margin: 0 !important;
    background: transparent !important;
}

/* Dark theme overrides for User Guide modal */
.dark .user_guide_modal {
    background: rgba(10, 15, 28, 0.92) !important;
}

.dark .user_guide_card {
    background: #0f172a !important;
    border: 1px solid rgba(148, 163, 184, 0.28) !important;
    box-shadow: 0 24px 64px rgba(0, 0, 0, 0.6) !important;
}

.dark .user_guide_topbar {
    background: rgba(15, 23, 42, 0.97) !important;
    border-bottom: 1px solid rgba(148, 163, 184, 0.25) !important;
}

.dark .user_guide_title h1 {
    color: #f8fafc !important;
}

.dark .user_guide_body {
    color: #e2e8f0 !important;
}

.dark .user_guide_body h2 {
    color: #93c5fd !important;
    border-bottom: 1px solid rgba(148, 163, 184, 0.25) !important;
}

.dark .user_guide_body h3 {
    color: #f8fafc !important;
}

.dark .user_guide_body h4 {
    color: #fdba74 !important;
}

.dark .user_guide_body p,
.dark .user_guide_body li,
.dark .user_guide_body em {
    color: #e2e8f0 !important;
}

.dark .user_guide_body strong {
    color: #ffffff !important;
}

.dark .user_guide_body blockquote {
    border-left: 4px solid #f38141 !important;
    background: rgba(30, 41, 59, 0.85) !important;
}

.dark .user_guide_body code {
    background: rgba(30, 41, 59, 0.95) !important;
    color: #93c5fd !important;
    border: 1px solid rgba(148, 163, 184, 0.22) !important;
}

.dark .user_guide_body hr {
    border-top: 1px solid rgba(148, 163, 184, 0.22) !important;
}

.dark .user_guide_body table {
    background: rgba(15, 23, 42, 0.7) !important;
    border: 1px solid rgba(148, 163, 184, 0.25) !important;
}

.dark .user_guide_body th {
    background: #1e293b !important;
    color: #f8fafc !important;
    border-bottom: 1px solid rgba(148, 163, 184, 0.3) !important;
}

.dark .user_guide_body td {
    color: #e2e8f0 !important;
    border-bottom: 1px solid rgba(148, 163, 184, 0.16) !important;
}

.dark .user_guide_body tr:nth-child(even) td {
    background: rgba(30, 41, 59, 0.38) !important;
}

.dark .user_guide_footer {
    border-top: 1px solid rgba(148, 163, 184, 0.2) !important;
}

gradio-app {
    background-image: url("https://objectstorage.ap-tokyo-1.oraclecloud.com/n/sehubjapacprod/b/km_newsletter/o/tmp%2Fmain_bg.png") !important;
    background-size: 100vw 100vh !important;
}
"""
