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
.main_Header > span > h1 {
  color: var(--text-light);
  text-align: center;
  margin: 0 auto;
  display: block;
  overflow: hidden;
}

.sub_Header > span > h3,
.sub_Header > span > h2,
.sub_Header > span > h4 {
  color: var(--text-light);
  font-size: 0.8rem;
  font-weight: 400;
  text-align: center;
  margin: 0 auto;
  padding: 5px;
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
.header_lang_col,
.top_lang_bar {
    overflow: visible !important;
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

gradio-app {
    background-image: url("https://objectstorage.ap-tokyo-1.oraclecloud.com/n/sehubjapacprod/b/km_newsletter/o/tmp%2Fmain_bg.png") !important;
    background-size: 100vw 100vh !important;
}
"""
