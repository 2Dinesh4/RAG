"""
Bilingual (English / Japanese) UI translation utilities.
"""

from typing import Any, Dict, List, Tuple

SUPPORTED_LANGUAGES = ("en", "ja")
DEFAULT_LANGUAGE = "en"


def normalize_lang(lang: str | None) -> str:
    if lang in SUPPORTED_LANGUAGES:
        return lang
    return DEFAULT_LANGUAGE


TRANSLATIONS: Dict[str, Dict[str, str]] = {
    "en": {
        # Header & Footer
        "app_title": "# RAG Accuracy Enhancer",
        "app_subtitle": "### LLM & RAG Accuracy Evaluation Tool",
        "footer_disclaimer": "### This software is for verification and evaluation purposes only. Please note that it does not include basic features for daily production use.",
        "lang_en_btn": "English",
        "lang_ja_btn": "日本語",

        # Top-level & nested tabs
        "tab_setting": "Environment Settings",
        "tab_create_oci_cred": "OCI GenAI Settings*",
        "tab_adb": "Autonomous Database",
        "tab_create_table": "Create Tables*",
        "tab_create_openai_cred": "OpenAI-Compatible Settings (Optional)",
        "tab_create_langfuse_cred": "Langfuse Settings (Optional)",
        "tab_llm_evaluation": "LLM Evaluation",
        "tab_chat_with_llm": "Chat with LLM",
        "tab_rag_evaluation": "RAG Evaluation",
        "tab_convert_document": "Step-0. Preprocessing",
        "tab_load_document": "Step-1. Load",
        "tab_split_document": "Step-2. Split, Vectorize & Save",
        "tab_delete_document": "Step-3. Delete (Optional)",
        "tab_chat_document": "Step-4. Chat with Documents",
        "tab_download_eval_result": "Step-5. Download Evaluation Report",

        # Common UI labels / buttons
        "used_sql": "Executed SQL",
        "generated_sql": "Generated SQL",
        "clear": "Clear",
        "configure_reconfigure": "Configure / Reconfigure",
        "create_recreate": "Create / Recreate",
        "test": "Test",
        "send": "Send",
        "save": "Save",
        "update": "Update",
        "delete": "Delete",
        "download": "Download",
        "reset_to_default": "Reset to Default",
        "all": "All",
        "documents_required": "Documents*",
        "server_directory_required": "Server Directory*",
        "system_message": "System Message",
        "system_message_required": "System Message*",
        "user_message_required": "User Message*",
        "llm_models": "LLM Models",
        "llm_models_required": "LLM Models*",
        "embedding_model_required": "Embedding Model*",
        "rerank_model_required": "Rerank Model*",
        "vision_answer": "Vision Answer",
        "human_eval": "Human Evaluation",
        "llm_eval": "LLM Evaluation",
        "llm_eval_result": "LLM Evaluation Result",
        "human_eval_placeholder": "Please feel free to write your specific feedback or comments.",
        "grok_messages": "OCI XAI Grok-4.3 Messages",
        "command_a_messages": "OCI Command-A Messages",
        "llama_scout_messages": "OCI Llama 4 Scout 17b Messages",
        "openai_compatible_messages_suffix": "Messages",

        # Environment Settings -> OCI GenAI
        "oci_test_accordion": "Test OCI GenAI",
        "oci_test_text_label": "Text",
        "oci_test_text_default": "Hello",
        "oci_test_vector_label": "Vector",
        "create_table_done_info": "Table creation completed",

        # Environment Settings -> OpenAI-Compatible / Langfuse
        "project_optional": "Project (Optional)",

        # Environment Settings -> Autonomous Database (adb_util)
        "adb_fetch_btn": "Fetch ADB Info",
        "adb_df_label_zero": "ADB Info (Count: 0)",
        "adb_df_label_count": "ADB Info (Count: {count})",
        "adb_col_display_name": "Display Name",
        "adb_col_state": "State",
        "adb_col_ocid": "OCID",
        "adb_start_btn": "Start",
        "adb_stop_btn": "Stop",
        "adb_ocid_missing": "ADB_OCID is not configured",
        "adb_fetching": "Fetching ADB info...",
        "adb_wallet_missing": "\nWallet files not found. Downloading...",
        "adb_wallet_downloaded": "\nWallet files downloaded",
        "adb_wallet_failed": "Failed to download wallet files",
        "adb_wallet_exists": "\nWallet files already exist",
        "adb_fetch_complete": "Fetch completed{wallet_status}",
        "adb_error_prefix": "Error: {error}",
        "adb_selected_status": "Selected: {name} / State: {state}",
        "adb_select_row_prompt": "Click a row to select an ADB",
        "adb_not_selected": "No ADB is selected",
        "adb_start_requesting": "Requesting start...",
        "adb_start_sent": "Start request sent. Please fetch ADB info again in a few minutes.",
        "adb_start_error": "Start error: {error}",
        "adb_stop_requesting": "Requesting stop...",
        "adb_stop_sent": "Stop request sent. Please fetch ADB info again in a few minutes.",
        "adb_stop_error": "Stop error: {error}",

        # Chat with LLM
        "chat_image_accordion": "Image File (Optional) - Applies only when using OCI XAI Grok-4.3, OCI Llama-4-Scout, or OpenAI-Compatible models.",

        # Step-0. Preprocessing
        "source_file_required": "Source File*",
        "source_file_utf8_required": "Source File* (If a read error occurs, please use UTF-8 encoding.)",
        "convert_pdf_to_md_btn": "Convert PDF to Markdown",
        "structured_settings": "Structured Settings",
        "conversion_mode": "Conversion Mode",
        "excel_mode_auto": "Auto Detect",
        "excel_mode_table": "Table Format",
        "excel_mode_procedure": "Procedure Format",
        "excluded_sheets": "Excluded Sheets",
        "excluded_sheets_info": "Comma-separated. Do not register question or model-answer sheets into RAG.",
        "include_hidden_sheets": "Include hidden sheets",
        "max_block_chars": "Max Evidence Block Characters",
        "convert_excel_to_text_btn": "Convert Excel to Text",
        "convert_word_to_text_btn": "Convert Word to Text",
        "tag_settings": "Tag Settings",
        "prefix_tag_label": "Prefix Tags",
        "prefix_tag_info": "Specify tags to be prepended before the content.",
        "main_tag_label": "Main Tag*",
        "main_tag_info": "Specify the tag name that encloses the main content. Required.",
        "merge_label": "Merge",
        "merge_info": "Merge multiple tags during processing. Use this to combine elements with the same tag name.",
        "global_tag_label": "Global Tags",
        "global_tag_info": "Comma-separated tag names to search within the same parent element as the main tag, extracting their text content and attributes.",
        "fixed_tag_label": "Fixed Tags",
        "fixed_tag_info": "Specify fixed tag key=value pairs to include during conversion.",
        "replace_tag_label": "Replace Tags",
        "replace_tag_info": "Specify mappings to replace existing tag names with new tag names.",
        "suffix_tag_label": "Suffix Tags",
        "suffix_tag_info": "Specify tags to be appended after the content.",
        "convert_xml_to_text_btn": "Convert XML to Text",
        "convert_json_to_text_btn": "Convert JSON to Text",

        # Step-1. Load
        "page_count": "Page Count",
        "content_preview": "Content (Preview)",
        "load_file_required": "File* (If a read error occurs with .txt or .md files, please use UTF-8 encoding.)",
        "metadata_optional": "Metadata (Optional)",
        "metadata_optional_info": "Enter in the format key1=value1,key2=value2,... Symbols such as \" and ' are not supported.",
        "load_btn": "Load",

        # Step-2. Split, Vectorize & Save
        "chunks_settings_accordion": "CHUNKS Settings* (If <FIXED_DELIMITER> is present in the document, chunks are split by <FIXED_DELIMITER> and Max/Overlap settings are ignored.)",
        "chunks_language_info": "Default value: JAPANESE. Specify the input text language. This is especially important if the text contains language-specific punctuation or abbreviations. Accepts NLS language names or abbreviations supported by the Oracle Database Globalization Support Guide.",
        "chunks_by_info": "Default value: BY WORDS. Specify whether to split by characters, words, or vocabulary tokens. BY CHARACTERS: Split by character count. BY WORDS: Split by word count (whitespace-delimited words; for Japanese, Chinese, Thai, etc., each native character is treated as a word/unigram). BY VOCABULARY: Split by vocabulary token count (vocabularies can be registered via CREATE_VOCABULARY).",
        "chunks_split_by_info": "Default value: RECURSIVELY. Specify how to split when text reaches the max size to define clean chunk boundaries. NONE: Split at exact MAX count. NEWLINE: Split at line breaks beyond MAX. BLANKLINE: Split at blank lines (double newlines) beyond MAX. SPACE: Split at spaces beyond MAX. RECURSIVELY: Try BLANKLINE, NEWLINE, SPACE, NONE in order. SENTENCE: Split at sentence punctuation (only with BY WORDS / BY VOCABULARY). CUSTOM: Split using up to 16 custom delimiters (max 10 chars each).",
        "chunks_custom_label": "CUSTOM SPLIT CHARACTERS (Enabled only when SPLIT [BY] = CUSTOM)",
        "chunks_custom_info": "Comma-separated list of up to 16 custom delimiters (max 10 chars each). Only escape sequences \\t, \\n, and \\r are supported. Example: '<html>','</html>'",
        "chunks_normalize_info": "Default value: ALL. Automatically pre/post-process text to produce high-quality chunks. NONE: No normalization. ALL: Normalize multibyte punctuation to single-byte. OPTIONS: PUNCTUATION (smart quotes/hyphens/multibyte punctuation), WHITESPACE (minimize extra spaces/newlines/tabs), WIDECHAR (normalize full-width digits/letters to single-byte).",
        "chunks_normalize_options_label": "NORMALIZE OPTIONS (Enabled and required only when NORMALIZE = OPTIONS)",
        "chunks_normalize_options_info": "Select normalization options for higher-quality chunks: PUNCTUATION (smart quotes, hyphens, multibyte punctuation), WHITESPACE (collapse redundant whitespace/newlines/tabs), WIDECHAR (normalize full-width digits and Latin characters to single-byte).",
        "split_btn": "Split",
        "embed_save_btn": "Vectorize & Save (May take time for large data)",
        "chunks_count": "Chunk Count",
        "chunks_result": "Chunk Results",
        "chunks_detail": "Chunk Details",

        # Step-4. Chat with Documents
        "top_k_label": "Similarity Search Top-K*",
        "top_k_info": "Default value: 20. Extract only the top K results ordered by lowest vector distance (= highest similarity).",
        "threshold_label": "Similarity Search Threshold*",
        "threshold_info": "Default value: 0.70. Extract only results with similarity distance less than or equal to the threshold.",
        "rerank_top_k_label": "Rerank Top-K*",
        "rerank_top_k_info": "Default value: 5. Extract only the top K results ordered by highest Rerank Score.",
        "rerank_threshold_label": "Rerank Score Threshold*",
        "rerank_threshold_info": "Default value: 0.4. Extract only results with Rerank Score greater than or equal to the threshold.",
        "advanced_settings": "Advanced Settings",
        "answer_by_one_label": "Answer Using Highest-Ranked Document Only",
        "answer_by_one_info": "Ignore all other documents and answer using only the single highest-ranked document.",
        "partition_by_k_info": "Default value: 0. Number of documents targeted by similarity search. 0: All. 1: 1 doc. 2: 2 docs. ... n: n docs.",
        "extend_first_k_info": "Default value: 0. Excluded from DISTANCE calculation. Number of leading chunks to prepend per matched document. 0: None. 1: First 1. 2: First 2. ... n: First n.",
        "extend_around_k_info": "Default value: 0. Excluded from DISTANCE calculation. Number of surrounding chunks to expand around each matched chunk. 0: None. 2: 1 before & 1 after. 4: 2 before & 2 after. ... n: n/2 before & n/2 after.",
        "text_search_label": "Text Search",
        "text_search_info": "Text search is limited to the original query; expanded queries are ignored.",
        "text_search_k_label": "Text Search Limit-K",
        "text_search_k_info": "Default value: 6. Maximum number of words used for text search.",
        "rag_prompt_accordion": "RAG Prompt Settings",
        "rag_prompt_label": "RAG Prompt Template",
        "rag_prompt_info": "Prompt template used for RAG. {{context}} and {{query_text}} are replaced at runtime.",
        "include_citation_label": "Include Citations in Answer",
        "include_citation_info": "Include citations in the answer and output only the contexts actually used.",
        "include_current_time_label": "Include Current Time in Prompt",
        "include_current_time_info": "Include the current timestamp in the prompt when generating the answer.",
        "use_image_label": "Vision Answer",
        "use_image_info": "Analyze retrieved image data with a dedicated Vision model for more accurate answers. When enabled, Highest-Ranked-One, Extend-First-K, Extend-Around-K, Include Citations, Include Current Time, and LLM Evaluation settings are ignored.",
        "image_limit_k_label": "Image Limit-K",
        "image_limit_k_info": "Maximum number of images used in Vision Answer (1-10)",
        "image_proc_label": "Image Processing Mode",
        "image_proc_info": "Default: One by one. One by one: Analyze each image individually. All images together: Send all images at once. Per file: Batch images per source file. Per file + first/last: Include the first and last image of each file. Per file + first/last/adjacent: Also include images before and after retrieved images. (If images exceed 10 or total size is too large, reduce Image Limit-K or change the mode.)",
        "image_proc_choice_one": "One by one",
        "image_proc_choice_all": "All images together",
        "image_proc_choice_file": "Per file",
        "image_proc_choice_file_fl": "Per file + first/last",
        "image_proc_choice_file_fla": "Per file + first/last/adjacent",
        "image_prompt_accordion": "Vision Answer Prompt Settings",
        "image_prompt_label": "Vision Prompt Template",
        "image_prompt_info": "Prompt template used for Vision processing. {{query_text}} is replaced at runtime.",
        "metadata_label": "Metadata",
        "metadata_info": "Enter in the format key1=value1,key2=value2,...",
        "standard_answer_required": "Standard Answer*",
        "query_required": "Query*",
        "query_expansion_accordion": "Query Expansion",
        "generate_query_label": "Generate with LLM?",
        "gen_query_none": "None",
        "gen_query_sub": "Sub-Query",
        "gen_query_fusion": "RAG-Fusion",
        "gen_query_hyde": "HyDE",
        "gen_query_stepback": "Step-Back-Prompting",
        "generated_query_1": "Generated Query 1",
        "generated_query_2": "Generated Query 2",
        "generated_query_3": "Generated Query 3",

        # Step-5. Download Evaluation Report
        "generate_eval_report_btn": "Generate Evaluation Report",
        "download_eval_report_btn": "Download Evaluation Report",

        # Warnings / Infos / Runtime UI strings
        "warn_enter_query": "Please enter a query",
        "warn_select_llm_model": "Please select at least one LLM model",
        "warn_enter_user_message": "Please enter a user message",
        "warn_enter_user_ocid": "Please enter User OCID",
        "warn_enter_tenancy_ocid": "Please enter Tenancy OCID",
        "warn_enter_fingerprint": "Please enter Fingerprint",
        "warn_enter_private_key": "Please provide Private Key",
        "warn_select_region": "Please select Region",
        "info_oci_configured": "OCI API Key configuration completed",
        "warn_enter_openai_base_url": "Please enter OpenAI-Compatible Base URL",
        "warn_enter_openai_api_key": "Please enter OpenAI-Compatible API Key",
        "warn_enter_openai_model": "Please enter OpenAI-Compatible Model",
        "info_openai_configured": "OpenAI-Compatible configuration completed",
        "warn_enter_langfuse_secret": "Please enter Langfuse Secret Key",
        "warn_enter_langfuse_public": "Please enter Langfuse Public Key",
        "warn_enter_langfuse_host": "Please enter Langfuse Host",
        "info_langfuse_configured": "Langfuse API Key configuration completed",
        "warn_select_file": "Please select a file",
        "warn_enter_main_tag": "Main Tag is required. Please enter it.",
        "warn_main_tag_single": "Main Tag must be a single string. Comma-separated values are not allowed.",
        "warn_main_tag_not_found": "Specified Main Tag '{main_tag}' was not found",
        "warn_xml_parse_failed": "Failed to parse XML file: {error}",
        "warn_file_convert_error": "An error occurred while converting the file: {error}",
        "warn_no_convertible_data": "No convertible data was found",
        "warn_file_convert_failed": "File conversion failed: {error}",
        "warn_json_must_be_array": "JSON file must be an array: [{}, {}, {}]",
        "warn_json_parse_failed": "Failed to parse JSON file: {error}",
        "warn_invalid_metadata_format": "Invalid metadata format. Please enter as key1=value1,key2=value2,...",
        "warn_select_document": "Please select a document",
        "warn_enter_chunk_data": "Please enter CHUNK_DATA",
        "warn_enter_server_dir": "Please enter Server Directory",
        "warn_db_error_retry": "An error occurred during database processing. Please try again later.",
        "warn_no_search_results": "No search results found. Please adjust your settings or query and try again.",
        "warn_save_error_retry": "An error occurred while saving. Please try again later.",
        "warn_image_embed_error_retry": "An error occurred while generating image embeddings. Please try again later.",
        "warn_eval_select_llm": "When LLM Evaluation is enabled, please select at least one LLM model",
        "warn_eval_enter_system": "When LLM Evaluation is enabled, please enter the LLM Evaluation System Message",
        "warn_eval_enter_standard": "When LLM Evaluation is enabled, please enter the Standard Answer for LLM Evaluation",
        "info_prompt_saved": "Prompt has been saved.",
        "warn_prompt_save_failed": "Failed to save prompt: {error}",
        "info_eval_report_generated": "Evaluation report generation completed",

        # Runtime Markdown / Stream / Excel strings
        "search_summary_fmt": "**Search Results**: {count}   |   **Search Keywords**: ({kw_count})[{keywords}]",
        "vision_mode_banner": "Vision Answer mode is enabled.\n\nRetrieved images will be analyzed using the Vision model.\n\nIf you prefer a text-based answer, please turn off Vision Answer.",
        "inference_time_fmt": "\n\nInference Time: {seconds:.2f}s",
        "inference_time_nl_fmt": "\n\nInference Time: {seconds:.2f}s\n\n",
        "stream_error_fmt": "\n\nAn error occurred: {error}\n\n",
        "eval_not_entered": "Not provided.",
        "eval_prompt_standard": "-Standard Answer-",
        "eval_prompt_given": "-Given Answer-",
        "eval_prompt_output": "-Output-",
        "citation_marker": "---Referenced Contexts---",
        "citation_missing": "No context was found in the answer, or the context format is invalid.",
        "vision_single_header": "\n\n---\n\n**Answer from Image {index} (doc_id: {doc_id}, img_id: {img_id}):**\n\n![Image]({image_url})\n\n",
        "vision_multi_header": "\n\n---\n**Answer from {count} images:**\n\n{images}\n\n",
        "vision_no_stream_events": "\n\nWarning: No streaming events were returned from {model}. The model may be unavailable.\n\n",
        "vision_no_valid_content": "\n\nWarning: No valid content was generated by {model}.\n\n",
        "vision_no_chunks_retry": "\n\nNo response was generated by {model}. The model may be temporarily unavailable. Please wait and try again.\n\n",
        "vision_timeout": "Model processing timed out",

        # Excel report column names
        "col_query_id": "Query ID",
        "col_query": "Query",
        "col_standard_answer": "Standard Answer",
        "col_used_sql": "Executed SQL",
        "col_llm_model": "LLM Model",
        "col_llm_message": "LLM Message",
        "col_vision_answer": "Vision Answer",
        "col_referenced_contexts": "Referenced Contexts",
        "col_llm_eval_result": "LLM Evaluation Result",
        "col_human_eval_result": "Human Evaluation Result",
        "col_human_comment": "Human Comment",
        "col_created_date": "Created At",

        # User Guide Landing Page
        "guide_title": "# User Guide — No.1-RAG",
        "guide_back_btn": "← Back to App",
        "guide_body": """## Ask questions about your own documents

Upload a file. Ask a question in plain language. Get an answer that shows you exactly which part of the document it came from.

> **Before you start:** Log in with the username and password your administrator gave you.

---

## Which screen do you need?

The tool has three tabs across the top. Most daily users only need the third tab (**RAG Evaluation**).

| Tab | What it is for | Who uses it |
| --- | --- | --- |
| **Environment Settings** | One-time setup. Connects the tool to the AI service and builds the storage. | Administrator, once |
| **LLM Evaluation** | Chat with the AI using *no* documents. For comparing models and diagnosing bad answers. | Anyone, occasionally |
| **RAG Evaluation** | The real tool. Upload documents and ask questions about them. | Everyone, daily |

*If the tool already works, skip straight to **Asking questions about documents** below.*

---

## Tab 1 · Environment Settings

### Setting it up

Nothing in the tool works until this is done. It is done once, by an administrator. Do these three in order — each one needs the one before it.

#### Step S1 · Connect the AI service
- **Go to:** `Environment Settings` → `OCI GenAI Settings*`
- **Do:** Paste in the four values from an OCI API key — `User OCID*`, `Tenancy OCID*`, `Fingerprint*` — and upload the `Private Key*` (`.pem`) file. Choose your `Region*`. Click **Configure / Reconfigure**.
- **✓ Done when:** The generated SQL appears with no error.
- *Why:* The tool cannot read documents or write answers without this. It is the key to the AI service.

#### Step S2 · Test that the key works
- **Go to:** Same screen → open `Test OCI GenAI`
- **Do:** Click **Test**.
- **✓ Done when:** A long list of numbers appears in `Vector`. That means it works.
- *Never skip this.* If the test fails, the next step fails too — and with a far more confusing error.

#### Step S3 · Create the storage
- **Go to:** Same screen → `Create Tables*`
- **Do:** Click **Create / Recreate**.
- **✓ Done when:** The executed SQL appears with no error.
- *Why:* This builds the tables that hold your documents. It needs Step S2 to have passed, because it asks the AI to process a test word to work out the storage size.

### Optional extras on the same screen
- **`OpenAI-Compatible Settings (Optional)`**: Connect your own AI model. Fill in the Base URL, API Key, and Model name, and it appears as an additional choice everywhere.
- **`Langfuse Settings (Optional)`**: Records every AI call so you can look back at what happened. Useful when answers go wrong.
- **`Autonomous Database`**: Start and stop the database. If you stop it, restart the application afterwards or the tool stays disconnected.

### If the test in S2 fails

| What it says | What is wrong |
| --- | --- |
| **Permission error** | The account is not allowed to use the AI service. An administrator must grant it. |
| **Network error** | The database cannot reach the AI service. A network problem, not a key problem. |
| **Model not found** | The AI service is not available in the region you chose. Pick a different region. |

---

## Tab 2 · LLM Evaluation

### Testing the AI on its own

A plain chat screen with your documents taken out. The AI answers from its own general knowledge only. Nothing here is saved.

#### Two reasons to use it
- **Compare the models:** Ask the same question and see all the answers side by side. The quickest way to decide which models to tick on the document screen.
- **Find out what went wrong:** When an answer on the document screen is bad, this tells you whether the *search* or the *AI* was at fault (see the recipe below).

#### How to use it

| Control | What to do |
| --- | --- |
| **LLM Models*** | Tick the models you want. Each gets its own answer box, and they all answer at once. |
| **System Message** | Collapsed. The standing instructions given to the AI. The best place to test prompt wording before using it for real. |
| **Image File (Optional)** | Collapsed. Upload a photo, screenshot, or scan and ask about it. JPEG is safest. *Note: Command-A ignores images entirely.* |
| **User Message*** | Type your question here, then click **Send**. |

### The recipe: is it the search, or the AI?

Use this when an answer on the document screen is wrong. It takes two minutes and saves hours of guessing. The results table it refers to is explained in the next section.

#### A · Look at the results table first
On the document screen, find the piece of text that *should* have answered your question. Is it in the table at all?
- If it is missing → **the search is at fault.** Raise `Similarity Search Top-K*`. Stop here.

#### B · Copy that text into this screen
Copy the `CONTENT` column. Paste it into `User Message*` with your question underneath, like this:

`Answer using only this text:` … paste … `Question:` … your question …

#### C · Read the answer
- Correct now → **the AI is fine.** The problem is the search or the prompt.
- Still wrong → **this model cannot handle your material.** Try a different one.

---

## Tab 3 · RAG Evaluation

### Asking questions about documents

This is the whole tool. Steps 1 to 3 you do once per document. After that, you only ever do Step 4.

#### Step 1 · Upload your document
- **Go to:** `RAG Evaluation` → `Step-1. Load`
- **Do:** Drop your file into `File*` (works with PDF, Word, Excel, PowerPoint, text), then click **Load**.
- **✓ Done when:** A Doc ID appears, and you can see the start of your text in `Content (Preview)`.
- Read that text. If it looks scrambled or empty, the file did not read properly — stop and fix it, because nothing after this will work.

#### Step 2 · Cut it into pieces
- **Go to:** Same screen → `Step-2. Split, Vectorize & Save`
- **Do:** Select your document, then click **Split**.
- **✓ Done when:** A table of small text pieces appears in `Chunk Results`.
- The tool searches small pieces, not whole files. You can edit any piece in this table before moving on.

#### Step 3 · Make it searchable
- **Go to:** Same screen → click **Vectorize & Save (May take time for large data)**
- **Do:** Wait. A large file takes a few minutes.
- **✓ Done when:** The message says it has saved.
- Wait one more minute before searching. The keyword index refreshes every 60 seconds.

#### Step 4 · Ask your question
- **Go to:** `Step-4. Chat with Documents`
- **Do:** Tick one or more AI models → type your question in `Query*` → click **Send**.
- **✓ Done when:** Answers appear, plus a table showing which parts of your document were used.
- That is it. To ask another question, just repeat Step 4.

### Reading the answer screen

The table comes first, the answers below it. Always glance at the table — it shows what the AI was actually given.

| Column | What it means |
| --- | --- |
| **CONTENT** | The piece of text that was found |
| **SOURCE** | Which file it came from |
| **DISTANCE** | How close it is in meaning. Smaller is closer. |
| **SCORE** | How relevant after re-sorting. Bigger is better. |
| **KEY_WORDS** | The words used for keyword search |

### The main settings

The sliders just above the question box. The defaults are sensible — change them only if answers are not good enough.

| Setting | Default | What it does |
| --- | --- | --- |
| **Similarity Search Top-K*** | `20` | How many pieces to find. Raise it if the right text is never found. |
| **Similarity Search Threshold*** | `0.70` | How similar a piece must be to count. Lower it to get more results. |
| **Rerank Model*** | `on` | Re-sorts results by true relevance. Leave this on — it is the single biggest quality gain. |
| **Rerank Top-K*** | `5` | How many pieces the AI actually reads. |
| **Rerank Score Threshold*** | `0.4` | Minimum relevance to keep. Lower it for more results. |

### Advanced settings

A collapsed panel (`Advanced Settings`) on the same screen. Open it only when you need one of these:

- **`Extend-Around-K`**: Answer stops mid-sentence? Set this to `4`. It pulls in the text just before and after each result.
- **`Text Search`**: Turn on when searching for an exact code, part number, or name. Meaning-search is bad at those.
- **`Include Citations in Answer`**: Shows where each fact came from. Worth leaving on.
- **`Answer Using Highest-Ranked Document Only`**: Answer from the single best document only, ignoring the rest.
- **`Metadata`**: Filter by tags you typed in at upload time, as `key=value`.
- **`RAG Prompt Settings`**: The instructions given to the AI. Edit carefully — it resets when you reload the page.
- **`Vision Answer`**: For documents that are pictures or scans. *Warning: switching it on disables Extend-Around-K, citations, and several other settings.*

### The other screens
- **`Step-0. Preprocessing`**: Converts Excel, Word, XML, and JSON so each row stays whole. Use it before Step 1 for spreadsheets and procedure manuals.
- **`Step-3. Delete (Optional)`**: Removes a document and everything stored from it.
- **`Step-5. Download Evaluation Report`**: Downloads every question and answer as an Excel file, including any ratings people gave.

### If something goes wrong

| What you see | What to do |
| --- | --- |
| **It says the answer is not in the context** | Your documents may not cover it. Or raise `Similarity Search Top-K*` to `40` and ask again. |
| **The answer stops mid-sentence** | `Advanced Settings` → set `Extend-Around-K` to `4`. |
| **Keyword search finds nothing** | Wait one minute after saving. The index refreshes every 60 seconds. |
| **No pieces appear after Split** | The file did not read properly. Go back to Step 1 and check the text. |
| **One model shows an error** | That model is not available in your region. Untick it and use another. |
| **Answer is wrong, but the right text *is* in the table** | The AI misread it. Use the recipe above, then try a different model. |
| **The right text is not in the table at all** | A search problem, not an AI problem. Raise `Similarity Search Top-K*`, or lower `Similarity Search Threshold*`. |
| **Nothing works at all, on every screen** | Setup is incomplete or broken. An administrator should redo Steps S1 to S3. |

---

## Three rules worth remembering

1. **Read the results table before you trust the answer.** It shows what the AI was given.
2. **Steps 1 to 3 happen once per document.** After that, you only ask questions.
3. **If an answer is wrong, check the table first.** Is the right text even there? That tells you whether to fix the search or change the model.

---
*No.1-RAG — internal document question-answering tool. Ask your administrator for access or for new documents to be loaded.*""",
    },
    "ja": {
        # Header & Footer
        "app_title": "# RAG精度あげたろう",
        "app_subtitle": "### LLM＆RAG精度評価ツール",
        "footer_disclaimer": "### 本ソフトウェアは検証評価用です。日常利用のための基本機能は備えていない点につきましてご理解をよろしくお願い申し上げます。",
        "lang_en_btn": "English",
        "lang_ja_btn": "日本語",

        # Top-level & nested tabs
        "tab_setting": "環境設定",
        "tab_create_oci_cred": "OCI GenAIの設定*",
        "tab_adb": "Autonomous Database",
        "tab_create_table": "テーブルの作成*",
        "tab_create_openai_cred": "OpenAI-Compatibleの設定(オプション)",
        "tab_create_langfuse_cred": "Langfuseの設定(オプション)",
        "tab_llm_evaluation": "LLM評価",
        "tab_chat_with_llm": "LLMとチャット",
        "tab_rag_evaluation": "RAG評価",
        "tab_convert_document": "Step-0.前処理",
        "tab_load_document": "Step-1.読込み",
        "tab_split_document": "Step-2.分割・ベクトル化・保存",
        "tab_delete_document": "Step-3.削除(オプション)",
        "tab_chat_document": "Step-4.ドキュメントとチャット",
        "tab_download_eval_result": "Step-5.評価レポートの取得",

        # Common UI labels / buttons
        "used_sql": "使用されたSQL",
        "generated_sql": "生成されたSQL",
        "clear": "クリア",
        "configure_reconfigure": "設定/再設定",
        "create_recreate": "作成/再作成",
        "test": "テスト",
        "send": "送信",
        "save": "保存",
        "update": "更新",
        "delete": "削除",
        "download": "ダウンロード",
        "reset_to_default": "デフォルトに戻す",
        "all": "全部",
        "documents_required": "ドキュメント*",
        "server_directory_required": "サーバー・ディレクトリ*",
        "system_message": "システム・メッセージ",
        "system_message_required": "システム・メッセージ*",
        "user_message_required": "ユーザー・メッセージ*",
        "llm_models": "LLM モデル",
        "llm_models_required": "LLM モデル*",
        "embedding_model_required": "Embedding モデル*",
        "rerank_model_required": "Rerank モデル*",
        "vision_answer": "Vision 回答",
        "human_eval": "Human 評価",
        "llm_eval": "LLM 評価",
        "llm_eval_result": "LLM 評価結果",
        "human_eval_placeholder": "具体的な意見や感想を自由に書いてください。",
        "grok_messages": "OCI XAI Grok-4.3 メッセージ",
        "command_a_messages": "OCI Command-A メッセージ",
        "llama_scout_messages": "OCI Llama 4 Scout 17b メッセージ",
        "openai_compatible_messages_suffix": "メッセージ",

        # Environment Settings -> OCI GenAI
        "oci_test_accordion": "OCI GenAIのテスト",
        "oci_test_text_label": "テキスト",
        "oci_test_text_default": "こんにちわ",
        "oci_test_vector_label": "ベクトル",
        "create_table_done_info": "テーブルの作成が完了しました",

        # Environment Settings -> OpenAI-Compatible / Langfuse
        "project_optional": "Project (オプション)",

        # Environment Settings -> Autonomous Database (adb_util)
        "adb_fetch_btn": "ADB情報を取得",
        "adb_df_label_zero": "ADB情報(件数: 0)",
        "adb_df_label_count": "ADB情報(件数: {count})",
        "adb_col_display_name": "表示名",
        "adb_col_state": "状態",
        "adb_col_ocid": "OCID",
        "adb_start_btn": "起動",
        "adb_stop_btn": "停止",
        "adb_ocid_missing": "ADB_OCIDが設定されていません",
        "adb_fetching": "ADB情報を取得中...",
        "adb_wallet_missing": "\nWalletファイルが見つかりません。ダウンロード中...",
        "adb_wallet_downloaded": "\nWalletファイルをダウンロードしました",
        "adb_wallet_failed": "Walletファイルのダウンロードに失敗しました",
        "adb_wallet_exists": "\nWalletファイルは既に存在します",
        "adb_fetch_complete": "取得完了{wallet_status}",
        "adb_error_prefix": "エラー: {error}",
        "adb_selected_status": "選択: {name} / 状態: {state}",
        "adb_select_row_prompt": "行をクリックしてADBを選択してください",
        "adb_not_selected": "ADBが選択されていません",
        "adb_start_requesting": "起動をリクエスト中...",
        "adb_start_sent": "起動リクエストを送信しました。数分後にADB情報を再取得してください。",
        "adb_start_error": "起動エラー: {error}",
        "adb_stop_requesting": "停止をリクエスト中...",
        "adb_stop_sent": "停止リクエストを送信しました。数分後にADB情報を再取得してください。",
        "adb_stop_error": "停止エラー: {error}",

        # Chat with LLM
        "chat_image_accordion": "画像ファイル(オプション) - OCI XAI Grok-4.3、OCI Llama-4-Scout、OpenAI-Compatibleモデルを利用する場合に限り、この画像入力が適用されます。",

        # Step-0. Preprocessing
        "source_file_required": "変換前のファイル*",
        "source_file_utf8_required": "変換前のファイル*（読み取りエラーが発生した場合は、UTF-8エンコーディングをご使用ください。）",
        "convert_pdf_to_md_btn": "PdfをMarkdownへ変換",
        "structured_settings": "構造化設定",
        "conversion_mode": "変換モード",
        "excel_mode_auto": "自動判定",
        "excel_mode_table": "表形式",
        "excel_mode_procedure": "作業手順形式",
        "excluded_sheets": "除外するシート",
        "excluded_sheets_info": "カンマ区切り。質問・模範回答シートはRAGへ登録しないでください。",
        "include_hidden_sheets": "非表示シートも読み込む",
        "max_block_chars": "証拠ブロック最大文字数",
        "convert_excel_to_text_btn": "ExcelをTextへ変換",
        "convert_word_to_text_btn": "WordをTextへ変換",
        "tag_settings": "タグ設定",
        "prefix_tag_label": "前置きタグ",
        "prefix_tag_info": "コンテンツの前に追加されるタグを指定します。",
        "main_tag_label": "主タグ*",
        "main_tag_info": "メインコンテンツを囲むタグ名を指定します。必須項目です。",
        "merge_label": "マージする",
        "merge_info": "複数のタグをマージして処理します。同じタグ名の要素を統合する際に使用します。",
        "global_tag_label": "グローバルタグ",
        "global_tag_info": "主タグと同じ親要素内から検索するタグ名をカンマ区切りで指定します。主タグの親要素内から指定されたタグを検索し、テキスト内容と属性を抽出します。",
        "fixed_tag_label": "固定タグ",
        "fixed_tag_info": "変換時に固定的に使用されるタグ名を指定します。",
        "replace_tag_label": "置換タグ",
        "replace_tag_info": "既存のタグを別のタグに置換する際の設定を指定します。",
        "suffix_tag_label": "後付けタグ",
        "suffix_tag_info": "コンテンツの後に追加されるタグを指定します。",
        "convert_xml_to_text_btn": "XmlをTextへ変換",
        "convert_json_to_text_btn": "JsonをTextへ変換",

        # Step-1. Load
        "page_count": "ページ数",
        "content_preview": "コンテンツ（先頭部分）",
        "load_file_required": "ファイル*（.txt または .md ファイルで読み取りエラーが発生した場合は、UTF-8エンコーディングをご使用ください。）",
        "metadata_optional": "メタデータ(オプション)",
        "metadata_optional_info": "key1=value1,key2=value2,... の形式で入力してください。\"'などの記号はサポートしていません。",
        "load_btn": "読込み",

        # Step-2. Split, Vectorize & Save
        "chunks_settings_accordion": "CHUNKS 設定*(<FIXED_DELIMITER>という分割符がドキュメントに含まれている場合、チャンクは<FIXED_DELIMITER>分割され、MaxおよびOverlapの設定は無視されます。)",
        "chunks_language_info": "Default value: JAPANESE。入力テキストの言語を指定。テキストに言語によって解釈が異なる可能性のある特定の文字(例えば、句読点や略語)が含まれる場合、この言語の指定は特に重要です。Oracle Database Globalization Support Guideに記載されているNLSでサポートされている言語名または略称を指定できる。",
        "chunks_by_info": "Default value: BY WORDS。データ分割の方法を文字、単語、語彙トークンで指定。BY CHARACTERS: 文字数で計算して分割。BY WORDS: 単語数を計算して分割、単語ごとに空白文字が入る言語が対象、日本語、中国語、タイ語などの場合、各ネイティブ文字は単語（ユニグラム）としてみなされる。BY VOCABULARY: 語彙のトークン数を計算して分割、CREATE_VOCABULARYパッケージを使って、語彙登録が可能。",
        "chunks_split_by_info": "Default value: RECURSIVELY。テキストが最大サイズに達したときに、どうやって分割するかを指定。チャンクの適切な境界を定義するために使用する。NONE: MAX指定されている文字数、単語数、語彙トークン数に達したら分割。NEWLINE: MAX指定サイズを超えてテキストの行末で分割。BLANKLINE: 指定サイズを超えてBLANKLINE（2回の改行）の末尾で分割。SPACE: MAX指定サイズを超えて空白の行末で分割。RECURSIVELY: BLANKLINE, NEWLINE, SPACE, NONEの順に条件に応じて分割する。1.入力テキストがmax値以上の場合、最初の分割文字で分割、2.1.が失敗した場合に、2番目の分割文字で分割、3.分割文字が存在しない場合、テキスト中のどの位置においてもMAXで分割。SENTENCE: 文末の句読点で分割BY WORDSとBY VOCABULARYでのみ指定可能。MAX設定の仕方によっては必ず句読点で区切られるわけではないので注意。例えば、文がMAX値よりも大きい場合、MAX値で区切られる。MAX値よりも小さな文の場合で、2文以上がMAXの制限内に収まるのであれば1つに収める。CUSTOM: カスタム分割文字リストに基づいて分割、分割文字は最大16個まで、長さはそれぞれ10文字までで指定可能。",
        "chunks_custom_label": "CUSTOM SPLIT CHARACTERS(SPLIT [BY] = CUSTOMの場合のみ有効)",
        "chunks_custom_info": "カンマ区切りのカスタム分割文字リストに基づいて分割、分割文字は最大16個まで、長さはそれぞれ10文字までで指定可能。タブ (\t)、改行 (\n)、およびラインフィード (\r) のシーケンスのみを省略できる。たとえば、'<html>','</html>'",
        "chunks_normalize_info": "Default value: ALL。ドキュメントをテキストに変換する際にありがちな問題について、自動的に前処理、後処理を実行し高品質なチャンクとして格納するために使用。NONE: 処理を行わない。ALL: マルチバイトの句読点をシングルバイトに正規化。OPTIONS: PUNCTUATION: スマート引用符、スマートハイフン、マルチバイト句読点をテキストに含める。WHITESPACE: 不要な文字を削除して空白を最小限に抑える例えば空白行はそのままに、余分な改行やスペース、タブを削除する。WIDECHAR: マルチバイト数字とローマ字をシングルバイトに正規化する",
        "chunks_normalize_options_label": "NORMALIZE OPTIONS(NORMALIZE = OPTIONSの場合のみ有効かつ必須)",
        "chunks_normalize_options_info": "ドキュメントをテキストに変換する際にありがちな問題について、自動的に前処理、後処理を実行し高品質なチャンクとして格納するために使用。PUNCTUATION: スマート引用符、スマートハイフン、マルチバイト句読点をテキストに含める。WHITESPACE: 不要な文字を削除して空白を最小限に抑える例えば空白行はそのままに、余分な改行やスペース、タブを削除する。WIDECHAR: マルチバイト数字とローマ字をシングルバイトに正規化する",
        "split_btn": "分割",
        "embed_save_btn": "ベクトル化して保存（データ量が多いと時間がかかる）",
        "chunks_count": "チャンク数",
        "chunks_result": "チャンク結果",
        "chunks_detail": "チャンク詳細",

        # Step-4. Chat with Documents
        "top_k_label": "類似検索 Top-K*",
        "top_k_info": "Default value: 20。類似度距離の低い順（=類似度の高い順）で上位K件のみを抽出する。",
        "threshold_label": "類似検索閾値*",
        "threshold_info": "Default value: 0.70。類似度距離が閾値以下のデータのみを抽出する。",
        "rerank_top_k_label": "Rerank Top-K*",
        "rerank_top_k_info": "Default value: 5。Rerank Scoreの高い順で上位K件のみを抽出する。",
        "rerank_threshold_label": "Rerank Score 閾値*",
        "rerank_threshold_info": "Default value: 0.4。Rerank Scoreが閾値以上のデータのみを抽出する。",
        "advanced_settings": "詳細設定",
        "answer_by_one_label": "Highest-Ranked-One 文書による回答",
        "answer_by_one_info": "他のすべての文書を無視し、最上位にランクされた1つの文書のみによって回答する。",
        "partition_by_k_info": "Default value: 0。類似検索の対象ドキュメント数を指定。0: 全部。1: 1個。2：2個。... n: n個。",
        "extend_first_k_info": "Default value: 0。DISTANCE計算対象外。検索されたチャンクを拡張する数を指定。0: 拡張しない。 1: 最初の1個を拡張。2: 最初の2個を拡張。 ... n: 最初のn個を拡張。",
        "extend_around_k_info": "Default value: 0。DISTANCE計算対象外。検索されたチャンクを拡張する数を指定。0: 拡張しない。 2: 2個で前後それぞれ1個を拡張。4: 4個で前後それぞれ2個を拡張。... n: n個で前後それぞれn/2個を拡張。",
        "text_search_label": "テキスト検索",
        "text_search_info": "テキスト検索は元のクエリに限定され、クエリの拡張で生成されたクエリは無視される。",
        "text_search_k_label": "テキスト検索 Limit-K",
        "text_search_k_info": "Default value: 6。テキスト検索に使用できる単語数の制限。",
        "rag_prompt_accordion": "RAG Prompt 設定",
        "rag_prompt_label": "RAG Prompt テンプレート",
        "rag_prompt_info": "RAGで使用されるpromptテンプレートです。{{context}}と{{query_text}}は実行時に置換されます。",
        "include_citation_label": "回答に引用を含める",
        "include_citation_info": "回答には引用を含め、使用したコンテキストのみを引用として出力する。",
        "include_current_time_label": "Promptに現在の時間を含める",
        "include_current_time_info": "Promptに回答時の現在の時間を含めます。",
        "use_image_label": "Vision 回答",
        "use_image_info": "検索された画像データを専用のVisionモデルで解析し、より正確な回答を提供。オンの場合、Highest-Ranked-One、Extend-First-K、Extend-Around-K、回答に引用を含める、Promptに現在の時間を含める、LLM 評価の設定は無視される。",
        "image_limit_k_label": "画像 Limit-K",
        "image_limit_k_info": "Vision 回答で使用する画像の最大数（1-10）",
        "image_proc_label": "画像処理方式",
        "image_proc_info": "Default value: 1枚ずつ処理。1枚ずつ処理: 各画像を個別に分析。全画像まとめて処理: 全ての画像を一度に送信。ファイル単位で処理: 同一ファイルの画像をまとめて処理。ファイル単位で処理+最初・最後: 各ファイルの最初と最後の画像を含めて処理。ファイル単位で処理+最初・最後・前後画像: 各ファイルの最初と最後の画像及び検索された画像の前後を含めて処理。（画像が10枚を超えるか、合計サイズが大きい場合、エラーが発生するため、「画像 Limit-K」を調整するか、「画像処理方式」を変更してください。）",
        "image_proc_choice_one": "1枚ずつ処理",
        "image_proc_choice_all": "全画像まとめて処理",
        "image_proc_choice_file": "ファイル単位で処理",
        "image_proc_choice_file_fl": "ファイル単位で処理+最初・最後",
        "image_proc_choice_file_fla": "ファイル単位で処理+最初・最後・前後画像",
        "image_prompt_accordion": "Vision 回答 Prompt 設定",
        "image_prompt_label": "VisionPromptテンプレート",
        "image_prompt_info": "Vision処理で使用されるPromptテンプレートです。{{query_text}}は実行時に置換されます。",
        "metadata_label": "メタデータ",
        "metadata_info": "key1=value1,key2=value2,... の形式で入力する。",
        "standard_answer_required": "標準回答*",
        "query_required": "クエリ*",
        "query_expansion_accordion": "クエリの拡張",
        "generate_query_label": "LLMによって生成？",
        "gen_query_none": "None",
        "gen_query_sub": "サブクエリ",
        "gen_query_fusion": "類似クエリ",
        "gen_query_hyde": "仮回答",
        "gen_query_stepback": "抽象化クエリ",
        "generated_query_1": "生成されたクエリ1",
        "generated_query_2": "生成されたクエリ2",
        "generated_query_3": "生成されたクエリ3",

        # Step-5. Download Evaluation Report
        "generate_eval_report_btn": "評価レポートの生成",
        "download_eval_report_btn": "評価レポートのダウンロード",

        # Warnings / Infos / Runtime UI strings
        "warn_enter_query": "クエリを入力してください",
        "warn_select_llm_model": "LLM モデルを選択してください",
        "warn_enter_user_message": "ユーザー・メッセージを入力してください",
        "warn_enter_user_ocid": "User OCIDを入力してください",
        "warn_enter_tenancy_ocid": "Tenancy OCIDを入力してください",
        "warn_enter_fingerprint": "Fingerprintを入力してください",
        "warn_enter_private_key": "Private Keyを入力してください",
        "warn_select_region": "Regionを選択してください",
        "info_oci_configured": "OCI API Keyの設定が完了しました",
        "warn_enter_openai_base_url": "OpenAI-Compatible Base URLを入力してください",
        "warn_enter_openai_api_key": "OpenAI-Compatible API Keyを入力してください",
        "warn_enter_openai_model": "OpenAI-Compatible Modelを入力してください",
        "info_openai_configured": "OpenAI-Compatibleの設定が完了しました",
        "warn_enter_langfuse_secret": "Langfuse Secret Keyを入力してください",
        "warn_enter_langfuse_public": "Langfuse Public Keyを入力してください",
        "warn_enter_langfuse_host": "Langfuse Hostを入力してください",
        "info_langfuse_configured": "Langfuse API Keyの設定が完了しました",
        "warn_select_file": "ファイルを選択してください",
        "warn_enter_main_tag": "主タグは必須項目です。入力してください",
        "warn_main_tag_single": "主タグは単一の文字列である必要があります。カンマ区切りの複数値は使用できません",
        "warn_main_tag_not_found": "指定された主タグ '{main_tag}' が見つかりません",
        "warn_xml_parse_failed": "XMLファイルの解析に失敗しました: {error}",
        "warn_file_convert_error": "ファイル変換中にエラーが発生しました: {error}",
        "warn_no_convertible_data": "変換対象となるデータが見つかりませんでした",
        "warn_file_convert_failed": "ファイル変換に失敗しました: {error}",
        "warn_json_must_be_array": "JSONファイルは配列形式である必要があります: [{}、{}、{}]",
        "warn_json_parse_failed": "JSONファイルの解析に失敗しました: {error}",
        "warn_invalid_metadata_format": "メタデータの形式が正しくありません。key1=value1,key2=value2,... の形式で入力してください。",
        "warn_select_document": "ドキュメントを選択してください",
        "warn_enter_chunk_data": "CHUNK_DATAを入力してください",
        "warn_enter_server_dir": "サーバー・ディレクトリを入力してください",
        "warn_db_error_retry": "データベース処理中にエラーが発生しました。しばらくしてから再度お試しください。",
        "warn_no_search_results": "検索結果が見つかりませんでした。設定もしくはクエリを変更して再度ご確認ください。",
        "warn_save_error_retry": "保存中にエラーが発生しました。しばらくしてから再度お試しください。",
        "warn_image_embed_error_retry": "画像embedding生成中にエラーが発生しました。しばらくしてから再度お試しください。",
        "warn_eval_select_llm": "LLM 評価をオンにする場合、少なくとも1つのLLM モデルを選択してください",
        "warn_eval_enter_system": "LLM 評価をオンにする場合、LLM 評価のシステム・メッセージを入力してください",
        "warn_eval_enter_standard": "LLM 評価をオンにする場合、LLM 評価の標準回答を入力してください",
        "info_prompt_saved": "Promptが保存されました。",
        "warn_prompt_save_failed": "Promptの保存に失敗しました: {error}",
        "info_eval_report_generated": "評価レポートの生成が完了しました",

        # Runtime Markdown / Stream / Excel strings
        "search_summary_fmt": "**検索結果数**: {count}   |   **検索キーワード**: ({kw_count})[{keywords}]",
        "vision_mode_banner": "Vision 回答モードが有効です。\n\n画像データをVisionモデルで解析して回答します。\n\nテキストベースの回答をご希望の場合は、Vision 回答をオフにしてください。",
        "inference_time_fmt": "\n\n推論時間: {seconds:.2f}秒",
        "inference_time_nl_fmt": "\n\n推論時間: {seconds:.2f}秒\n\n",
        "stream_error_fmt": "\n\nエラーが発生しました: {error}\n\n",
        "eval_not_entered": "入力されていません。",
        "eval_prompt_standard": "-標準回答-",
        "eval_prompt_given": "-与えられた回答-",
        "eval_prompt_output": "-出力-",
        "citation_marker": "---回答内で参照されているコンテキスト---",
        "citation_missing": "回答にコンテキストが存在しないか、コンテキストの形式が正しくありません。",
        "vision_single_header": "\n\n---\n\n**画像 {index} (doc_id: {doc_id}, img_id: {img_id}) による回答：**\n\n![画像]({image_url})\n\n",
        "vision_multi_header": "\n\n---\n**{count}枚の画像による回答：**\n\n{images}\n\n",
        "vision_no_stream_events": "\n\n警告: {model} からストリーミングイベントが返されませんでした。モデルが利用できない可能性があります。\n\n",
        "vision_no_valid_content": "\n\n警告: {model} から有効なコンテンツが生成されませんでした。\n\n",
        "vision_no_chunks_retry": "\n\n{model} からの応答が生成されませんでした。モデルが一時的に利用できない可能性があります。しばらく待ってから再試行してください。\n\n",
        "vision_timeout": "モデルの処理がタイムアウトしました",

        # Excel report column names
        "col_query_id": "クエリID",
        "col_query": "クエリ",
        "col_standard_answer": "標準回答",
        "col_used_sql": "使用されたSQL",
        "col_llm_model": "LLM モデル",
        "col_llm_message": "LLM メッセージ",
        "col_vision_answer": "Vision 回答",
        "col_referenced_contexts": "引用 Contexts",
        "col_llm_eval_result": "LLM 評価結果",
        "col_human_eval_result": "Human 評価結果",
        "col_human_comment": "Human コメント",
        "col_created_date": "作成日時",

        # User Guide Landing Page
        "guide_title": "# ユーザーガイド — No.1-RAG",
        "guide_back_btn": "← アプリに戻る",
        "guide_body": """## 自分のドキュメントに質問する

ファイルをアップロードして、普段の言葉で質問するだけ。ドキュメントのどの部分から回答したのかも、ひと目で分かります。

> **始める前に:** 管理者から案内されたユーザー名とパスワードでログインしてください。

---

## どの画面を使えばいい？

画面上部には3つのタブがあります。日常的に使うのは主に3番目の **RAG評価** タブです。

| タブ | 用途 | 使う人 |
| --- | --- | --- |
| **環境設定** | 初回のみのセットアップ。AIサービスへの接続とデータベース領域の作成を行います。 | 管理者（初回のみ） |
| **LLM評価** | ドキュメントを使わずにAIとチャットします。モデルの比較や誤回答の原因切り分けに使います。 | 誰でも（必要時のみ） |
| **RAG評価** | メイン機能です。ドキュメントを登録して質問を行います。 | 全員（日常利用） |

*すでに初期設定が完了している場合は、下の **「ドキュメントに質問する」** までスキップしてください。*

---

## Tab 1 · 環境設定

### 初期セットアップ手順

この設定が完了するまでツールは動作しません。管理者が初回のみ、**S1 → S2 → S3 の順番で**実行してください（前のステップの成功が必要です）。

#### Step S1 · AIサービスに接続する
- **場所:** `環境設定` → `OCI GenAIの設定*`
- **操作:** OCI APIキーの4つの値（`User OCID*`、`Tenancy OCID*`、`Fingerprint*`）を入力し、`Private Key*`（`.pem` ファイル）をアップロードします。`Region*` を選択し、**設定/再設定** をクリックします。
- **✓ 完了条件:** 生成されたSQLがエラーなしで表示されること。
- *理由:* これがないとドキュメントの読み込みや回答生成ができません。AIサービスを使うための鍵になります。

#### Step S2 · キーが動作するかテストする
- **場所:** 同じ画面 → `OCI GenAIのテスト` を開く
- **操作:** **テスト** ボタンをクリックします。
- **✓ 完了条件:** `ベクトル` 欄に長い数値のリストが表示されれば成功です。
- *絶対にスキップしないでください。* ここで失敗すると次のステップも必ず失敗し、原因が分かりにくいエラーになります。

#### Step S3 · データ保存用テーブルを作成する
- **場所:** 同じ画面 → `テーブルの作成*`
- **操作:** **作成/再作成** ボタンをクリックします。
- **✓ 完了条件:** 実行されたSQLがエラーなしで表示されること。
- *理由:* ドキュメントを保存するテーブルを作成します。テスト用の単語をAIでベクトル化してサイズを決めるため、Step S2 の成功が必須です。

### 同じ画面にあるオプション機能
- **`OpenAI-Compatibleの設定(オプション)`**: 独自のAIモデルを接続できます。URL・APIキー・モデル名を入力すると、各画面で4つ目の選択肢として利用できます。
- **`Langfuseの設定(オプション)`**: すべてのAI呼び出し履歴を記録し、後から確認できます。回答精度を調査する際に便利です。
- **`Autonomous Database`**: データベースの起動・停止を行います。停止した場合は、その後アプリケーションを再起動しないと再接続されません。

### Step S2 のテストが失敗した場合

| 表示される内容 | 原因 |
| --- | --- |
| **権限エラー (Permission error)** | このアカウントにAIサービス利用権限がありません。管理者に権限付与を依頼してください。 |
| **ネットワークエラー (Network error)** | データベースからAIサービスへ接続できていません。APIキーではなくネットワーク側の問題です。 |
| **モデル未検出 (Model not found)** | 選択したリージョンではそのAIサービスが利用できません。別のリージョンを選んでください。 |

---

## Tab 2 · LLM評価

### AI単体の性能をテストする

ドキュメントを参照しないプレーンなチャット画面です。AIは一般的な事前学習知識のみで回答し、ここでの内容は保存されません。

#### 主な2つの用途
- **モデル同士を比較する:** 同じ質問を投げて複数の回答を並べて比較できます。ドキュメント検索画面でどのモデルにチェックを入れるか決めるのに最適です。
- **誤回答の原因を切り分ける:** ドキュメント画面で回答がおかしいとき、原因が **「検索」** と **「AI」** のどちらにあるかを特定できます（下記の手順を参照）。

#### 使い方

| 項目 | 操作方法 |
| --- | --- |
| **LLM モデル*** | 使いたいモデルにチェックを入れます。選択したすべてのモデルが同時に回答を返します。 |
| **システム・メッセージ** | 折りたたみパネル。AIへの基本指示を設定します。本番適用前にプロンプト文面を試すのに便利です。 |
| **画像ファイル(オプション)** | 折りたたみパネル。写真・スクリーンショット・スキャン画像をアップロードして質問できます（JPEG推奨）。※Command-A は画像を無視します。 |
| **ユーザー・メッセージ*** | 質問を入力し、**送信** をクリックします。 |

### 原因切り分け手順：検索の問題？それとも AI の問題？

ドキュメント画面で回答が間違っていたときに使います。2分で切り分けられ、無駄な試行錯誤を防げます。

#### A · まず検索結果テーブルを確認する
ドキュメント画面で、本来答えが書かれている箇所が検索結果テーブルに含まれているか確認します。
- テーブルに全く入っていない場合 → **検索側の問題です。** `類似検索 Top-K*` を増やしてください（ここで終了）。

#### B · そのテキストをこの画面にコピーする
検索結果テーブルの `CONTENT` 列をコピーし、次のように質問文とあわせて `ユーザー・メッセージ*` に貼り付けます：

`次のテキストのみを使って回答してください:` … 貼り付け … `質問:` … あなたの質問 …

#### C · 回答を確認する
- 正しく答えられた場合 → **AIモデルは正常です。** 問題は検索設定またはプロンプトにあります。
- それでも間違う場合 → **このモデルでは該当内容をうまく扱えません。** 別のモデルを試してください。

---

## Tab 3 · RAG評価

### ドキュメントに質問する

ここがツールの本体です。Step 1〜3 はドキュメント登録時に1回だけ行います。その後は毎回 Step 4 だけを使います。

#### Step 1 · ドキュメントを読み込む
- **場所:** `RAG評価` → `Step-1.読込み`
- **操作:** `ファイル*` にファイルをドロップし（PDF / Word / Excel / PowerPoint / テキスト対応）、**読込み** をクリックします。
- **✓ 完了条件:** Doc ID が表示され、`コンテンツ（先頭部分）` にテキストの先頭が表示されること。
- 必ずプレビューを確認してください。文字化けや空欄の場合は正しく読み込めていないため、先に進まずファイルを修正してください。

#### Step 2 · 小さなチャンクに分割する
- **場所:** 同じ画面 → `Step-2.分割・ベクトル化・保存`
- **操作:** 対象のドキュメントを選択し、**分割** をクリックします。
- **✓ 完了条件:** `チャンク結果` テーブルに分割されたテキスト一覧が表示されること。
- ツールはファイル全体ではなく小さなチャンク単位で検索します。必要に応じてこのテーブル上で内容を直接編集できます。

#### Step 3 · 検索可能にする（ベクトル化・保存）
- **場所:** 同じ画面 → **ベクトル化して保存（データ量が多いと時間がかかる）** をクリック
- **操作:** 処理完了まで待ちます（大きなファイルは数分かかります）。
- **✓ 完了条件:** 保存完了のメッセージが表示されること。
- 保存後、検索する前にさらに **1分ほど待ってください**。キーワード検索用のインデックスは60秒ごとに更新されます。

#### Step 4 · 質問する
- **場所:** `Step-4.ドキュメントとチャット`
- **操作:** AIモデルを1つ以上チェック → `クエリ*` に質問を入力 → **送信** をクリック。
- **✓ 完了条件:** 回答とともに、参照されたドキュメント部分のテーブルが表示されます。
- 以上です。別の質問をしたいときは Step 4 を繰り返すだけです。

### 回答画面の見方

最初に検索結果テーブルが表示され、その下にAIの回答が表示されます。AIに実際にどの情報が渡されたかを確認するため、必ずテーブルにも目を通してください。

| 列名 | 意味 |
| --- | --- |
| **CONTENT** | 検索で見つかったテキスト本文 |
| **SOURCE** | 元のファイル名 |
| **DISTANCE** | 意味の近さ。**小さいほど**意味が近いことを示します。 |
| **SCORE** | 再ランキング後の関連度。**大きいほど**関連性が高いことを示します。 |
| **KEY_WORDS** | キーワード検索に使用された単語 |

### 主な設定項目

質問欄の上にあるスライダーです。デフォルト設定で十分な精度が出るよう調整されているため、回答が不十分な場合のみ変更してください。

| 設定項目 | デフォルト値 | 説明 |
| --- | --- | --- |
| **類似検索 Top-K*** | `20` | 抽出するチャンク数。正しいテキストがヒットしない場合は増やします。 |
| **類似検索閾値*** | `0.70` | ヒットとみなす類似度距離の上限。より多く拾いたい場合は下げます。 |
| **Rerank モデル*** | `オン` | 実際の関連度順に結果を並べ替えます。最も精度に効くためオンのままを推奨します。 |
| **Rerank Top-K*** | `5` | 実際にAIへ渡して読ませるチャンク数。 |
| **Rerank Score 閾値*** | `0.4` | 残す最低関連スコア。より多く拾いたい場合は下げます。 |

### 詳細設定

同じ画面の折りたたみパネル（`詳細設定`）にあります。必要なときだけ開いてください：

- **`Extend-Around-K`**: 回答が文の途中で途切れる場合は `4` に設定してください。各チャンクの前後の文脈もあわせて取得します。
- **`テキスト検索`**: 製品コード・型番・固有名詞などの完全一致検索をしたい場合にオンにします（意味検索が苦手な領域に有効です）。
- **`回答に引用を含める`**: 回答の根拠箇所を表示します。オンのままにしておくのがおすすめです。
- **`Highest-Ranked-One 文書による回答`**: 他の文書を無視し、最もスコアの高い1つの文書だけを使って回答します。
- **`メタデータ`**: アップロード時に付けたタグで `key=value` 形式で絞り込みます。
- **`RAG Prompt 設定`**: AIへの指示テンプレートです。ページを再読み込みすると初期値に戻るため、変更時はご注意ください。
- **`Vision 回答`**: 画像やスキャン文書向けです。*注意: オンにすると Extend-Around-K、引用表示、その他いくつかの設定が無効になります。*

### その他の画面
- **`Step-0.前処理`**: Excel・Word・XML・JSON を行やまとまりが崩れないテキストへ変換します。表計算ファイルや手順書は Step 1 の前に使用してください。
- **`Step-3.削除(オプション)`**: 登録済みのドキュメントと関連データをすべて削除します。
- **`Step-5.評価レポートの取得`**: すべての質問・回答・人間による評価コメントなどを Excel ファイルでダウンロードできます。

### うまくいかないときは

| 起きている現象 | 対処法 |
| --- | --- |
| **「コンテキストに答えがない」と回答される** | ドキュメントに記載がないか、`類似検索 Top-K*` を `40` に上げて再質問してください。 |
| **回答が文の途中で途切れる** | `詳細設定` → `Extend-Around-K` を `4` に設定してください。 |
| **キーワード検索で何も見つからない** | 保存後1分ほど待ってから再試行してください（インデックスは60秒ごとに更新されます）。 |
| **「分割」を押してもチャンクが表示されない** | ファイルの読み込みに失敗しています。Step 1 に戻ってテキストを確認してください。 |
| **特定のモデルだけエラーになる** | そのモデルが選択リージョンで利用できない可能性があります。チェックを外して別モデルを使ってください。 |
| **検索テーブルに正解があるのに回答が間違っている** | AIが読み違えています。上記の切り分け手順を試し、別のモデルを選択してください。 |
| **検索テーブルに正解がまったく入っていない** | AIではなく検索の問題です。`類似検索 Top-K*` を上げるか、`類似検索閾値*` を下げてください。 |
| **どの画面でもまったく動作しない** | 初期設定が未完了または破損しています。管理者に Step S1〜S3 の再設定を依頼してください。 |

---

## 覚えておきたい3つのルール

1. **回答を信じる前に、まず検索結果テーブルを確認する。** AIがどのテキストを見て答えたかが分かります。
2. **Step 1〜3 はドキュメントごとに1回だけ。** 登録が終われば、あとは質問するだけです。
3. **回答がおかしいときは最初にテーブルを見る。** 正しい文章が入っているかどうかで、「検索を直す」か「モデルを変える」かが決まります。

---
*No.1-RAG — 社内ドキュメント質問応答ツール。アクセス権限や新しいドキュメント登録については管理者にお問い合わせください。*""",
    },
}


def t(key: str, lang: str | None = DEFAULT_LANGUAGE, **kwargs: Any) -> str:
    """Return translated string for key in the requested language."""
    norm = normalize_lang(lang)
    text = TRANSLATIONS.get(norm, TRANSLATIONS[DEFAULT_LANGUAGE]).get(
        key, TRANSLATIONS[DEFAULT_LANGUAGE].get(key, key)
    )
    if kwargs:
        return text.format(**kwargs)
    return text


def get_excel_mode_choices(lang: str | None = DEFAULT_LANGUAGE) -> List[Tuple[str, str]]:
    return [
        (t("excel_mode_auto", lang), "auto"),
        (t("excel_mode_table", lang), "table"),
        (t("excel_mode_procedure", lang), "procedure"),
    ]


def get_image_processing_choices(lang: str | None = DEFAULT_LANGUAGE) -> List[Tuple[str, str]]:
    return [
        (t("image_proc_choice_one", lang), "1枚ずつ処理"),
        (t("image_proc_choice_all", lang), "全画像まとめて処理"),
        (t("image_proc_choice_file", lang), "ファイル単位で処理"),
        (t("image_proc_choice_file_fl", lang), "ファイル単位で処理+最初・最後"),
        (t("image_proc_choice_file_fla", lang), "ファイル単位で処理+最初・最後・前後画像"),
    ]


def get_generate_query_choices(lang: str | None = DEFAULT_LANGUAGE) -> List[Tuple[str, str]]:
    return [
        (t("gen_query_none", lang), "None"),
        (t("gen_query_sub", lang), "Sub-Query"),
        (t("gen_query_fusion", lang), "RAG-Fusion"),
        (t("gen_query_hyde", lang), "HyDE"),
        (t("gen_query_stepback", lang), "Step-Back-Prompting"),
    ]
