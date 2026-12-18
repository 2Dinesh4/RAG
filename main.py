import argparse
import logging
import os
import platform
import re
import socket
import threading
from pathlib import Path
from typing import List, Optional, Tuple

import gradio as gr
import oracledb
import pandas as pd
from dotenv import load_dotenv, find_dotenv
from gradio.themes import GoogleFont
from langchain_core.output_parsers import StrOutputParser
from langchain_core.prompts import ChatPromptTemplate

from my_langchain_community.chat_models import ChatOCIGenAI
from utils.adb_util import _mp_to_df, build_adb_tab
from utils.auth_util import (
    do_auth,
    create_oci_cred as create_oci_cred_util, create_openai_cred,
    create_langfuse_cred, test_oci_cred as test_oci_cred_util
)
from utils.chat_document_util import chat_document as chat_document_util, append_citation as append_citation_util
from utils.chat_util import chat_stream
from utils.cleanup_util import (
    enable_resource_warnings
)
from utils.common_util import get_region
from utils.css_gradio_util import custom_css
from utils.database_util import create_table as create_table_util
from utils.document_conversion_util import (
    convert_excel_to_text_document,
    convert_json_to_text_document,
    convert_pdf_to_markdown,
    convert_word_to_text_document,
    convert_xml_to_text_document,
)
from utils.document_embed_util import embed_save_document_by_unstructured as embed_save_document_util
from utils.document_loader_util import load_document as load_document_util
from utils.document_management_util import (
    search_document as search_document_util, delete_document as delete_document_util,
    get_doc_list as get_doc_list_util, get_server_path as get_server_path_util
)
from utils.document_split_util import (
    reset_document_chunks_result_dataframe,
    split_document_by_unstructured as split_document_util,
    update_document_chunks_result_detail_with_validation
)
from utils.download_util import generate_download_file
from utils.embedding_util import (
    generate_embedding_response
)
from utils.evaluation_util import eval_by_human as eval_by_human_util, eval_by_ragas, reset_eval_by_human_result
from utils.generator_util import generate_unique_id
from utils.i18n_util import (
    DEFAULT_LANGUAGE,
    get_excel_mode_choices,
    get_generate_query_choices,
    get_image_processing_choices,
    t,
)
from utils.image_processing_util import (
    process_single_image_streaming as process_single_image_streaming_util,
    process_image_answers_streaming as process_image_answers_streaming_util
)
from utils.openai_compatible_util import (
    DEFAULT_OPENAI_COMPATIBLE_MODEL,
    OPENAI_COMPATIBLE_MODEL_KEY,
    get_openai_compatible_label,
    get_openai_compatible_llm_name,
    get_openai_compatible_message_label,
    get_openai_compatible_model,
)
from utils.prompts_util import (
    get_sub_query_prompt, get_rag_fusion_prompt, get_hyde_prompt, get_step_back_prompt,
    get_langgpt_rag_prompt, get_llm_evaluation_system_message, get_chat_system_message,
    get_query_generation_prompt, update_langgpt_rag_prompt,
    get_image_qa_prompt, update_image_qa_prompt
)
from utils.query_util import insert_query_result as insert_query_result_util
from utils.text_util import (
    remove_base64_images_from_text
)

# read local .env file
load_dotenv(find_dotenv())


def get_llm_answer_choices():
    return [
        ("oci_xai/grok-4.3", "oci_xai/grok-4.3"),
        ("oci_cohere/command-a", "oci_cohere/command-a"),
        ("oci_meta/llama-4-scout-17b-16e-instruct", "oci_meta/llama-4-scout-17b-16e-instruct"),
        (get_openai_compatible_label(), OPENAI_COMPATIBLE_MODEL_KEY),
    ]


def create_openai_compatible_cred(
        openai_cred_base_url,
        openai_cred_api_key,
        openai_cred_model,
        openai_cred_project,
        chat_llm_answer_checkbox,
        rag_llm_answer_checkbox,
        lang: str = DEFAULT_LANGUAGE,
):
    base_url, api_key, model, project = create_openai_cred(
        openai_cred_base_url,
        openai_cred_api_key,
        openai_cred_model,
        openai_cred_project,
        lang=lang,
    )
    choices = get_llm_answer_choices()
    chat_openai_visible = OPENAI_COMPATIBLE_MODEL_KEY in (chat_llm_answer_checkbox or [])
    rag_openai_visible = OPENAI_COMPATIBLE_MODEL_KEY in (rag_llm_answer_checkbox or [])
    msg_label = get_openai_compatible_message_label(lang)
    return (
        base_url,
        api_key,
        model,
        project,
        gr.CheckboxGroup(choices=choices, value=chat_llm_answer_checkbox or []),
        gr.CheckboxGroup(choices=choices, value=rag_llm_answer_checkbox or []),
        gr.Accordion(label=msg_label, visible=chat_openai_visible),
        gr.Accordion(label=msg_label, visible=rag_openai_visible),
        get_openai_compatible_llm_name(),
    )

DEFAULT_COLLECTION_NAME = os.environ["DEFAULT_COLLECTION_NAME"]

# ログ設定
logging.basicConfig(level=logging.WARNING)
logger = logging.getLogger(__name__)

if platform.system() == 'Linux':
    os.environ.pop("TNS_ADMIN", None)
    lib_dir = os.environ.get("ORACLE_CLIENT_LIB_DIR", "/u01/aipoc/instantclient_23_26")
    config_dir = str(Path(lib_dir) / "network" / "admin")
    Path(config_dir).mkdir(parents=True, exist_ok=True)
    logger.info(f"Initializing Oracle client lib_dir={lib_dir}, config_dir={config_dir}")
    oracledb.init_oracle_client(lib_dir=lib_dir, config_dir=config_dir)


class LazyPool:
    """Create the Oracle pool only when database work is actually requested."""

    def __init__(self, **kwargs):
        self._pool = None
        self._kwargs = kwargs
        self._lock = threading.RLock()

    def _ensure(self):
        with self._lock:
            if self._pool is None:
                dsn = self._kwargs.get("dsn")
                if not dsn or not str(dsn).strip():
                    logger.warning("DSN is empty; skip creating DB connection pool")
                    raise RuntimeError("ORACLE_23AI_CONNECTION_STRING is not set")
                if str(os.environ.get("DB_CONNECT_PRECHECK_ENABLED", "false")).lower() in ("1", "true", "yes"):
                    try:
                        self._precheck_connectivity()
                    except socket.gaierror as e:
                        logger.warning(f"DB connectivity precheck name resolution failed: {e}")
                    except Exception as e:
                        logger.warning(f"DB connectivity precheck failed: {e}")
                logger.info("Creating DB connection pool")
                self._pool = oracledb.create_pool(**self._kwargs)

    def _precheck_connectivity(self):
        dsn = str(self._kwargs.get("dsn") or "")
        host = None
        port = None
        try:
            after = dsn.split("@", 1)[1] if "@" in dsn else dsn
            hp = after.split("/")[0]
            parts = hp.split(":")
            host = parts[0] if parts else None
            if len(parts) > 1:
                port = int(parts[1])
        except Exception as e:
            logger.error(f"_precheck_connectivity dsn parse error: {e}")
        timeout = float(os.environ.get("DB_CONNECT_PRECHECK_TIMEOUT", "3") or "3")
        if host:
            with socket.create_connection((host, port or 1521), timeout=timeout):
                pass

    def acquire(self):
        self._ensure()
        try:
            conn = self._pool.acquire()
            try:
                conn.ping()
            except Exception as e:
                logger.error(f"conn.ping failed, resetting pool: {e}")
                try:
                    conn.close()
                except Exception as close_error:
                    logger.error(f"conn.close error: {close_error}")
                self.reset()
                conn = self._pool.acquire()
                conn.ping()
            return conn
        except Exception as e:
            logger.error(f"acquire failed, resetting pool: {e}")
            self.reset()
            conn = self._pool.acquire()
            conn.ping()
            return conn

    def close(self):
        with self._lock:
            if self._pool is not None:
                try:
                    self._pool.close()
                finally:
                    self._pool = None

    def reset(self):
        with self._lock:
            if self._pool is not None:
                try:
                    self._pool.close()
                except Exception as e:
                    logger.error(f"pool.close error: {e}")
            self._pool = None
            logger.info("Recreating DB connection pool")
            self._pool = oracledb.create_pool(**self._kwargs)

    def warmup(self, sessions: int = 1, test_query: Optional[str] = "SELECT 1 FROM DUAL"):
        self._ensure()
        for _ in range(max(1, int(sessions or 1))):
            with self.acquire() as conn:
                if test_query:
                    with conn.cursor() as cursor:
                        cursor.execute(test_query)
                        _ = cursor.fetchmany(size=1)

    def healthy(self) -> bool:
        try:
            with self.acquire() as conn:
                with conn.cursor() as cursor:
                    cursor.execute("SELECT 1 FROM DUAL")
                    _ = cursor.fetchmany(size=1)
            return True
        except Exception as e:
            logger.error(f"healthy check failed: {e}")
            return False

    def __getattr__(self, name):
        self._ensure()
        return getattr(self._pool, name)


pool = LazyPool(
    dsn=os.environ.get("ORACLE_23AI_CONNECTION_STRING", ""),
    min=0,
    max=20,
    increment=2,
    timeout=30,
    getmode=oracledb.POOL_GETMODE_WAIT,
)


def check_database_pool_health():
    """
    データベース接続プールの健康状態をチェックするためのラッパー関数
    """
    from utils.system_util import check_database_pool_health as check_db_health
    return check_db_health(pool)


def get_doc_list() -> List[Tuple[str, str]]:
    """
    データベースからドキュメントリストを取得するためのラッパー関数
    """
    return get_doc_list_util(pool, DEFAULT_COLLECTION_NAME)


def refresh_doc_list():
    doc_list = get_doc_list()
    return (
        gr.Radio(choices=doc_list, value=None),
        gr.CheckboxGroup(choices=doc_list, value=[]),
        gr.CheckboxGroup(choices=doc_list, value=[])
    )


def get_server_path(doc_id: str) -> str:
    """
    ドキュメントIDからサーバーパスを取得するためのラッパー関数
    """
    return get_server_path_util(pool, DEFAULT_COLLECTION_NAME, doc_id)


def set_chat_llm_answer(llm_answer_checkbox):
    oci_xai_grok_4_answer_visible = False
    oci_cohere_command_a_answer_visible = False
    oci_meta_llama_4_scout_answer_visible = False
    openai_compatible_answer_visible = False
    if "oci_xai/grok-4.3" in llm_answer_checkbox:
        oci_xai_grok_4_answer_visible = True
    if "oci_cohere/command-a" in llm_answer_checkbox:
        oci_cohere_command_a_answer_visible = True
    if "oci_meta/llama-4-scout-17b-16e-instruct" in llm_answer_checkbox:
        oci_meta_llama_4_scout_answer_visible = True
    if OPENAI_COMPATIBLE_MODEL_KEY in llm_answer_checkbox:
        openai_compatible_answer_visible = True
    return (
        gr.Accordion(visible=oci_xai_grok_4_answer_visible),
        gr.Accordion(visible=oci_cohere_command_a_answer_visible),
        gr.Accordion(visible=oci_meta_llama_4_scout_answer_visible),
        gr.Accordion(visible=openai_compatible_answer_visible)
    )


def set_chat_llm_evaluation(llm_evaluation_checkbox):
    oci_xai_grok_4_evaluation_visible = False
    oci_cohere_command_a_evaluation_visible = False
    oci_meta_llama_4_scout_evaluation_visible = False
    openai_compatible_evaluation_visible = False
    if llm_evaluation_checkbox:
        oci_xai_grok_4_evaluation_visible = True
        oci_cohere_command_a_evaluation_visible = True
        oci_meta_llama_4_scout_evaluation_visible = True
        openai_compatible_evaluation_visible = True
    return (
        gr.Accordion(visible=oci_xai_grok_4_evaluation_visible),
        gr.Accordion(visible=oci_cohere_command_a_evaluation_visible),
        gr.Accordion(visible=oci_meta_llama_4_scout_evaluation_visible),
        gr.Accordion(visible=openai_compatible_evaluation_visible),
    )


def set_image_answer_visibility(llm_answer_checkbox, use_image):
    """
    Vision 回答の可視性を制御する関数
    選択されたLLMモデルと「画像を使って回答」の状態に基づいて、
    対象のモデルのVision 回答Accordionの可視性を決定する
    """
    oci_xai_grok_4_image_visible = False
    oci_meta_llama_4_scout_image_visible = False
    openai_compatible_image_visible = False

    # 画像を使って回答がオンで、かつ対応するモデルが選択されている場合のみ表示
    if use_image:
        if "oci_xai/grok-4.3" in llm_answer_checkbox:
            oci_xai_grok_4_image_visible = True
        if "oci_meta/llama-4-scout-17b-16e-instruct" in llm_answer_checkbox:
            oci_meta_llama_4_scout_image_visible = True
        if OPENAI_COMPATIBLE_MODEL_KEY in llm_answer_checkbox:
            openai_compatible_image_visible = True

    return (
        gr.Accordion(visible=oci_xai_grok_4_image_visible),
        gr.Accordion(visible=oci_meta_llama_4_scout_image_visible),
        gr.Accordion(visible=openai_compatible_image_visible)
    )


def reset_all_llm_messages():
    """
    すべてのLLMメッセージをリセットする
    """
    return (
        gr.Markdown(value=""),  # tab_chat_document_oci_xai_grok_4_answer_text
        gr.Markdown(value=""),  # tab_chat_document_oci_cohere_command_a_answer_text
        gr.Markdown(value=""),  # tab_chat_document_oci_meta_llama_4_scout_answer_text
        gr.Markdown(value="")  # tab_chat_document_openai_compatible_answer_text
    )


def reset_image_answers():
    """
    Vision 回答をリセットする
    """
    return (
        gr.Markdown(value=""),  # tab_chat_document_oci_xai_grok_4_image_answer_text
        gr.Markdown(value=""),  # tab_chat_document_oci_meta_llama_4_scout_image_answer_text
        gr.Markdown(value=""),  # tab_chat_document_openai_compatible_image_answer_text
    )


def reset_llm_evaluations():
    """
    LLM評価をリセットする
    """
    return (
        gr.Markdown(value=""),  # tab_chat_document_oci_xai_grok_4_evaluation_text
        gr.Markdown(value=""),  # tab_chat_document_oci_cohere_command_a_evaluation_text
        gr.Markdown(value=""),  # tab_chat_document_oci_meta_llama_4_scout_evaluation_text
        gr.Markdown(value=""),  # tab_chat_document_openai_compatible_evaluation_text
    )


def create_oci_cred(user_ocid, tenancy_ocid, fingerprint, private_key_file, region, lang: str = DEFAULT_LANGUAGE):
    """
    OCI認証情報を設定するためのラッパー関数
    """
    return create_oci_cred_util(user_ocid, tenancy_ocid, fingerprint, private_key_file, region, pool, lang=lang)


def test_oci_cred(test_query_text):
    """
    OCI認証情報をテストするためのラッパー関数
    """
    return test_oci_cred_util(test_query_text, pool)


def create_table(lang: str = DEFAULT_LANGUAGE):
    """
    Wrapper function for creating database tables using the utility function
    """
    output_sql_text = create_table_util(pool, DEFAULT_COLLECTION_NAME)
    gr.Info(t("create_table_done_info", lang))
    return gr.Accordion(), gr.Textbox(value=output_sql_text.strip())


def load_document(file_path, server_directory, document_metadata, lang: str = DEFAULT_LANGUAGE):
    """
    ドキュメントファイルを読み込み、処理してデータベースに保存する

    この関数は utils.document_loader_util モジュールの関数を呼び出すラッパー関数です。
    """
    return load_document_util(
        file_path, server_directory, document_metadata,
        pool, DEFAULT_COLLECTION_NAME, generate_unique_id,
        lang=lang,
    )


def reset_document_chunks_result_detail():
    return (
        gr.Textbox(value=""),
        gr.Textbox(value="")
    )


def split_document_by_unstructured(doc_id, chunks_by, chunks_max_size,
                                   chunks_overlap_size,
                                   chunks_split_by, chunks_split_by_custom,
                                   chunks_language, chunks_normalize,
                                   chunks_normalize_options,
                                   lang: str = DEFAULT_LANGUAGE):
    """
    unstructured形式のドキュメントを分割し、チャンクをデータベースに保存する

    この関数は utils.document_split_util モジュールの関数を呼び出すラッパー関数です。
    """
    return split_document_util(
        doc_id, chunks_by, chunks_max_size,
        chunks_overlap_size, chunks_split_by, chunks_split_by_custom,
        chunks_language, chunks_normalize, chunks_normalize_options,
        pool, DEFAULT_COLLECTION_NAME, get_server_path, generate_embedding_response,
        lang=lang,
    )


def on_select_split_document_chunks_result(evt: gr.SelectData, df: pd.DataFrame):
    """
    分割ドキュメントチャンク結果の選択イベントハンドラー

    この関数は utils.document_split_util モジュールの関数を呼び出すラッパー関数です。
    """
    print("on_select_split_document_chunks_result() start...")
    selected_index = evt.index[0]  # 選択された行のインデックスを取得
    selected_row = df.iloc[selected_index]  # 選択された行のすべてのデータを取得
    return selected_row['CHUNK_ID'], \
        selected_row['CHUNK_DATA']


def update_document_chunks_result_detail(doc_id, df: pd.DataFrame, chunk_id, chunk_data, lang: str = DEFAULT_LANGUAGE):
    """
    ドキュメントチャンク結果詳細を更新する

    この関数は utils.document_split_util モジュールの関数を呼び出すラッパー関数です。
    """
    return update_document_chunks_result_detail_with_validation(
        doc_id, df, chunk_id, chunk_data,
        pool, DEFAULT_COLLECTION_NAME, generate_embedding_response,
        lang=lang,
    )


def embed_save_document_by_unstructured(doc_id, chunks_by, chunks_max_size,
                                        chunks_overlap_size,
                                        chunks_split_by, chunks_split_by_custom,
                                        chunks_language, chunks_normalize,
                                        chunks_normalize_options,
                                        lang: str = DEFAULT_LANGUAGE):
    """
    unstructured形式のドキュメントに対して埋め込みベクトルを生成し、データベースに保存する

    この関数は utils.document_embed_util モジュールの関数を呼び出すラッパー関数です。
    """
    return embed_save_document_util(
        doc_id, chunks_by, chunks_max_size,
        chunks_overlap_size, chunks_split_by, chunks_split_by_custom,
        chunks_language, chunks_normalize, chunks_normalize_options,
        pool, DEFAULT_COLLECTION_NAME, get_server_path,
        lang=lang,
    )


def generate_query(query_text, generate_query_radio, lang: str = DEFAULT_LANGUAGE):
    has_error = False
    if not query_text:
        has_error = True
        gr.Warning(t("warn_enter_query", lang))
    if has_error:
        return gr.Textbox(value=""), gr.Textbox(value=""), gr.Textbox(value="")

    generate_query1 = ""
    generate_query2 = ""
    generate_query3 = ""

    if generate_query_radio == "None":
        return gr.Textbox(value=generate_query1), gr.Textbox(value=generate_query2), gr.Textbox(value=generate_query3)

    region = get_region()
    # if region == "us-chicago-1":
    #     chat_llm = ChatOCIGenAI(
    #         model_id="xai.grok-4.3",
    #         provider="xai",
    #         service_endpoint=f"https://inference.generativeai.{region}.oci.oraclecloud.com",
    #         compartment_id=os.environ["OCI_COMPARTMENT_OCID"],
    #         model_kwargs={"temperature": 0.0, "top_p": 1.0, "seed": 42, "max_tokens": 2048},
    #     )
    # else:
    chat_llm = ChatOCIGenAI(
        model_id="cohere.command-a-03-2025",
        provider="cohere",
        service_endpoint=f"https://inference.generativeai.{region}.oci.oraclecloud.com",
        compartment_id=os.environ["OCI_COMPARTMENT_OCID"],
        model_kwargs={"temperature": 0.0, "top_p": 1.0, "seed": 42, "max_tokens": 600},
    )

    # RAG-Fusion
    if generate_query_radio == "Sub-Query":
        # v1
        # sub_query_prompt = ChatPromptTemplate.from_messages([
        #     ("system",
        #      """
        #      You are an advanced assistant that specializes in breaking down complex, multifaceted input queries into more manageable sub-queries.
        #      This approach allows for each aspect of the query to be explored in depth, facilitating a comprehensive and nuanced response.
        #      Your task is to dissect the given query into its constituent elements and generate targeted sub-queries that can each be researched or answered individually,
        #      ensuring that the final response holistically addresses all components of the original query.
        #      """),
        #     ("user",
        #      "Decompose the following query into targeted sub-queries that can be individually explored: {original_query} \n OUTPUT (2 queries): )")
        # ])
        # v2
        sub_query_prompt = ChatPromptTemplate.from_messages([
            ("system", get_sub_query_prompt()),
            ("user", get_query_generation_prompt("Sub-Query", "{original_query}"))
        ])

        generate_sub_queries_chain = (
                sub_query_prompt | chat_llm | StrOutputParser() | (lambda x: x.split("\n"))
        )
        sub_queries = generate_sub_queries_chain.invoke({"original_query": query_text})
        print(f"{sub_queries=}")

        if isinstance(sub_queries, list):
            try:
                generate_query1 = re.sub(r'^1\. ', '', sub_queries[0])
            except (IndexError, TypeError):
                generate_query1 = ""
            try:
                generate_query2 = re.sub(r'^2\. ', '', sub_queries[1])
            except (IndexError, TypeError):
                generate_query2 = ""
            try:
                generate_query3 = re.sub(r'^3\. ', '', sub_queries[2])
            except (IndexError, TypeError):
                generate_query3 = ""
    elif generate_query_radio == "RAG-Fusion":
        # v1
        # rag_fusion_prompt = ChatPromptTemplate.from_messages([
        #     ("system",
        #      "You are a helpful assistant that generates multiple similary search queries based on a single input query."),
        #     ("user", "Generate multiple search queries related to: {original_query} \n OUTPUT (2 queries):")
        # ])
        # v2
        rag_fusion_prompt = ChatPromptTemplate.from_messages([
            ("system", get_rag_fusion_prompt()),
            ("user", get_query_generation_prompt("RAG-Fusion", "{original_query}"))
        ])

        generate_rag_fusion_queries_chain = (
                rag_fusion_prompt | chat_llm | StrOutputParser() | (lambda x: x.split("\n"))
        )
        rag_fusion_queries = generate_rag_fusion_queries_chain.invoke({"original_query": query_text})
        print(f"{rag_fusion_queries=}")

        if isinstance(rag_fusion_queries, list):
            try:
                generate_query1 = re.sub(r'^1\. ', '', rag_fusion_queries[0])
            except (IndexError, TypeError):
                generate_query1 = ""
            try:
                generate_query2 = re.sub(r'^2\. ', '', rag_fusion_queries[1])
            except (IndexError, TypeError):
                generate_query2 = ""
            try:
                generate_query3 = re.sub(r'^3\. ', '', rag_fusion_queries[2])
            except (IndexError, TypeError):
                generate_query3 = ""
    elif generate_query_radio == "HyDE":
        hyde_prompt = ChatPromptTemplate.from_messages([
            ("system", get_hyde_prompt()),
            ("user", get_query_generation_prompt("HyDE", "{original_query}"))
        ])

        generate_hyde_answers_chain = (
                hyde_prompt | chat_llm | StrOutputParser() | (lambda x: x.split("\n"))
        )
        hyde_answers = generate_hyde_answers_chain.invoke({"original_query": query_text})
        print(f"{hyde_answers=}")

        if isinstance(hyde_answers, list):
            try:
                generate_query1 = re.sub(r'^1\. ', '', hyde_answers[0])
            except (IndexError, TypeError):
                generate_query1 = ""
            try:
                generate_query2 = re.sub(r'^2\. ', '', hyde_answers[1])
            except (IndexError, TypeError):
                generate_query2 = ""
            try:
                generate_query3 = re.sub(r'^3\. ', '', hyde_answers[2])
            except (IndexError, TypeError):
                generate_query3 = ""
    elif generate_query_radio == "Step-Back-Prompting":
        step_back_prompt = ChatPromptTemplate.from_messages([
            ("system", get_step_back_prompt()),
            ("user", get_query_generation_prompt("Step-Back-Prompting", "{original_query}"))
        ])

        generate_step_back_queries_chain = (
                step_back_prompt | chat_llm | StrOutputParser() | (lambda x: x.split("\n"))
        )
        step_back_queries = generate_step_back_queries_chain.invoke({"original_query": query_text})
        print(f"{step_back_queries=}")

        if isinstance(step_back_queries, list):
            try:
                generate_query1 = re.sub(r'^1\. ', '', step_back_queries[0])
            except (IndexError, TypeError):
                generate_query1 = ""
            try:
                generate_query2 = re.sub(r'^2\. ', '', step_back_queries[1])
            except (IndexError, TypeError):
                generate_query2 = ""
            try:
                generate_query3 = re.sub(r'^3\. ', '', step_back_queries[2])
            except (IndexError, TypeError):
                generate_query3 = ""
    elif generate_query_radio == "Customized-Multi-Step-Query":
        region = get_region()
        select_multi_step_query_sql = f"""
                SELECT json_value(dc.cmetadata, '$.file_name') name, de.embed_id embed_id, de.embed_data embed_data, de.doc_id doc_id
                FROM {DEFAULT_COLLECTION_NAME}_embedding de, {DEFAULT_COLLECTION_NAME}_collection dc
                WHERE de.doc_id = dc.id
                ORDER BY vector_distance(de.embed_vector , (
                        SELECT to_vector(et.embed_vector) embed_vector
                        FROM
                            dbms_vector_chain.utl_to_embeddings(:query_text, JSON('{{"provider": "ocigenai", "credential_name": "OCI_CRED", "url": "https://inference.generativeai.{region}.oci.oraclecloud.com/20231130/actions/embedText", "model": "cohere.embed-v4.0"}}')) t,
                            JSON_TABLE ( t.column_value, '$[*]'
                                    COLUMNS (
                                        embed_id NUMBER PATH '$.embed_id',
                                        embed_data VARCHAR2 ( 4000 ) PATH '$.embed_data',
                                        embed_vector CLOB PATH '$.embed_vector'
                                    )
                                )
                            et), COSINE)
            """
        select_multi_step_query_sql += "FETCH FIRST 3 ROWS ONLY"
        # Prepare parameters for SQL execution
        multi_step_query_params = {
            "query_text": query_text
        }

        # For debugging: Print the final SQL command.
        # Assuming complete_sql is your SQL string with placeholders like :extend_around_chunk_size, :doc_ids, etc.
        query_sql_output = select_multi_step_query_sql

        # Manually replace placeholders with parameter values for debugging
        for key, value in multi_step_query_params.items():
            placeholder = f":{key}"
            # For the purpose of display, ensure the value is properly quoted if it's a string
            display_value = f"'{value}'" if isinstance(value, str) else str(value)
            query_sql_output = query_sql_output.replace(placeholder, display_value)

        # Now query_sql_output contains the SQL command with parameter values inserted
        print(f"\nQUERY_SQL_OUTPUT:\n{query_sql_output}")
        with pool.acquire() as conn:
            with conn.cursor() as cursor:
                cursor.execute(select_multi_step_query_sql, multi_step_query_params)
                multi_step_queries = []
                for row in cursor:
                    # print(f"row: {row}")
                    multi_step_queries.append(row[2])
                print(f"{multi_step_queries=}")

        if isinstance(multi_step_queries, list):
            generate_query1 = multi_step_queries[0]
            generate_query2 = multi_step_queries[1]
            generate_query3 = multi_step_queries[2]

    return (
        gr.Textbox(value=generate_query1),
        gr.Textbox(value=generate_query2),
        gr.Textbox(value=generate_query3)
    )


def search_document(
        reranker_model_radio_input,
        reranker_top_k_slider_input,
        reranker_threshold_slider_input,
        threshold_value_slider_input,
        top_k_slider_input,
        doc_id_all_checkbox_input,
        doc_id_checkbox_group_input,
        text_search_checkbox_input,
        text_search_k_slider_input,
        document_metadata_text_input,
        query_text_input,
        sub_query1_text_input,
        sub_query2_text_input,
        sub_query3_text_input,
        partition_by_k_slider_input,
        answer_by_one_checkbox_input,
        extend_first_chunk_size_input,
        extend_around_chunk_size_input,
        use_image,
        lang: str = DEFAULT_LANGUAGE,
):
    """
    類似度検索を使用して質問に関連する分割を取得するためのラッパー関数
    """
    return search_document_util(
        pool,
        DEFAULT_COLLECTION_NAME,
        reranker_model_radio_input,
        reranker_top_k_slider_input,
        reranker_threshold_slider_input,
        threshold_value_slider_input,
        top_k_slider_input,
        doc_id_all_checkbox_input,
        doc_id_checkbox_group_input,
        text_search_checkbox_input,
        text_search_k_slider_input,
        document_metadata_text_input,
        query_text_input,
        sub_query1_text_input,
        sub_query2_text_input,
        sub_query3_text_input,
        partition_by_k_slider_input,
        answer_by_one_checkbox_input,
        extend_first_chunk_size_input,
        extend_around_chunk_size_input,
        use_image,
        lang=lang,
    )


async def chat_document(
        search_result,
        llm_answer_checkbox,
        include_citation,
        include_current_time,
        use_image,
        query_text,
        doc_id_all_checkbox_input,
        doc_id_checkbox_group_input,
        rag_prompt_template,
        lang: str = DEFAULT_LANGUAGE,
):
    """
    検索結果を使用してLLMとチャットするためのラッパー関数
    """
    async for result in chat_document_util(
            search_result,
            llm_answer_checkbox,
            include_citation,
            include_current_time,
            use_image,
            query_text,
            doc_id_all_checkbox_input,
            doc_id_checkbox_group_input,
            rag_prompt_template,
            lang=lang,
    ):
        yield result


async def append_citation(
        search_result,
        llm_answer_checkbox,
        include_citation,
        use_image,
        query_text,
        doc_id_all_checkbox_input,
        doc_id_checkbox_group_input,
        oci_xai_grok_4_answer_text,
        oci_cohere_command_a_answer_text,
        oci_meta_llama_4_scout_answer_text,
        openai_compatible_answer_text,
        lang: str = DEFAULT_LANGUAGE,
):
    """
    LLMの回答に引用情報を追加するためのラッパー関数
    """
    async for result in append_citation_util(
            search_result,
            llm_answer_checkbox,
            include_citation,
            use_image,
            query_text,
            doc_id_all_checkbox_input,
            doc_id_checkbox_group_input,
            oci_xai_grok_4_answer_text,
            oci_cohere_command_a_answer_text,
            oci_meta_llama_4_scout_answer_text,
            openai_compatible_answer_text,
            lang=lang,
    ):
        yield result


async def process_single_image_streaming(image_url, query_text, llm_answer_checkbox_group, target_models, image_index,
                                         doc_id, img_id, custom_image_prompt=None, lang: str = DEFAULT_LANGUAGE):
    """
    単一画像を選択されたLLMモデルで処理し、ストリーミング形式で回答を返すためのラッパー関数
    """
    async for result in process_single_image_streaming_util(
            image_url, query_text, llm_answer_checkbox_group, target_models, image_index,
            doc_id, img_id, custom_image_prompt, lang=lang
    ):
        yield result


async def process_image_answers_streaming(
        search_result,
        use_image,
        single_image_processing,
        llm_answer_checkbox_group,
        query_text,
        oci_xai_grok_4_image_answer_text,
        oci_meta_llama_4_scout_image_answer_text,
        openai_compatible_image_answer_text,
        image_limit_k=5,
        custom_image_prompt=None,
        lang: str = DEFAULT_LANGUAGE,
):
    """
    Vision 回答がオンの場合、検索結果から画像データを取得し、
    選択されたVisionモデルで画像処理を行い、ストリーミング形式で回答を出力するためのラッパー関数
    """
    async for result in process_image_answers_streaming_util(
            pool,
            DEFAULT_COLLECTION_NAME,
            search_result,
            use_image,
            single_image_processing,
            llm_answer_checkbox_group,
            query_text,
            oci_xai_grok_4_image_answer_text,
            oci_meta_llama_4_scout_image_answer_text,
            openai_compatible_image_answer_text,
            image_limit_k,
            custom_image_prompt,
            lang=lang,
    ):
        yield result


def set_query_id_state():
    print("in set_query_id_state() start...")
    return generate_unique_id("query_")


def eval_by_human(query_id, llm_name, human_evaluation_result, user_comment):
    """
    人間評価のラッパー関数
    """
    return eval_by_human_util(query_id, llm_name, human_evaluation_result, user_comment, pool)


def generate_eval_result_file(lang: str = DEFAULT_LANGUAGE):
    print("in generate_eval_result_file() start...")

    with pool.acquire() as conn:
        with conn.cursor() as cursor:
            select_sql = """
                         SELECT r.query_id,
                                r.query,
                                r.standard_answer,
                                r.sql,
                                f.llm_name,
                                f.llm_answer,
                                f.vlm_answer,
                                f.ragas_evaluation_result,
                                f.human_evaluation_result,
                                f.user_comment,
                                TO_CHAR(r.created_date, 'YYYY-MM-DD HH24:MI:SS') AS created_date
                         FROM RAG_QA_RESULT r
                                  LEFT JOIN
                              RAG_QA_FEEDBACK f
                              ON
                                  r.query_id = f.query_id \
                         """

            cursor.execute(select_sql)

            # 列名を取得
            columns = [col[0] for col in cursor.description]

            # データを取得
            data = cursor.fetchall()

            print(f"{columns=}")

            # データをDataFrameに変換
            result_df = pd.DataFrame(data, columns=columns)

            print(f"{result_df=}")

            col_vision = t("col_vision_answer", lang)
            col_created = t("col_created_date", lang)

            # 列名を選択言語に変更
            result_df.rename(columns={
                'QUERY_ID': t("col_query_id", lang),
                'QUERY': t("col_query", lang),
                'STANDARD_ANSWER': t("col_standard_answer", lang),
                'SQL': t("col_used_sql", lang),
                'LLM_NAME': t("col_llm_model", lang),
                'LLM_ANSWER': t("col_llm_message", lang),
                'VLM_ANSWER': col_vision,
                'RAGAS_EVALUATION_RESULT': t("col_llm_eval_result", lang),
                'HUMAN_EVALUATION_RESULT': t("col_human_eval_result", lang),
                'USER_COMMENT': t("col_human_comment", lang),
                'CREATED_DATE': col_created,
            }, inplace=True)

            print(f"{result_df=}")

            # 必要に応じてcreated_date列をdatetime型に変換
            result_df[col_created] = pd.to_datetime(result_df[col_created], format='%Y-%m-%d %H:%M:%S')

            # Vision回答からbase64画像情報を削除
            if col_vision in result_df.columns:
                result_df[col_vision] = result_df[col_vision].apply(
                    lambda x: remove_base64_images_from_text(x) if pd.notna(x) else x
                )

            # ファイルパスを定義
            filepath = '/tmp/evaluation_result.xlsx'

            # ExcelWriterを使用して複数のDataFrameを異なるシートに書き込み
            with pd.ExcelWriter(filepath) as writer:
                result_df.to_excel(writer, sheet_name='Sheet1', index=False)

            print(f"Excelファイルが {filepath} に保存されました")
            gr.Info(t("info_eval_report_generated", lang))
            return gr.DownloadButton(value=filepath, visible=True)


def insert_query_result(
        search_result,
        query_id,
        query,
        doc_id_all_checkbox_input,
        doc_id_checkbox_group_input,
        sql,
        llm_answer_checkbox_group,
        llm_evaluation_checkbox,
        standard_answer_text,
        oci_xai_grok_4_response,
        oci_cohere_command_a_response,
        oci_meta_llama_4_scout_response,
        openai_compatible_response,
        oci_xai_grok_4_evaluation,
        oci_cohere_command_a_evaluation,
        oci_meta_llama_4_scout_evaluation,
        openai_compatible_evaluation,
        oci_xai_grok_4_image_response,
        oci_meta_llama_4_scout_image_response,
        openai_compatible_image_response,
):
    """
    クエリ結果をデータベースに挿入するためのラッパー関数
    """
    insert_query_result_util(
        pool,
        search_result,
        query_id,
        query,
        doc_id_all_checkbox_input,
        doc_id_checkbox_group_input,
        sql,
        llm_answer_checkbox_group,
        llm_evaluation_checkbox,
        standard_answer_text,
        oci_xai_grok_4_response,
        oci_cohere_command_a_response,
        oci_meta_llama_4_scout_response,
        openai_compatible_response,
        oci_xai_grok_4_evaluation,
        oci_cohere_command_a_evaluation,
        oci_meta_llama_4_scout_evaluation,
        openai_compatible_evaluation,
        oci_xai_grok_4_image_response,
        oci_meta_llama_4_scout_image_response,
        openai_compatible_image_response,
    )


def delete_document(server_directory, doc_ids, lang: str = DEFAULT_LANGUAGE):
    """
    指定されたドキュメントを削除するためのラッパー関数
    """
    return delete_document_util(pool, DEFAULT_COLLECTION_NAME, server_directory, doc_ids, lang=lang)


theme = gr.themes.Default(
    spacing_size="sm",
    font=[GoogleFont(name="Noto Sans JP"), GoogleFont(name="Noto Sans SC"), GoogleFont(name="Roboto")]
).set()

with gr.Blocks(css=custom_css, theme=theme) as app:
    lang_state = gr.State(value="en")
    guide_open_state = gr.State(value=False)

    with gr.Column(visible=False, elem_classes="user_guide_modal") as user_guide_modal:
        with gr.Column(elem_classes="user_guide_card"):
            with gr.Row(elem_classes="user_guide_topbar"):
                with gr.Column(scale=2, min_width=240, elem_classes="user_guide_title_col"):
                    guide_title_md = gr.Markdown(
                        value=t("guide_title", DEFAULT_LANGUAGE),
                        elem_classes="user_guide_title",
                    )
                with gr.Column(scale=1, min_width=280, elem_classes="user_guide_actions_col"):
                    with gr.Row(elem_classes="user_guide_actions"):
                        guide_en_btn = gr.Button(
                            value="English",
                            variant="primary",
                            size="sm",
                            elem_classes=["lang_btn", "lang_btn_active"],
                        )
                        guide_ja_btn = gr.Button(
                            value="日本語",
                            variant="secondary",
                            size="sm",
                            elem_classes=["lang_btn"],
                        )
                        guide_close_btn = gr.Button(
                            value=t("guide_back_btn", DEFAULT_LANGUAGE),
                            variant="secondary",
                            size="sm",
                            elem_classes=["guide_close_btn"],
                        )
            guide_body_md = gr.Markdown(
                value=t("guide_body", DEFAULT_LANGUAGE),
                elem_classes="user_guide_body",
            )
            with gr.Row(elem_classes="user_guide_footer"):
                guide_bottom_close_btn = gr.Button(
                    value=t("guide_back_btn", DEFAULT_LANGUAGE),
                    variant="secondary",
                    size="sm",
                    elem_classes=["guide_close_btn"],
                )

    with gr.Row(elem_classes="header_top_row"):
        with gr.Column(scale=1, min_width=240, elem_classes="header_spacer_col"):
            pass
        with gr.Column(scale=2, elem_classes="header_title_col"):
            app_title_md = gr.Markdown(value=t("app_title", DEFAULT_LANGUAGE), elem_classes="main_Header")
        with gr.Column(scale=1, min_width=240, elem_classes="header_lang_col"):
            with gr.Row(elem_classes="top_lang_bar"):
                lang_en_btn = gr.Button(
                    value="English",
                    variant="primary",
                    size="sm",
                    elem_classes=["lang_btn", "lang_btn_active"],
                )
                lang_ja_btn = gr.Button(
                    value="日本語",
                    variant="secondary",
                    size="sm",
                    elem_classes=["lang_btn"],
                )
                lang_help_btn = gr.Button(
                    value="?",
                    variant="secondary",
                    size="sm",
                    elem_classes="help_circle_btn",
                )

    app_subtitle_md = gr.Markdown(
        value=t("app_subtitle", DEFAULT_LANGUAGE),
        elem_classes="sub_Header",
    )

    query_id_state = gr.State()
    openai_compatible_llm_name_state = gr.State(value=get_openai_compatible_llm_name())

    with gr.Tabs() as tabs:
        with gr.TabItem(label=t("tab_setting", DEFAULT_LANGUAGE)) as tab_setting:
            with gr.TabItem(label=t("tab_create_oci_cred", DEFAULT_LANGUAGE)) as tab_create_oci_cred:
                with gr.Accordion(label=t("used_sql", DEFAULT_LANGUAGE), open=False) as tab_create_oci_cred_sql_accordion:
                    tab_create_oci_cred_sql_text = gr.Textbox(
                        label="SQL",
                        show_label=False,
                        lines=25,
                        max_lines=50,
                        autoscroll=False,
                        interactive=False,
                        show_copy_button=True
                    )
                with gr.Row():
                    with gr.Column():
                        tab_create_oci_cred_user_ocid_text = gr.Textbox(
                            label="User OCID*",
                            lines=1,
                            interactive=True
                        )
                with gr.Row():
                    with gr.Column():
                        tab_create_oci_cred_tenancy_ocid_text = gr.Textbox(
                            label="Tenancy OCID*",
                            lines=1,
                            interactive=True
                        )
                with gr.Row():
                    with gr.Column():
                        tab_create_oci_cred_fingerprint_text = gr.Textbox(
                            label="Fingerprint*",
                            lines=1,
                            interactive=True
                        )
                with gr.Row():
                    with gr.Column():
                        tab_create_oci_cred_private_key_file = gr.File(
                            label="Private Key*",
                            file_types=[".pem"],
                            type="filepath",
                            interactive=True
                        )
                with gr.Row():
                    with gr.Column():
                        tab_create_oci_cred_region_text = gr.Dropdown(
                            choices=["ap-osaka-1", "us-chicago-1"],
                            label="Region*",
                            interactive=True,
                            value="ap-osaka-1",
                        )
                with gr.Row():
                    with gr.Column():
                        tab_create_oci_clear_button = gr.ClearButton(value=t("clear", DEFAULT_LANGUAGE))
                    with gr.Column():
                        tab_create_oci_cred_button = gr.Button(value=t("configure_reconfigure", DEFAULT_LANGUAGE), variant="primary")
                with gr.Accordion(label=t("oci_test_accordion", DEFAULT_LANGUAGE), open=False) as tab_create_oci_cred_test_accordion:
                    with gr.Row():
                        with gr.Column():
                            tab_create_oci_cred_test_query_text = gr.Textbox(
                                label=t("oci_test_text_label", DEFAULT_LANGUAGE),
                                lines=1,
                                max_lines=1,
                                value=t("oci_test_text_default", DEFAULT_LANGUAGE)
                            )
                    with gr.Row():
                        with gr.Column():
                            tab_create_oci_cred_test_vector_text = gr.Textbox(
                                label=t("oci_test_vector_label", DEFAULT_LANGUAGE),
                                lines=10,
                                max_lines=10,
                                autoscroll=False
                            )
                    with gr.Row():
                        with gr.Column():
                            tab_create_oci_cred_test_button = gr.Button(value=t("test", DEFAULT_LANGUAGE), variant="primary")
            with gr.TabItem(label=t("tab_adb", DEFAULT_LANGUAGE)) as tab_adb:
                adb_components = build_adb_tab(pool, lang_state=lang_state)
            with gr.TabItem(label=t("tab_create_table", DEFAULT_LANGUAGE)) as tab_create_table:
                with gr.Accordion(label=t("used_sql", DEFAULT_LANGUAGE), open=False) as tab_create_table_sql_accordion:
                    tab_create_table_sql_text = gr.Textbox(
                        label="SQL",
                        show_label=False,
                        lines=25,
                        max_lines=50,
                        autoscroll=False,
                        interactive=False,
                        show_copy_button=True
                    )
                with gr.Row():
                    with gr.Column():
                        tab_create_table_button = gr.Button(value=t("create_recreate", DEFAULT_LANGUAGE), variant="primary")
            with gr.TabItem(label=t("tab_create_openai_cred", DEFAULT_LANGUAGE)) as tab_create_openai_cred:
                with gr.Row():
                    with gr.Column():
                        tab_create_openai_cred_base_url_text = gr.Textbox(
                            label="Base URL*",
                            lines=1,
                            interactive=True,
                            value=os.environ.get("OPENAI_BASE_URL", "")
                        )
                with gr.Row():
                    with gr.Column():
                        tab_create_openai_cred_api_key_text = gr.Textbox(
                            label="API Key*",
                            type="password",
                            lines=1,
                            interactive=True
                        )
                with gr.Row():
                    with gr.Column():
                        tab_create_openai_cred_model_text = gr.Textbox(
                            label="Model*",
                            lines=1,
                            interactive=True,
                            value=get_openai_compatible_model(load_env=False) or DEFAULT_OPENAI_COMPATIBLE_MODEL
                        )
                with gr.Row():
                    with gr.Column():
                        tab_create_openai_cred_project_text = gr.Textbox(
                            label=t("project_optional", DEFAULT_LANGUAGE),
                            lines=1,
                            interactive=True,
                            value=os.environ.get("OPENAI_PROJECT", "")
                        )
                with gr.Row():
                    with gr.Column():
                        tab_create_openai_cred_button = gr.Button(value=t("configure_reconfigure", DEFAULT_LANGUAGE), variant="primary")
            with gr.TabItem(label=t("tab_create_langfuse_cred", DEFAULT_LANGUAGE)) as tab_create_langfuse_cred:
                with gr.Row():
                    with gr.Column():
                        tab_create_langfuse_cred_secret_key_text = gr.Textbox(
                            label="LANGFUSE_SECRET_KEY*",
                            lines=1,
                            interactive=True,
                            placeholder="sk-lf-..."
                        )
                with gr.Row():
                    with gr.Column():
                        tab_create_langfuse_cred_public_key_text = gr.Textbox(
                            label="LANGFUSE_PUBLIC_KEY*",
                            lines=1,
                            interactive=True,
                            placeholder="pk-lf-..."
                        )
                with gr.Row():
                    with gr.Column():
                        tab_create_langfuse_cred_host_text = gr.Textbox(
                            label="LANGFUSE_HOST*", lines=1,
                            interactive=True,
                            placeholder="http://xxx.xxx.xxx.xxx:3000"
                        )
                with gr.Row():
                    with gr.Column():
                        tab_create_langfuse_cred_button = gr.Button(value=t("configure_reconfigure", DEFAULT_LANGUAGE), variant="primary")
        with gr.TabItem(label=t("tab_llm_evaluation", DEFAULT_LANGUAGE)) as tab_llm_evaluation:
            with gr.TabItem(label=t("tab_chat_with_llm", DEFAULT_LANGUAGE)) as tab_chat_with_llm:
                with gr.Row():
                    with gr.Column():
                        tab_chat_with_llm_answer_checkbox_group = gr.CheckboxGroup(
                            get_llm_answer_choices(),
                            label=t("llm_models_required", DEFAULT_LANGUAGE),
                            value=[]
                        )
                with gr.Accordion(
                        label=t("grok_messages", DEFAULT_LANGUAGE),
                        visible=False,
                        open=True
                ) as tab_chat_with_llm_oci_xai_grok_4_accordion:
                    tab_chat_with_oci_xai_grok_4_answer_text = gr.Markdown(
                        show_copy_button=True,
                        height=200,
                        min_height=200,
                        max_height=300
                    )
                with gr.Accordion(
                        label=t("command_a_messages", DEFAULT_LANGUAGE),
                        visible=False,
                        open=True
                ) as tab_chat_with_llm_oci_cohere_command_a_accordion:
                    tab_chat_with_oci_cohere_command_a_answer_text = gr.Markdown(
                        show_copy_button=True,
                        height=200,
                        min_height=200,
                        max_height=300
                    )
                with gr.Accordion(
                        label=t("llama_scout_messages", DEFAULT_LANGUAGE),
                        visible=False,
                        open=True
                ) as tab_chat_with_llm_oci_meta_llama_4_scout_accordion:
                    tab_chat_with_oci_meta_llama_4_scout_answer_text = gr.Markdown(
                        show_copy_button=True,
                        height=200,
                        min_height=200,
                        max_height=300
                    )
                with gr.Accordion(
                        label=get_openai_compatible_message_label(DEFAULT_LANGUAGE),
                        visible=False,
                        open=True
                ) as tab_chat_with_llm_openai_compatible_accordion:
                    tab_chat_with_openai_compatible_answer_text = gr.Markdown(
                        show_copy_button=True,
                        height=200,
                        min_height=200,
                        max_height=300
                    )
                with gr.Accordion(open=False, label=t("system_message", DEFAULT_LANGUAGE)) as tab_chat_with_llm_system_accordion:
                    tab_chat_with_llm_system_text = gr.Textbox(
                        label=t("system_message_required", DEFAULT_LANGUAGE),
                        show_label=False,
                        lines=5,
                        max_lines=15,
                        value=get_chat_system_message()
                    )
                with gr.Accordion(
                        open=False,
                        label=t("chat_image_accordion", DEFAULT_LANGUAGE),
                ) as tab_chat_with_llm_image_accordion:
                    tab_chat_with_llm_query_image = gr.Image(
                        label="",
                        interactive=True,
                        type="filepath",
                        height=300,
                        show_label=False,
                    )
                with gr.Row():
                    with gr.Column():
                        tab_chat_with_llm_query_text = gr.Textbox(
                            label=t("user_message_required", DEFAULT_LANGUAGE),
                            lines=2,
                            max_lines=5
                        )
                with gr.Row():
                    with gr.Column():
                        tab_chat_with_llm_clear_button = gr.ClearButton(value=t("clear", DEFAULT_LANGUAGE))
                    with gr.Column():
                        tab_chat_with_llm_chat_button = gr.Button(value=t("send", DEFAULT_LANGUAGE), variant="primary")
        with gr.TabItem(label=t("tab_rag_evaluation", DEFAULT_LANGUAGE), elem_classes="inner_tab") as tab_rag_evaluation:
            with gr.TabItem(label=t("tab_convert_document", DEFAULT_LANGUAGE)) as tab_convert_document:
                with gr.TabItem(label="Pdf2Markdown") as tab_convert_pdf_to_markdown_document:
                    with gr.Row():
                        with gr.Column():
                            tab_convert_document_convert_pdf_to_markdown_file_text = gr.File(
                                label=t("source_file_required", DEFAULT_LANGUAGE),
                                file_types=[
                                    ".pdf"
                                ],
                                type="filepath",
                                interactive=True,
                            )
                    with gr.Row():
                        with gr.Column():
                            tab_convert_document_convert_pdf_to_markdown_button = gr.Button(
                                value=t("convert_pdf_to_md_btn", DEFAULT_LANGUAGE),
                                variant="primary")
                with gr.TabItem(label="Excel2Text") as tab_convert_excel_to_text_document:
                    with gr.Row():
                        with gr.Column():
                            tab_convert_document_convert_excel_to_text_file_text = gr.File(
                                label=t("source_file_required", DEFAULT_LANGUAGE),
                                file_types=[
                                    ".csv", ".xls", ".xlsx"
                                ],
                                type="filepath",
                                interactive=True,
                            )
                    with gr.Accordion(label=t("structured_settings", DEFAULT_LANGUAGE), open=False) as tab_convert_excel_settings_accordion:
                        with gr.Row():
                            tab_convert_document_excel_mode = gr.Radio(
                                choices=get_excel_mode_choices(DEFAULT_LANGUAGE),
                                value="auto",
                                label=t("conversion_mode", DEFAULT_LANGUAGE),
                            )
                            tab_convert_document_excel_excluded_sheets = gr.Textbox(
                                value="質問,QA,Q&A,Answer,Answers",
                                label=t("excluded_sheets", DEFAULT_LANGUAGE),
                                info=t("excluded_sheets_info", DEFAULT_LANGUAGE),
                            )
                        with gr.Row():
                            tab_convert_document_excel_include_hidden = gr.Checkbox(
                                value=False,
                                label=t("include_hidden_sheets", DEFAULT_LANGUAGE),
                            )
                            tab_convert_document_excel_max_block_chars = gr.Number(
                                value=3000,
                                minimum=512,
                                maximum=30000,
                                precision=0,
                                label=t("max_block_chars", DEFAULT_LANGUAGE),
                            )
                    with gr.Row():
                        with gr.Column():
                            tab_convert_excel_to_text_button = gr.Button(
                                value=t("convert_excel_to_text_btn", DEFAULT_LANGUAGE),
                                variant="primary")
                with gr.TabItem(label="Word2Text") as tab_convert_word_to_text_document:
                    with gr.Row():
                        with gr.Column():
                            tab_convert_document_convert_word_to_text_file_text = gr.File(
                                label=t("source_file_required", DEFAULT_LANGUAGE),
                                file_types=[".docx"],
                                type="filepath",
                                interactive=True,
                            )
                    with gr.Row():
                        with gr.Column():
                            tab_convert_document_word_max_block_chars = gr.Number(
                                value=3000,
                                minimum=512,
                                maximum=30000,
                                precision=0,
                                label=t("max_block_chars", DEFAULT_LANGUAGE),
                            )
                    with gr.Row():
                        with gr.Column():
                            tab_convert_word_to_text_button = gr.Button(
                                value=t("convert_word_to_text_btn", DEFAULT_LANGUAGE),
                                variant="primary")
                with gr.TabItem(label="Xml2Text", visible=True) as tab_convert_xml_to_text_document:
                    with gr.Row():
                        with gr.Column():
                            tab_convert_document_convert_xml_to_text_file_text = gr.File(
                                label=t("source_file_utf8_required", DEFAULT_LANGUAGE),
                                file_types=[
                                    ".xml",
                                ],
                                type="filepath",
                                interactive=True,
                            )
                    with gr.Accordion(label=t("tag_settings", DEFAULT_LANGUAGE), open=True) as tab_convert_xml_tag_settings_accordion:
                        with gr.Row():
                            with gr.Column(scale=1):
                                # 前置きタグ
                                tab_convert_document_convert_xml_prefix_tag_text = gr.Textbox(
                                    label=t("prefix_tag_label", DEFAULT_LANGUAGE),
                                    lines=1,
                                    interactive=True,
                                    placeholder="prefix1,prefix2,...",
                                    info=t("prefix_tag_info", DEFAULT_LANGUAGE)
                                )
                            with gr.Column(scale=1):
                                # 主タグ
                                tab_convert_document_convert_xml_main_tag_text = gr.Textbox(
                                    label=t("main_tag_label", DEFAULT_LANGUAGE),
                                    lines=1,
                                    interactive=True,
                                    placeholder="tag",
                                    info=t("main_tag_info", DEFAULT_LANGUAGE)
                                )
                            with gr.Column(scale=1):
                                # マージするかどうかのチェックボックス
                                tab_convert_document_convert_xml_merge_checkbox = gr.Checkbox(
                                    label=t("merge_label", DEFAULT_LANGUAGE),
                                    value=True,
                                    interactive=True,
                                    info=t("merge_info", DEFAULT_LANGUAGE)
                                )
                        with gr.Row():
                            with gr.Column(scale=1):
                                # グローバルタグ
                                tab_convert_document_convert_xml_global_tag_text = gr.Textbox(
                                    label=t("global_tag_label", DEFAULT_LANGUAGE),
                                    lines=1,
                                    interactive=True,
                                    placeholder="tag1,tag2,...",
                                    info=t("global_tag_info", DEFAULT_LANGUAGE)
                                )
                            with gr.Column(scale=1):
                                # 固定タグ
                                tab_convert_document_convert_xml_fixed_tag_text = gr.Textbox(
                                    label=t("fixed_tag_label", DEFAULT_LANGUAGE),
                                    lines=1,
                                    interactive=True,
                                    placeholder="key1=value1,key2=value2,...",
                                    info=t("fixed_tag_info", DEFAULT_LANGUAGE)
                                )
                            with gr.Column(scale=1):
                                # 置換タグ
                                tab_convert_document_convert_xml_replace_tag_text = gr.Textbox(
                                    label=t("replace_tag_label", DEFAULT_LANGUAGE),
                                    lines=1,
                                    interactive=True,
                                    placeholder="old_tag1=new_tag1,old_tag2=new_tag2,...",
                                    info=t("replace_tag_info", DEFAULT_LANGUAGE)
                                )
                        with gr.Row(visible=False):
                            with gr.Column(scale=1):
                                # 後付けタグ
                                tab_convert_document_convert_xml_suffix_tag_text = gr.Textbox(
                                    label=t("suffix_tag_label", DEFAULT_LANGUAGE),
                                    lines=1,
                                    interactive=True,
                                    placeholder="suffix1,suffix2,...",
                                    info=t("suffix_tag_info", DEFAULT_LANGUAGE),
                                    visible=False,
                                )
                            with gr.Column(scale=1):
                                gr.Markdown("&nbsp;")
                            with gr.Column(scale=1):
                                gr.Markdown("&nbsp;")
                    with gr.Row():
                        with gr.Column():
                            tab_convert_xml_to_text_button = gr.Button(
                                value=t("convert_xml_to_text_btn", DEFAULT_LANGUAGE),
                                variant="primary")
                with gr.TabItem(label="Json2Text", visible=True) as tab_convert_json_to_text_document:
                    with gr.Row():
                        with gr.Column():
                            tab_convert_document_convert_json_to_text_file_text = gr.File(
                                label=t("source_file_utf8_required", DEFAULT_LANGUAGE),
                                file_types=[
                                    ".json",
                                ],
                                type="filepath",
                                interactive=True,
                            )
                    with gr.Row():
                        with gr.Column():
                            tab_convert_json_to_text_button = gr.Button(
                                value=t("convert_json_to_text_btn", DEFAULT_LANGUAGE),
                                variant="primary")
            with gr.TabItem(label=t("tab_load_document", DEFAULT_LANGUAGE)) as tab_load_document:
                with gr.Accordion(label=t("used_sql", DEFAULT_LANGUAGE), open=False) as tab_load_document_sql_accordion:
                    tab_load_document_output_sql_text = gr.Textbox(
                        label=t("used_sql", DEFAULT_LANGUAGE),
                        show_label=False,
                        lines=10,
                        autoscroll=False,
                        show_copy_button=True
                    )
                with gr.Row():
                    with gr.Column():
                        tab_load_document_doc_id_text = gr.Textbox(
                            label="Doc ID",
                            lines=1,
                            interactive=False
                        )
                with gr.Row(visible=False):
                    with gr.Column():
                        tab_load_document_page_count_text = gr.Textbox(
                            label=t("page_count", DEFAULT_LANGUAGE),
                            lines=1,
                            interactive=False
                        )
                with gr.Row():
                    with gr.Column():
                        tab_load_document_page_content_text = gr.Textbox(
                            label=t("content_preview", DEFAULT_LANGUAGE),
                            lines=15,
                            max_lines=15,
                            autoscroll=False,
                            show_copy_button=True,
                            interactive=False
                        )
                with gr.Row():
                    with gr.Column():
                        tab_load_document_file_text = gr.File(
                            label=t("load_file_required", DEFAULT_LANGUAGE),
                            file_types=[
                                ".txt", ".csv", ".doc", ".docx", ".epub", ".image",
                                ".md", ".msg", ".odt", ".org", ".pdf", ".ppt",
                                ".pptx",
                                ".rtf", ".rst", ".tsv", ".xls", ".xlsx",
                                ".xml"
                            ],
                            type="filepath")
                    with gr.Column():
                        tab_load_document_server_directory_text = gr.Text(
                            label=t("server_directory_required", DEFAULT_LANGUAGE),
                            value="/u01/data/no1rag/"
                        )
                with gr.Row():
                    with gr.Column():
                        tab_load_document_metadata_text = gr.Textbox(
                            label=t("metadata_optional", DEFAULT_LANGUAGE),
                            lines=1,
                            max_lines=1,
                            autoscroll=True,
                            show_copy_button=False,
                            interactive=True,
                            info=t("metadata_optional_info", DEFAULT_LANGUAGE),
                            placeholder="key1=value1,key2=value2,..."
                        )
                with gr.Row():
                    with gr.Column():
                        tab_load_document_load_button = gr.Button(value=t("load_btn", DEFAULT_LANGUAGE), variant="primary")
            with gr.TabItem(label=t("tab_split_document", DEFAULT_LANGUAGE)) as tab_split_document:
                with gr.Accordion(
                        t("chunks_settings_accordion", DEFAULT_LANGUAGE)) as tab_split_document_chunks_settings_accordion:
                    with gr.Row():
                        with gr.Column():
                            tab_split_document_chunks_language_radio = gr.Radio(
                                label="LANGUAGE",
                                choices=[
                                    ("JAPANESE", "JAPANESE"),
                                    ("AMERICAN", "AMERICAN")
                                ],
                                value="JAPANESE",
                                visible=False,
                                info=t("chunks_language_info", DEFAULT_LANGUAGE)
                            )
                        with gr.Column():
                            tab_split_document_chunks_by_radio = gr.Radio(
                                label="BY",
                                choices=[
                                    ("BY CHARACTERS (or BY CHARS )",
                                     "CHARACTERS"),
                                    ("BY WORDS", "WORDS"),
                                    ("BY VOCABULARY", "VOCABULARY")
                                ],
                                value="WORDS",
                                visible=False,
                                info=t("chunks_by_info", DEFAULT_LANGUAGE),
                            )
                    with gr.Row():
                        with gr.Column(scale=1):
                            tab_split_document_chunks_max_slider = gr.Slider(
                                label="Max",
                                value=320,
                                minimum=64,
                                maximum=3072,
                                step=1,
                            )
                        with gr.Column(scale=1):
                            tab_split_document_chunks_overlap_slider = gr.Slider(
                                label="Overlap(Percentage of Max)",
                                minimum=0,
                                maximum=20,
                                step=5,
                                value=0,
                            )
                    with gr.Row():
                        with gr.Column():
                            tab_split_document_chunks_split_by_radio = gr.Radio(
                                label="SPLIT [BY]",
                                choices=[
                                    ("NONE", "NONE"),
                                    ("NEWLINE", "NEWLINE"),
                                    ("BLANKLINE", "BLANKLINE"),
                                    ("SPACE", "SPACE"),
                                    ("RECURSIVELY", "RECURSIVELY"),
                                    ("SENTENCE", "SENTENCE"),
                                    ("CUSTOM", "CUSTOM")
                                ],
                                value="RECURSIVELY",
                                visible=False,
                                info=t("chunks_split_by_info", DEFAULT_LANGUAGE)
                            )
                        with gr.Column():
                            tab_split_document_chunks_split_by_custom_text = gr.Text(
                                label=t("chunks_custom_label", DEFAULT_LANGUAGE),
                                visible=False,
                                info=t("chunks_custom_info", DEFAULT_LANGUAGE)
                            )
                    with gr.Row():
                        with gr.Column():
                            tab_split_document_chunks_normalize_radio = gr.Radio(
                                label="NORMALIZE",
                                choices=[("NONE", "NONE"),
                                         ("ALL", "ALL"),
                                         ("OPTIONS", "OPTIONS")],
                                value="ALL",
                                visible=False,
                                info=t("chunks_normalize_info", DEFAULT_LANGUAGE)
                            )
                        with gr.Column():
                            tab_split_document_chunks_normalize_options_checkbox_group = gr.CheckboxGroup(
                                label=t("chunks_normalize_options_label", DEFAULT_LANGUAGE),
                                choices=[
                                    ("PUNCTUATION", "PUNCTUATION"),
                                    ("WHITESPACE", "WHITESPACE"),
                                    ("WIDECHAR", "WIDECHAR")],
                                visible=False,
                                info=t("chunks_normalize_options_info", DEFAULT_LANGUAGE)
                            )

                with gr.Row():
                    with gr.Column():
                        tab_split_document_doc_id_radio = gr.Radio(
                            choices=[],
                            label=t("documents_required", DEFAULT_LANGUAGE),
                        )

                with gr.Row():
                    with gr.Column():
                        tab_split_document_split_button = gr.Button(value=t("split_btn", DEFAULT_LANGUAGE), variant="primary")
                    with gr.Column():
                        tab_split_document_embed_save_button = gr.Button(
                            value=t("embed_save_btn", DEFAULT_LANGUAGE),
                            variant="primary"
                        )

                with gr.Accordion(label=t("used_sql", DEFAULT_LANGUAGE), open=False) as tab_split_document_sql_accordion:
                    tab_split_document_output_sql_text = gr.Textbox(
                        label=t("used_sql", DEFAULT_LANGUAGE),
                        show_label=False,
                        lines=10,
                        autoscroll=False,
                        show_copy_button=True
                    )
                with gr.Row():
                    tab_split_document_chunks_count = gr.Textbox(label=t("chunks_count", DEFAULT_LANGUAGE), lines=1)
                with gr.Row():
                    tab_split_document_chunks_result_dataframe = gr.Dataframe(
                        label=t("chunks_result", DEFAULT_LANGUAGE),
                        headers=["CHUNK_ID", "CHUNK_OFFSET", "CHUNK_LENGTH", "CHUNK_DATA"],
                        datatype=["str", "str", "str", "str"],
                        row_count=(1, "fixed"),
                        col_count=(4, "fixed"),
                        wrap=True,
                        column_widths=["10%", "10%", "10%", "70%"]
                    )
                with gr.Accordion(label=t("chunks_detail", DEFAULT_LANGUAGE),
                                  open=True) as tab_split_document_chunks_result_detail:
                    with gr.Row():
                        with gr.Column():
                            tab_split_document_chunks_result_detail_chunk_id = gr.Textbox(
                                label="CHUNK_ID",
                                interactive=False,
                                lines=1
                            )
                    with gr.Row():
                        with gr.Column():
                            tab_split_document_chunks_result_detail_chunk_data = gr.Textbox(
                                label="CHUNK_DATA",
                                interactive=True,
                                lines=5,
                                max_lines=5,
                            )
                    with gr.Row():
                        with gr.Column():
                            tab_split_document_chunks_result_detail_update_button = gr.Button(
                                value=t("update", DEFAULT_LANGUAGE),
                                variant="primary"
                            )

            with gr.TabItem(label=t("tab_delete_document", DEFAULT_LANGUAGE)) as tab_delete_document:
                with gr.Accordion(
                        label=t("used_sql", DEFAULT_LANGUAGE),
                        open=False
                ) as tab_delete_document_sql_accordion:
                    tab_delete_document_delete_sql = gr.Textbox(
                        label=t("generated_sql", DEFAULT_LANGUAGE),
                        show_label=False,
                        lines=10,
                        autoscroll=False,
                        show_copy_button=True
                    )
                with gr.Row():
                    with gr.Column():
                        tab_delete_document_server_directory_text = gr.Text(
                            label=t("server_directory_required", DEFAULT_LANGUAGE),
                            value="/u01/data/no1rag/"
                        )
                with gr.Row():
                    with gr.Column():
                        tab_delete_document_doc_ids_checkbox_group = gr.CheckboxGroup(
                            choices=[],
                            label=t("documents_required", DEFAULT_LANGUAGE),
                            type="value",
                            value=[],
                        )
                with gr.Row():
                    with gr.Column():
                        tab_delete_document_delete_button = gr.Button(value=t("delete", DEFAULT_LANGUAGE), variant="primary")
            with gr.TabItem(label=t("tab_chat_document", DEFAULT_LANGUAGE)) as tab_chat_document:
                with gr.Row():
                    with gr.Column():
                        tab_chat_document_llm_answer_checkbox_group = gr.CheckboxGroup(
                            get_llm_answer_choices(),
                            label=t("llm_models", DEFAULT_LANGUAGE),
                            value=[]
                        )
                with gr.Row():
                    with gr.Column(scale=1):
                        tab_chat_document_question_embedding_model_checkbox_group = gr.CheckboxGroup(
                            ["cohere/embed-v4.0"],
                            label=t("embedding_model_required", DEFAULT_LANGUAGE),
                            value="cohere/embed-v4.0",
                            interactive=False
                        )
                    with gr.Column(scale=1):
                        gr.Markdown("&nbsp;")
                with gr.Row():
                    with gr.Column():
                        tab_chat_document_top_k_slider = gr.Slider(
                            label=t("top_k_label", DEFAULT_LANGUAGE),
                            minimum=1,
                            maximum=100,
                            step=1,
                            info=t("top_k_info", DEFAULT_LANGUAGE),
                            interactive=True,
                            value=20
                        )
                    with gr.Column():
                        tab_chat_document_threshold_value_slider = gr.Slider(
                            label=t("threshold_label", DEFAULT_LANGUAGE),
                            minimum=0.10,
                            info=t("threshold_info", DEFAULT_LANGUAGE),
                            maximum=0.95,
                            step=0.05,
                            value=0.70
                        )
                with gr.Row():
                    with gr.Column(scale=1):
                        tab_chat_document_reranker_model_radio = gr.Radio(
                            [
                                "None",
                                "oci_cohere/rerank-v4.0-fast",
                            ],
                            label=t("rerank_model_required", DEFAULT_LANGUAGE), value="oci_cohere/rerank-v4.0-fast")
                    with gr.Column(scale=1):
                        gr.Markdown("&nbsp;")
                with gr.Row():
                    with gr.Column():
                        tab_chat_document_reranker_top_k_slider = gr.Slider(
                            label=t("rerank_top_k_label", DEFAULT_LANGUAGE),
                            minimum=1,
                            maximum=50,
                            step=1,
                            info=t("rerank_top_k_info", DEFAULT_LANGUAGE),
                            interactive=True,
                            value=5
                        )
                    with gr.Column():
                        tab_chat_document_reranker_threshold_slider = gr.Slider(
                            label=t("rerank_threshold_label", DEFAULT_LANGUAGE),
                            minimum=0.0,
                            info=t("rerank_threshold_info", DEFAULT_LANGUAGE),
                            maximum=0.99,
                            step=0.01,
                            value=0.4,
                            interactive=True
                        )
                with gr.Accordion(t("advanced_settings", DEFAULT_LANGUAGE), open=False) as tab_chat_document_advanced_settings_accordion:
                    with gr.Row():
                        with gr.Column():
                            tab_chat_document_answer_by_one_checkbox = gr.Checkbox(
                                label=t("answer_by_one_label", DEFAULT_LANGUAGE),
                                value=False,
                                info=t("answer_by_one_info", DEFAULT_LANGUAGE)
                            )
                        with gr.Column():
                            pass
                        with gr.Column(visible=False):
                            tab_chat_document_partition_by_k_slider = gr.Slider(
                                label="Partition-By-K",
                                minimum=0,
                                maximum=20,
                                step=1,
                                interactive=True,
                                info=t("partition_by_k_info", DEFAULT_LANGUAGE)
                            )
                    with gr.Row():
                        with gr.Column():
                            tab_chat_document_extend_first_chunk_size = gr.Slider(
                                label="Extend-First-K", minimum=0,
                                maximum=50,
                                step=1,
                                interactive=True,
                                value=0,
                                info=t("extend_first_k_info", DEFAULT_LANGUAGE)
                            )
                        with gr.Column():
                            tab_chat_document_extend_around_chunk_size = gr.Slider(
                                label="Extend-Around-K",
                                minimum=0,
                                maximum=50, step=2,
                                interactive=True,
                                value=0,
                                info=t("extend_around_k_info", DEFAULT_LANGUAGE)
                            )
                    with gr.Row():
                        with gr.Column():
                            tab_chat_document_text_search_checkbox = gr.Checkbox(
                                label=t("text_search_label", DEFAULT_LANGUAGE),
                                value=False,
                                info=t("text_search_info", DEFAULT_LANGUAGE)
                            )
                        with gr.Column():
                            tab_chat_document_text_search_k_slider = gr.Slider(
                                label=t("text_search_k_label", DEFAULT_LANGUAGE),
                                minimum=1,
                                maximum=10,
                                step=1,
                                value=6,
                                info=t("text_search_k_info", DEFAULT_LANGUAGE)
                            )
                    with gr.Accordion(label=t("rag_prompt_accordion", DEFAULT_LANGUAGE), open=False) as tab_chat_document_rag_prompt_accordion:
                        with gr.Row():
                            with gr.Column():
                                tab_chat_document_rag_prompt_text = gr.Textbox(
                                    label=t("rag_prompt_label", DEFAULT_LANGUAGE),
                                    lines=15,
                                    max_lines=25,
                                    interactive=True,
                                    show_copy_button=True,
                                    value=get_langgpt_rag_prompt("{{context}}", "{{query_text}}", False, False),
                                    info=t("rag_prompt_info", DEFAULT_LANGUAGE)
                                )
                        with gr.Row():
                            with gr.Column(scale=1):
                                tab_chat_document_rag_prompt_reset_button = gr.Button(
                                    value=t("reset_to_default", DEFAULT_LANGUAGE),
                                    variant="secondary"
                                )
                            with gr.Column(scale=1):
                                tab_chat_document_rag_prompt_save_button = gr.Button(
                                    value=t("save", DEFAULT_LANGUAGE),
                                    variant="primary",
                                    visible=False,
                                )
                    with gr.Row():
                        with gr.Column():
                            tab_chat_document_include_citation_checkbox = gr.Checkbox(
                                label=t("include_citation_label", DEFAULT_LANGUAGE),
                                value=False,
                                info=t("include_citation_info", DEFAULT_LANGUAGE)
                            )
                        with gr.Column():
                            tab_chat_document_include_current_time_checkbox = gr.Checkbox(
                                label=t("include_current_time_label", DEFAULT_LANGUAGE),
                                value=False,
                                info=t("include_current_time_info", DEFAULT_LANGUAGE)
                            )
                    with gr.Row():
                        with gr.Column(scale=1):
                            tab_chat_document_use_image_checkbox = gr.Checkbox(
                                label=t("use_image_label", DEFAULT_LANGUAGE),
                                value=False,
                                info=t("use_image_info", DEFAULT_LANGUAGE)
                            )
                        with gr.Column(scale=1):
                            tab_chat_document_image_limit_k_slider = gr.Slider(
                                label=t("image_limit_k_label", DEFAULT_LANGUAGE),
                                minimum=1,
                                maximum=10,
                                step=1,
                                value=3,
                                visible=False,
                                info=t("image_limit_k_info", DEFAULT_LANGUAGE)
                            )
                    with gr.Row():
                        with gr.Column():
                            tab_chat_document_single_image_processing_radio = gr.Radio(
                                label=t("image_proc_label", DEFAULT_LANGUAGE),
                                choices=get_image_processing_choices(DEFAULT_LANGUAGE),
                                value="1枚ずつ処理",
                                visible=False,
                                info=t("image_proc_info", DEFAULT_LANGUAGE)
                            )
                    with gr.Accordion(label=t("image_prompt_accordion", DEFAULT_LANGUAGE), open=False,
                                      visible=False) as tab_chat_document_image_prompt_accordion:
                        with gr.Row():
                            with gr.Column():
                                tab_chat_document_image_prompt_text = gr.Textbox(
                                    label=t("image_prompt_label", DEFAULT_LANGUAGE),
                                    lines=15,
                                    max_lines=25,
                                    interactive=True,
                                    show_copy_button=True,
                                    value=get_image_qa_prompt("{{query_text}}"),
                                    info=t("image_prompt_info", DEFAULT_LANGUAGE)
                                )
                        with gr.Row():
                            with gr.Column(scale=1):
                                tab_chat_document_image_prompt_reset_button = gr.Button(
                                    value=t("reset_to_default", DEFAULT_LANGUAGE),
                                    variant="secondary"
                                )
                            with gr.Column(scale=1):
                                gr.Markdown("&nbsp;")
                    with gr.Row():
                        with gr.Column():
                            tab_chat_document_document_metadata_text = gr.Textbox(
                                label=t("metadata_label", DEFAULT_LANGUAGE),
                                lines=1,
                                max_lines=1,
                                autoscroll=True,
                                show_copy_button=False,
                                interactive=True,
                                info=t("metadata_info", DEFAULT_LANGUAGE),
                                placeholder="key1=value1,key2=value2,..."
                            )
                with gr.Row(visible=False):
                    tab_chat_document_accuracy_plan_radio = gr.Radio(
                        [
                            "Somewhat Inaccurate",
                            "Decent Accuracy",
                            "Extremely Precise"
                        ],
                        label="Accuracy Plan*",
                        value="Somewhat Inaccurate",
                        interactive=True
                    )
                with gr.Row():
                    with gr.Column(scale=1):
                        tab_chat_document_llm_evaluation_checkbox = gr.Checkbox(
                            label=t("llm_eval", DEFAULT_LANGUAGE),
                            show_label=True,
                            interactive=True,
                            value=False,
                        )
                    with gr.Column(scale=1):
                        gr.Markdown("&nbsp;")
                with gr.Row(visible=False) as tab_chat_document_system_message_row:
                    tab_chat_document_system_message_text = gr.Textbox(
                        label=t("system_message_required", DEFAULT_LANGUAGE),
                        lines=15,
                        max_lines=20,
                        interactive=True,
                        value=get_llm_evaluation_system_message())
                with gr.Row(visible=False) as tab_chat_document_standard_answer_row:
                    tab_chat_document_standard_answer_text = gr.Textbox(
                        label=t("standard_answer_required", DEFAULT_LANGUAGE),
                        lines=2,
                        interactive=True
                    )
                with gr.Accordion(t("documents_required", DEFAULT_LANGUAGE), open=True) as tab_chat_document_docs_accordion:
                    with gr.Row():
                        with gr.Column():
                            tab_chat_document_doc_id_all_checkbox = gr.Checkbox(label=t("all", DEFAULT_LANGUAGE), value=True)
                    with gr.Row():
                        with gr.Column():
                            tab_chat_document_doc_id_checkbox_group = gr.CheckboxGroup(
                                choices=[],
                                label=t("documents_required", DEFAULT_LANGUAGE),
                                show_label=False,
                                interactive=False,
                            )
                with gr.Row() as tab_chat_document_searched_query_row:
                    with gr.Column():
                        tab_chat_document_query_text = gr.Textbox(label=t("query_required", DEFAULT_LANGUAGE), lines=2)
                with gr.Accordion(t("query_expansion_accordion", DEFAULT_LANGUAGE), open=False) as tab_chat_document_query_expansion_accordion:
                    with gr.Row():
                        tab_chat_document_generate_query_radio = gr.Radio(
                            get_generate_query_choices(DEFAULT_LANGUAGE),
                            label=t("generate_query_label", DEFAULT_LANGUAGE),
                            value="None",
                            interactive=True
                        )
                    with gr.Row():
                        tab_chat_document_sub_query1_text = gr.Textbox(
                            label=t("generated_query_1", DEFAULT_LANGUAGE),
                            lines=1,
                            interactive=True,
                            info=""
                        )
                    with gr.Row():
                        tab_chat_document_sub_query2_text = gr.Textbox(
                            label=t("generated_query_2", DEFAULT_LANGUAGE),
                            lines=1,
                            interactive=True
                        )
                    with gr.Row():
                        tab_chat_document_sub_query3_text = gr.Textbox(
                            label=t("generated_query_3", DEFAULT_LANGUAGE),
                            lines=1,
                            interactive=True
                        )
                with gr.Row() as tab_chat_document_chat_document_row:
                    with gr.Column():
                        tab_chat_document_chat_document_button = gr.Button(value=t("send", DEFAULT_LANGUAGE), variant="primary")
                with gr.Accordion(label=t("used_sql", DEFAULT_LANGUAGE), open=False) as tab_chat_document_sql_accordion:
                    tab_chat_document_output_sql_text = gr.Textbox(
                        label=t("used_sql", DEFAULT_LANGUAGE),
                        show_label=False,
                        lines=25,
                        max_lines=25,
                        autoscroll=False,
                        show_copy_button=True
                    )
                with gr.Row() as tab_chat_document_searched_data_summary_row:
                    with gr.Column(scale=10):
                        tab_chat_document_searched_data_summary_text = gr.Markdown(
                            value="",
                            visible=False
                        )
                    with gr.Column(scale=2):
                        tab_chat_document_download_output_button = gr.DownloadButton(
                            label=t("download", DEFAULT_LANGUAGE),
                            visible=False,
                            variant="secondary",
                            size="sm"
                        )
                with gr.Row() as searched_result_row:
                    with gr.Column():
                        tab_chat_document_searched_result_dataframe = gr.Dataframe(
                            headers=["NO", "CONTENT", "EMBED_ID", "SOURCE", "DISTANCE", "SCORE", "KEY_WORDS"],
                            datatype=["str", "str", "str", "str", "str", "str", "str"],
                            row_count=(5, "fixed"),
                            max_height=400,
                            col_count=(7, "fixed"),
                            wrap=True,
                            column_widths=["4%", "50%", "6%", "8%", "6%", "6%", "8%"],
                            interactive=False,
                        )
                with gr.Accordion(
                        label=t("grok_messages", DEFAULT_LANGUAGE),
                        visible=False,
                        open=True
                ) as tab_chat_document_llm_oci_xai_grok_4_accordion:
                    tab_chat_document_oci_xai_grok_4_answer_text = gr.Markdown(
                        show_copy_button=True,
                        height=300,
                        min_height=300,
                        max_height=300
                    )
                    with gr.Accordion(
                            label=t("vision_answer", DEFAULT_LANGUAGE),
                            visible=False,
                            open=True
                    ) as tab_chat_document_llm_oci_xai_grok_4_image_accordion:
                        tab_chat_document_oci_xai_grok_4_image_answer_text = gr.Markdown(
                            show_copy_button=True,
                            height=600,
                            min_height=600,
                            max_height=600
                        )
                    with gr.Accordion(
                            label=t("human_eval", DEFAULT_LANGUAGE),
                            visible=True,
                            open=True
                    ) as tab_chat_document_llm_oci_xai_grok_4_human_evaluation_accordion:
                        with gr.Row():
                            tab_chat_document_oci_xai_grok_4_answer_human_eval_feedback_radio = gr.Radio(
                                show_label=False,
                                choices=[
                                    ("Good response", "good"),
                                    ("Neutral response", "neutral"),
                                    ("Bad response", "bad"),
                                ],
                                value="good",
                                container=False,
                                interactive=True,
                            )
                        with gr.Row():
                            with gr.Column(scale=11):
                                tab_chat_document_oci_xai_grok_4_answer_human_eval_feedback_text = gr.Textbox(
                                    show_label=False,
                                    container=False,
                                    lines=2,
                                    interactive=True,
                                    autoscroll=True,
                                    placeholder=t("human_eval_placeholder", DEFAULT_LANGUAGE),
                                )
                            with gr.Column(scale=1):
                                tab_chat_document_oci_xai_grok_4_answer_human_eval_feedback_send_button = gr.Button(
                                    value=t("send", DEFAULT_LANGUAGE),
                                    variant="primary",
                                )
                    with gr.Accordion(
                            label=t("llm_eval_result", DEFAULT_LANGUAGE),
                            visible=False,
                            open=True
                    ) as tab_chat_document_llm_oci_xai_grok_4_evaluation_accordion:
                        tab_chat_document_oci_xai_grok_4_evaluation_text = gr.Markdown(
                            show_copy_button=True,
                            height=200,
                            min_height=200,
                            max_height=300
                        )
                with gr.Accordion(
                        label=t("command_a_messages", DEFAULT_LANGUAGE),
                        visible=False,
                        open=True
                ) as tab_chat_document_llm_oci_cohere_command_a_accordion:
                    tab_chat_document_oci_cohere_command_a_answer_text = gr.Markdown(
                        show_copy_button=True,
                        height=300,
                        min_height=300,
                        max_height=300
                    )
                    with gr.Accordion(
                            label=t("human_eval", DEFAULT_LANGUAGE),
                            visible=True,
                            open=True
                    ) as tab_chat_document_llm_oci_cohere_command_a_human_evaluation_accordion:
                        with gr.Row():
                            tab_chat_document_oci_cohere_command_a_answer_human_eval_feedback_radio = gr.Radio(
                                show_label=False,
                                choices=[
                                    ("Good response", "good"),
                                    ("Neutral response", "neutral"),
                                    ("Bad response", "bad"),
                                ],
                                value="good",
                                container=False,
                                interactive=True,
                            )
                        with gr.Row():
                            with gr.Column(scale=11):
                                tab_chat_document_oci_cohere_command_a_answer_human_eval_feedback_text = gr.Textbox(
                                    show_label=False,
                                    container=False,
                                    lines=2,
                                    interactive=True,
                                    autoscroll=True,
                                    placeholder=t("human_eval_placeholder", DEFAULT_LANGUAGE),
                                )
                            with gr.Column(scale=1):
                                tab_chat_document_oci_cohere_command_a_answer_human_eval_feedback_send_button = gr.Button(
                                    value=t("send", DEFAULT_LANGUAGE),
                                    variant="primary",
                                )
                    with gr.Accordion(
                            label=t("llm_eval_result", DEFAULT_LANGUAGE),
                            visible=False,
                            open=True
                    ) as tab_chat_document_llm_oci_cohere_command_a_evaluation_accordion:
                        tab_chat_document_oci_cohere_command_a_evaluation_text = gr.Markdown(
                            show_copy_button=True,
                            height=200,
                            min_height=200,
                            max_height=300
                        )
                with gr.Accordion(
                        label=t("llama_scout_messages", DEFAULT_LANGUAGE),
                        visible=False,
                        open=True
                ) as tab_chat_document_llm_oci_meta_llama_4_scout_accordion:
                    tab_chat_document_oci_meta_llama_4_scout_answer_text = gr.Markdown(
                        show_copy_button=True,
                        height=300,
                        min_height=300,
                        max_height=300
                    )
                    with gr.Accordion(
                            label=t("vision_answer", DEFAULT_LANGUAGE),
                            visible=False,
                            open=True
                    ) as tab_chat_document_llm_oci_meta_llama_4_scout_image_accordion:
                        tab_chat_document_oci_meta_llama_4_scout_image_answer_text = gr.Markdown(
                            show_copy_button=True,
                            height=600,
                            min_height=600,
                            max_height=600
                        )
                    with gr.Accordion(
                            label=t("human_eval", DEFAULT_LANGUAGE),
                            visible=True,
                            open=True
                    ) as tab_chat_document_llm_oci_meta_llama_4_scout_human_evaluation_accordion:
                        with gr.Row():
                            tab_chat_document_oci_meta_llama_4_scout_answer_human_eval_feedback_radio = gr.Radio(
                                show_label=False,
                                choices=[
                                    ("Good response", "good"),
                                    ("Neutral response", "neutral"),
                                    ("Bad response", "bad"),
                                ],
                                value="good",
                                container=False,
                                interactive=True,
                            )
                        with gr.Row():
                            with gr.Column(scale=11):
                                tab_chat_document_oci_meta_llama_4_scout_answer_human_eval_feedback_text = gr.Textbox(
                                    show_label=False,
                                    container=False,
                                    lines=2,
                                    interactive=True,
                                    autoscroll=True,
                                    placeholder=t("human_eval_placeholder", DEFAULT_LANGUAGE),
                                )
                            with gr.Column(scale=1):
                                tab_chat_document_oci_meta_llama_4_scout_answer_human_eval_feedback_send_button = gr.Button(
                                    value=t("send", DEFAULT_LANGUAGE),
                                    variant="primary",
                                )
                    with gr.Accordion(
                            label=t("llm_eval_result", DEFAULT_LANGUAGE),
                            visible=False,
                            open=True
                    ) as tab_chat_document_llm_oci_meta_llama_4_scout_evaluation_accordion:
                        tab_chat_document_oci_meta_llama_4_scout_evaluation_text = gr.Markdown(
                            show_copy_button=True,
                            height=200,
                            min_height=200,
                            max_height=300
                        )
                with gr.Accordion(label=get_openai_compatible_message_label(DEFAULT_LANGUAGE),
                                  visible=False,
                                  open=True) as tab_chat_document_llm_openai_compatible_accordion:
                    tab_chat_document_openai_compatible_answer_text = gr.Markdown(
                        show_copy_button=True,
                        height=300,
                        min_height=300,
                        max_height=300
                    )
                    with gr.Accordion(
                            label=t("vision_answer", DEFAULT_LANGUAGE),
                            visible=False,
                            open=True
                    ) as tab_chat_document_llm_openai_compatible_image_accordion:
                        tab_chat_document_openai_compatible_image_answer_text = gr.Markdown(
                            show_copy_button=True,
                            height=600,
                            min_height=600,
                            max_height=600
                        )
                    with gr.Accordion(
                            label=t("human_eval", DEFAULT_LANGUAGE),
                            visible=True,
                            open=True
                    ) as tab_chat_document_llm_openai_compatible_human_evaluation_accordion:
                        with gr.Row():
                            tab_chat_document_openai_compatible_answer_human_eval_feedback_radio = gr.Radio(
                                show_label=False,
                                choices=[
                                    ("Good response", "good"),
                                    ("Neutral response", "neutral"),
                                    ("Bad response", "bad"),
                                ],
                                value="good",
                                container=False,
                                interactive=True,
                            )
                        with gr.Row():
                            with gr.Column(scale=11):
                                tab_chat_document_openai_compatible_answer_human_eval_feedback_text = gr.Textbox(
                                    show_label=False,
                                    container=False,
                                    lines=2,
                                    interactive=True,
                                    autoscroll=True,
                                    placeholder=t("human_eval_placeholder", DEFAULT_LANGUAGE),
                                )
                            with gr.Column(scale=1):
                                tab_chat_document_openai_compatible_answer_human_eval_feedback_send_button = gr.Button(
                                    value=t("send", DEFAULT_LANGUAGE),
                                    variant="primary",
                                )
                    with gr.Accordion(
                            label=t("llm_eval_result", DEFAULT_LANGUAGE),
                            visible=False,
                            open=True
                    ) as tab_chat_document_llm_openai_compatible_evaluation_accordion:
                        tab_chat_document_openai_compatible_evaluation_text = gr.Markdown(
                            show_copy_button=True,
                            height=200,
                            min_height=200,
                            max_height=300
                        )
            with gr.TabItem(label=t("tab_download_eval_result", DEFAULT_LANGUAGE)) as tab_download_eval_result:
                with gr.Row():
                    tab_download_eval_result_generate_button = gr.Button(
                        value=t("generate_eval_report_btn", DEFAULT_LANGUAGE),
                        variant="primary",
                    )

                    tab_download_eval_result_download_button = gr.DownloadButton(
                        label=t("download_eval_report_btn", DEFAULT_LANGUAGE),
                        variant="primary",
                    )

    footer_disclaimer_md = gr.Markdown(
        value=t("footer_disclaimer", DEFAULT_LANGUAGE),
        elem_classes="sub_Header")
    gr.Markdown(value="### Developed by Oracle Japan", elem_classes="sub_Header")
    tab_create_oci_clear_button.add(
        [
            tab_create_oci_cred_user_ocid_text,
            tab_create_oci_cred_tenancy_ocid_text,
            tab_create_oci_cred_fingerprint_text,
            tab_create_oci_cred_private_key_file
        ]
    )

    tab_create_oci_cred_button.click(
        create_oci_cred,
        inputs=[
            tab_create_oci_cred_user_ocid_text,
            tab_create_oci_cred_tenancy_ocid_text,
            tab_create_oci_cred_fingerprint_text,
            tab_create_oci_cred_private_key_file,
            tab_create_oci_cred_region_text,
            lang_state,
        ],
        outputs=[
            tab_create_oci_cred_sql_accordion,
            tab_create_oci_cred_sql_text
        ]
    )

    tab_create_oci_cred_test_button.click(
        test_oci_cred,
        inputs=[
            tab_create_oci_cred_test_query_text
        ],
        outputs=[
            tab_create_oci_cred_test_vector_text
        ]
    )

    tab_create_openai_cred_button.click(
        create_openai_compatible_cred,
        inputs=[
            tab_create_openai_cred_base_url_text,
            tab_create_openai_cred_api_key_text,
            tab_create_openai_cred_model_text,
            tab_create_openai_cred_project_text,
            tab_chat_with_llm_answer_checkbox_group,
            tab_chat_document_llm_answer_checkbox_group,
            lang_state,
        ],
        outputs=[
            tab_create_openai_cred_base_url_text,
            tab_create_openai_cred_api_key_text,
            tab_create_openai_cred_model_text,
            tab_create_openai_cred_project_text,
            tab_chat_with_llm_answer_checkbox_group,
            tab_chat_document_llm_answer_checkbox_group,
            tab_chat_with_llm_openai_compatible_accordion,
            tab_chat_document_llm_openai_compatible_accordion,
            openai_compatible_llm_name_state,
        ]
    )

    tab_create_langfuse_cred_button.click(
        create_langfuse_cred,
        inputs=[
            tab_create_langfuse_cred_secret_key_text,
            tab_create_langfuse_cred_public_key_text,
            tab_create_langfuse_cred_host_text,
            lang_state,
        ],
        outputs=[
            tab_create_langfuse_cred_secret_key_text,
            tab_create_langfuse_cred_public_key_text,
            tab_create_langfuse_cred_host_text
        ]
    )

    tab_chat_with_llm_answer_checkbox_group.change(
        set_chat_llm_answer,
        inputs=[
            tab_chat_with_llm_answer_checkbox_group
        ],
        outputs=[
            tab_chat_with_llm_oci_xai_grok_4_accordion,
            tab_chat_with_llm_oci_cohere_command_a_accordion,
            tab_chat_with_llm_oci_meta_llama_4_scout_accordion,
            tab_chat_with_llm_openai_compatible_accordion,
        ]
    )

    tab_chat_with_llm_clear_button.add(
        [
            tab_chat_with_llm_query_image,
            tab_chat_with_llm_query_text,
            tab_chat_with_llm_answer_checkbox_group,
            tab_chat_with_oci_xai_grok_4_answer_text,
            tab_chat_with_oci_cohere_command_a_answer_text,
            tab_chat_with_oci_meta_llama_4_scout_answer_text,
            tab_chat_with_openai_compatible_answer_text,
        ]
    )

    tab_chat_with_llm_chat_button.click(
        chat_stream,
        inputs=[
            tab_chat_with_llm_system_text,
            tab_chat_with_llm_query_image,
            tab_chat_with_llm_query_text,
            tab_chat_with_llm_answer_checkbox_group,
            lang_state,
        ],
        outputs=[
            tab_chat_with_oci_xai_grok_4_answer_text,
            tab_chat_with_oci_cohere_command_a_answer_text,
            tab_chat_with_oci_meta_llama_4_scout_answer_text,
            tab_chat_with_openai_compatible_answer_text,
        ]
    )

    tab_create_table_button.click(
        create_table,
        inputs=[lang_state],
        outputs=[
            tab_create_table_sql_accordion,
            tab_create_table_sql_text
        ]
    )

    tab_convert_document_convert_pdf_to_markdown_button.click(
        fn=convert_pdf_to_markdown,
        inputs=[tab_convert_document_convert_pdf_to_markdown_file_text, lang_state],
        outputs=[
            tab_convert_document_convert_pdf_to_markdown_file_text,
            tab_load_document_file_text
        ]
    )

    tab_convert_excel_to_text_button.click(
        convert_excel_to_text_document,
        inputs=[
            tab_convert_document_convert_excel_to_text_file_text,
            tab_convert_document_excel_excluded_sheets,
            tab_convert_document_excel_include_hidden,
            tab_convert_document_excel_mode,
            tab_convert_document_excel_max_block_chars,
            lang_state,
        ],
        outputs=[
            tab_convert_document_convert_excel_to_text_file_text,
            tab_load_document_file_text,
        ],
    )

    tab_convert_word_to_text_button.click(
        convert_word_to_text_document,
        inputs=[
            tab_convert_document_convert_word_to_text_file_text,
            tab_convert_document_word_max_block_chars,
            lang_state,
        ],
        outputs=[
            tab_convert_document_convert_word_to_text_file_text,
            tab_load_document_file_text,
        ],
    )

    tab_convert_xml_to_text_button.click(
        convert_xml_to_text_document,
        inputs=[
            tab_convert_document_convert_xml_to_text_file_text,
            tab_convert_document_convert_xml_global_tag_text,
            tab_convert_document_convert_xml_fixed_tag_text,
            tab_convert_document_convert_xml_replace_tag_text,
            tab_convert_document_convert_xml_prefix_tag_text,
            tab_convert_document_convert_xml_main_tag_text,
            tab_convert_document_convert_xml_suffix_tag_text,
            tab_convert_document_convert_xml_merge_checkbox,
            lang_state,
        ],
        outputs=[
            tab_convert_document_convert_xml_to_text_file_text,
            tab_convert_document_convert_xml_global_tag_text,
            tab_convert_document_convert_xml_fixed_tag_text,
            tab_convert_document_convert_xml_replace_tag_text,
            tab_convert_document_convert_xml_prefix_tag_text,
            tab_convert_document_convert_xml_main_tag_text,
            tab_convert_document_convert_xml_suffix_tag_text,
            tab_convert_document_convert_xml_merge_checkbox,
            tab_load_document_file_text,
        ],
    )

    tab_convert_json_to_text_button.click(
        convert_json_to_text_document,
        inputs=[
            tab_convert_document_convert_json_to_text_file_text,
            lang_state,
        ],
        outputs=[
            tab_convert_document_convert_json_to_text_file_text,
            tab_load_document_file_text,
        ],
    )

    tab_load_document_load_button.click(
        load_document,
        inputs=[
            tab_load_document_file_text,
            tab_load_document_server_directory_text,
            tab_load_document_metadata_text,
            lang_state,
        ],
        outputs=[
            tab_load_document_output_sql_text,
            tab_load_document_doc_id_text,
            tab_load_document_page_count_text,
            tab_load_document_page_content_text
        ],
    )

    tab_split_document.select(
        refresh_doc_list,
        inputs=[],
        outputs=[
            tab_split_document_doc_id_radio,
            tab_delete_document_doc_ids_checkbox_group,
            tab_chat_document_doc_id_checkbox_group
        ]
    ).then(
        reset_document_chunks_result_dataframe,
        inputs=[],
        outputs=[
            tab_split_document_chunks_result_dataframe,
        ]
    ).then(
        reset_document_chunks_result_detail,
        inputs=[],
        outputs=[
            tab_split_document_chunks_result_detail_chunk_id,
            tab_split_document_chunks_result_detail_chunk_data,
        ]
    )

    tab_split_document_split_button.click(
        split_document_by_unstructured,
        inputs=[
            tab_split_document_doc_id_radio,
            tab_split_document_chunks_by_radio,
            tab_split_document_chunks_max_slider,
            tab_split_document_chunks_overlap_slider,
            tab_split_document_chunks_split_by_radio,
            tab_split_document_chunks_split_by_custom_text,
            tab_split_document_chunks_language_radio,
            tab_split_document_chunks_normalize_radio,
            tab_split_document_chunks_normalize_options_checkbox_group,
            lang_state,
        ],
        outputs=[
            tab_split_document_output_sql_text,
            tab_split_document_chunks_count,
            tab_split_document_chunks_result_dataframe
        ]
    ).then(
        reset_document_chunks_result_detail,
        inputs=[],
        outputs=[
            tab_split_document_chunks_result_detail_chunk_id,
            tab_split_document_chunks_result_detail_chunk_data,
        ]
    )

    tab_split_document_chunks_result_dataframe.select(
        on_select_split_document_chunks_result,
        inputs=[
            tab_split_document_chunks_result_dataframe,
        ],
        outputs=[
            tab_split_document_chunks_result_detail_chunk_id,
            tab_split_document_chunks_result_detail_chunk_data,
        ]
    )

    tab_split_document_chunks_result_detail_update_button.click(
        update_document_chunks_result_detail,
        inputs=[
            tab_split_document_doc_id_radio,
            tab_split_document_chunks_result_dataframe,
            tab_split_document_chunks_result_detail_chunk_id,
            tab_split_document_chunks_result_detail_chunk_data,
            lang_state,
        ],
        outputs=[
            tab_split_document_chunks_result_dataframe,
            tab_split_document_chunks_result_detail_chunk_id,
            tab_split_document_chunks_result_detail_chunk_data,
        ]
    )

    tab_split_document_embed_save_button.click(
        embed_save_document_by_unstructured,
        inputs=[
            tab_split_document_doc_id_radio,
            tab_split_document_chunks_by_radio,
            tab_split_document_chunks_max_slider,
            tab_split_document_chunks_overlap_slider,
            tab_split_document_chunks_split_by_radio,
            tab_split_document_chunks_split_by_custom_text,
            tab_split_document_chunks_language_radio,
            tab_split_document_chunks_normalize_radio,
            tab_split_document_chunks_normalize_options_checkbox_group,
            lang_state,
        ],
        outputs=[
            tab_split_document_output_sql_text,
            tab_split_document_chunks_count,
            tab_split_document_chunks_result_dataframe
        ],
    )

    tab_delete_document.select(
        refresh_doc_list,
        inputs=[],
        outputs=[
            tab_split_document_doc_id_radio,
            tab_delete_document_doc_ids_checkbox_group,
            tab_chat_document_doc_id_checkbox_group
        ]
    )

    tab_delete_document_delete_button.click(
        delete_document,
        inputs=[
            tab_delete_document_server_directory_text,
            tab_delete_document_doc_ids_checkbox_group,
            lang_state,
        ],
        outputs=[
            tab_delete_document_delete_sql,
            tab_split_document_doc_id_radio,
            tab_delete_document_doc_ids_checkbox_group,
            tab_chat_document_doc_id_checkbox_group,
        ]
    )

    tab_chat_document.select(
        refresh_doc_list,
        inputs=[],
        outputs=[
            tab_split_document_doc_id_radio,
            tab_delete_document_doc_ids_checkbox_group,
            tab_chat_document_doc_id_checkbox_group
        ]
    )

    tab_chat_document_doc_id_all_checkbox.change(
        lambda x: gr.CheckboxGroup(interactive=False, value=[]) if x else
        gr.CheckboxGroup(interactive=True, value=[]),
        tab_chat_document_doc_id_all_checkbox,
        tab_chat_document_doc_id_checkbox_group
    )

    tab_chat_document_llm_answer_checkbox_group.change(
        set_chat_llm_answer,
        inputs=[
            tab_chat_document_llm_answer_checkbox_group
        ],
        outputs=[
            tab_chat_document_llm_oci_xai_grok_4_accordion,
            tab_chat_document_llm_oci_cohere_command_a_accordion,
            tab_chat_document_llm_oci_meta_llama_4_scout_accordion,
            tab_chat_document_llm_openai_compatible_accordion,
        ]
    ).then(
        set_image_answer_visibility,
        inputs=[
            tab_chat_document_llm_answer_checkbox_group,
            tab_chat_document_use_image_checkbox
        ],
        outputs=[
            tab_chat_document_llm_oci_xai_grok_4_image_accordion,
            tab_chat_document_llm_oci_meta_llama_4_scout_image_accordion,
            tab_chat_document_llm_openai_compatible_image_accordion,
        ]
    )

    tab_chat_document_llm_evaluation_checkbox.change(
        lambda x: (
            gr.Row(visible=True),
            gr.Row(visible=True)
        ) if x else (
            gr.Row(visible=False),
            gr.Row(visible=False)
        ),
        tab_chat_document_llm_evaluation_checkbox,
        [
            tab_chat_document_system_message_row,
            tab_chat_document_standard_answer_row
        ]
    ).then(
        set_chat_llm_evaluation,
        inputs=[
            tab_chat_document_llm_evaluation_checkbox
        ],
        outputs=[
            tab_chat_document_llm_oci_xai_grok_4_evaluation_accordion,
            tab_chat_document_llm_oci_cohere_command_a_evaluation_accordion,
            tab_chat_document_llm_oci_meta_llama_4_scout_evaluation_accordion,
            tab_chat_document_llm_openai_compatible_evaluation_accordion,
        ]
    )

    tab_chat_document_generate_query_radio.change(
        lambda x: (gr.Textbox(value=""),
                   gr.Textbox(value=""),
                   gr.Textbox(value="")),
        inputs=[
            tab_chat_document_generate_query_radio
        ],
        outputs=[
            tab_chat_document_sub_query1_text,
            tab_chat_document_sub_query2_text,
            tab_chat_document_sub_query3_text
        ]
    )

    # 画像を使って回答チェックボックスの変更イベント
    tab_chat_document_use_image_checkbox.change(
        lambda x: (gr.Accordion(visible=x), gr.Slider(visible=x), gr.Radio(visible=x)) if x else (
            gr.Accordion(visible=False), gr.Slider(visible=False), gr.Radio(visible=False)),
        inputs=[tab_chat_document_use_image_checkbox],
        outputs=[
            tab_chat_document_image_prompt_accordion,
            tab_chat_document_image_limit_k_slider,
            tab_chat_document_single_image_processing_radio,
        ]
    ).then(
        set_image_answer_visibility,
        inputs=[
            tab_chat_document_llm_answer_checkbox_group,
            tab_chat_document_use_image_checkbox
        ],
        outputs=[
            tab_chat_document_llm_oci_xai_grok_4_image_accordion,
            tab_chat_document_llm_oci_meta_llama_4_scout_image_accordion,
            tab_chat_document_llm_openai_compatible_image_accordion,
        ]
    )

    tab_chat_document_chat_document_button.click(
        lambda: gr.DownloadButton(visible=False),
        outputs=[tab_chat_document_download_output_button]
    ).then(
        reset_all_llm_messages,
        inputs=[],
        outputs=[
            tab_chat_document_oci_xai_grok_4_answer_text,
            tab_chat_document_oci_cohere_command_a_answer_text,
            tab_chat_document_oci_meta_llama_4_scout_answer_text,
            tab_chat_document_openai_compatible_answer_text,
        ]
    ).then(
        reset_image_answers,
        inputs=[],
        outputs=[
            tab_chat_document_oci_xai_grok_4_image_answer_text,
            tab_chat_document_oci_meta_llama_4_scout_image_answer_text,
            tab_chat_document_openai_compatible_image_answer_text,
        ]
    ).then(
        reset_llm_evaluations,
        inputs=[],
        outputs=[
            tab_chat_document_oci_xai_grok_4_evaluation_text,
            tab_chat_document_oci_cohere_command_a_evaluation_text,
            tab_chat_document_oci_meta_llama_4_scout_evaluation_text,
            tab_chat_document_openai_compatible_evaluation_text,
        ]
    ).then(
        reset_eval_by_human_result,
        inputs=[],
        outputs=[
            tab_chat_document_oci_xai_grok_4_answer_human_eval_feedback_radio,
            tab_chat_document_oci_xai_grok_4_answer_human_eval_feedback_text,
            tab_chat_document_oci_cohere_command_a_answer_human_eval_feedback_radio,
            tab_chat_document_oci_cohere_command_a_answer_human_eval_feedback_text,
            tab_chat_document_oci_meta_llama_4_scout_answer_human_eval_feedback_radio,
            tab_chat_document_oci_meta_llama_4_scout_answer_human_eval_feedback_text,
            tab_chat_document_openai_compatible_answer_human_eval_feedback_radio,
            tab_chat_document_openai_compatible_answer_human_eval_feedback_text,
        ]
    ).then(
        generate_query,
        inputs=[
            tab_chat_document_query_text,
            tab_chat_document_generate_query_radio,
            lang_state,
        ],
        outputs=[
            tab_chat_document_sub_query1_text,
            tab_chat_document_sub_query2_text,
            tab_chat_document_sub_query3_text,
        ]
    ).then(
        search_document,
        inputs=[
            tab_chat_document_reranker_model_radio,
            tab_chat_document_reranker_top_k_slider,
            tab_chat_document_reranker_threshold_slider,
            tab_chat_document_threshold_value_slider,
            tab_chat_document_top_k_slider,
            tab_chat_document_doc_id_all_checkbox,
            tab_chat_document_doc_id_checkbox_group,
            tab_chat_document_text_search_checkbox,
            tab_chat_document_text_search_k_slider,
            tab_chat_document_document_metadata_text,
            tab_chat_document_query_text,
            tab_chat_document_sub_query1_text,
            tab_chat_document_sub_query2_text,
            tab_chat_document_sub_query3_text,
            tab_chat_document_partition_by_k_slider,
            tab_chat_document_answer_by_one_checkbox,
            tab_chat_document_extend_first_chunk_size,
            tab_chat_document_extend_around_chunk_size,
            tab_chat_document_use_image_checkbox,
            lang_state,
        ],
        outputs=[
            tab_chat_document_output_sql_text,
            tab_chat_document_searched_data_summary_text,
            tab_chat_document_searched_result_dataframe
        ]
    ).then(
        chat_document,
        inputs=[
            tab_chat_document_searched_result_dataframe,
            tab_chat_document_llm_answer_checkbox_group,
            tab_chat_document_include_citation_checkbox,
            tab_chat_document_include_current_time_checkbox,
            tab_chat_document_use_image_checkbox,
            tab_chat_document_query_text,
            tab_chat_document_doc_id_all_checkbox,
            tab_chat_document_doc_id_checkbox_group,
            tab_chat_document_rag_prompt_text,
            lang_state,
        ],
        outputs=[
            tab_chat_document_oci_xai_grok_4_answer_text,
            tab_chat_document_oci_cohere_command_a_answer_text,
            tab_chat_document_oci_meta_llama_4_scout_answer_text,
            tab_chat_document_openai_compatible_answer_text,
        ]
    ).then(
        append_citation,
        inputs=[
            tab_chat_document_searched_result_dataframe,
            tab_chat_document_llm_answer_checkbox_group,
            tab_chat_document_include_citation_checkbox,
            tab_chat_document_use_image_checkbox,
            tab_chat_document_query_text,
            tab_chat_document_doc_id_all_checkbox,
            tab_chat_document_doc_id_checkbox_group,
            tab_chat_document_oci_xai_grok_4_answer_text,
            tab_chat_document_oci_cohere_command_a_answer_text,
            tab_chat_document_oci_meta_llama_4_scout_answer_text,
            tab_chat_document_openai_compatible_answer_text,
            lang_state,
        ],
        outputs=[
            tab_chat_document_oci_xai_grok_4_answer_text,
            tab_chat_document_oci_cohere_command_a_answer_text,
            tab_chat_document_oci_meta_llama_4_scout_answer_text,
            tab_chat_document_openai_compatible_answer_text,
        ]
    ).then(
        process_image_answers_streaming,
        inputs=[
            tab_chat_document_searched_result_dataframe,
            tab_chat_document_use_image_checkbox,
            tab_chat_document_single_image_processing_radio,
            tab_chat_document_llm_answer_checkbox_group,
            tab_chat_document_query_text,
            tab_chat_document_oci_xai_grok_4_image_answer_text,
            tab_chat_document_oci_meta_llama_4_scout_image_answer_text,
            tab_chat_document_openai_compatible_image_answer_text,
            tab_chat_document_image_limit_k_slider,
            tab_chat_document_image_prompt_text,
            lang_state,
        ],
        outputs=[
            tab_chat_document_oci_xai_grok_4_image_answer_text,
            tab_chat_document_oci_meta_llama_4_scout_image_answer_text,
            tab_chat_document_openai_compatible_image_answer_text,
        ]
    ).then(
        eval_by_ragas,
        inputs=[
            tab_chat_document_query_text,
            tab_chat_document_doc_id_all_checkbox,
            tab_chat_document_doc_id_checkbox_group,
            tab_chat_document_searched_result_dataframe,
            tab_chat_document_llm_answer_checkbox_group,
            tab_chat_document_llm_evaluation_checkbox,
            tab_chat_document_use_image_checkbox,
            tab_chat_document_system_message_text,
            tab_chat_document_standard_answer_text,
            tab_chat_document_oci_xai_grok_4_answer_text,
            tab_chat_document_oci_cohere_command_a_answer_text,
            tab_chat_document_oci_meta_llama_4_scout_answer_text,
            tab_chat_document_openai_compatible_answer_text,
            lang_state,
        ],
        outputs=[
            tab_chat_document_oci_xai_grok_4_evaluation_text,
            tab_chat_document_oci_cohere_command_a_evaluation_text,
            tab_chat_document_oci_meta_llama_4_scout_evaluation_text,
            tab_chat_document_openai_compatible_evaluation_text,
        ]
    ).then(
        generate_download_file,
        inputs=[
            tab_chat_document_searched_result_dataframe,
            tab_chat_document_llm_answer_checkbox_group,
            tab_chat_document_include_citation_checkbox,
            tab_chat_document_use_image_checkbox,
            tab_chat_document_llm_evaluation_checkbox,
            tab_chat_document_query_text,
            tab_chat_document_doc_id_all_checkbox,
            tab_chat_document_doc_id_checkbox_group,
            tab_chat_document_standard_answer_text,
            tab_chat_document_oci_xai_grok_4_answer_text,
            tab_chat_document_oci_cohere_command_a_answer_text,
            tab_chat_document_oci_meta_llama_4_scout_answer_text,
            tab_chat_document_openai_compatible_answer_text,
            tab_chat_document_oci_xai_grok_4_evaluation_text,
            tab_chat_document_oci_cohere_command_a_evaluation_text,
            tab_chat_document_oci_meta_llama_4_scout_evaluation_text,
            tab_chat_document_openai_compatible_evaluation_text,
            tab_chat_document_oci_xai_grok_4_image_answer_text,
            tab_chat_document_oci_meta_llama_4_scout_image_answer_text,
            tab_chat_document_openai_compatible_image_answer_text,
            lang_state,
        ],
        outputs=[
            tab_chat_document_download_output_button
        ]
    ).then(
        set_query_id_state,
        inputs=[],
        outputs=[
            query_id_state,
        ]
    ).then(
        insert_query_result,
        inputs=[
            tab_chat_document_searched_result_dataframe,
            query_id_state,
            tab_chat_document_query_text,
            tab_chat_document_doc_id_all_checkbox,
            tab_chat_document_doc_id_checkbox_group,
            tab_chat_document_output_sql_text,
            tab_chat_document_llm_answer_checkbox_group,
            tab_chat_document_llm_evaluation_checkbox,
            tab_chat_document_standard_answer_text,
            tab_chat_document_oci_xai_grok_4_answer_text,
            tab_chat_document_oci_cohere_command_a_answer_text,
            tab_chat_document_oci_meta_llama_4_scout_answer_text,
            tab_chat_document_openai_compatible_answer_text,
            tab_chat_document_oci_xai_grok_4_evaluation_text,
            tab_chat_document_oci_cohere_command_a_evaluation_text,
            tab_chat_document_oci_meta_llama_4_scout_evaluation_text,
            tab_chat_document_openai_compatible_evaluation_text,
            tab_chat_document_oci_xai_grok_4_image_answer_text,
            tab_chat_document_oci_meta_llama_4_scout_image_answer_text,
            tab_chat_document_openai_compatible_image_answer_text,
        ],
        outputs=[]
    )

    tab_chat_document_oci_xai_grok_4_answer_human_eval_feedback_send_button.click(
        eval_by_human,
        inputs=[
            query_id_state,
            gr.State(value="oci_xai/grok-4.3"),
            tab_chat_document_oci_xai_grok_4_answer_human_eval_feedback_radio,
            tab_chat_document_oci_xai_grok_4_answer_human_eval_feedback_text,
        ],
        outputs=[
            tab_chat_document_oci_xai_grok_4_answer_human_eval_feedback_radio,
            tab_chat_document_oci_xai_grok_4_answer_human_eval_feedback_text,
        ]
    )

    tab_chat_document_oci_cohere_command_a_answer_human_eval_feedback_send_button.click(
        eval_by_human,
        inputs=[
            query_id_state,
            gr.State(value="oci_cohere/command-a"),
            tab_chat_document_oci_cohere_command_a_answer_human_eval_feedback_radio,
            tab_chat_document_oci_cohere_command_a_answer_human_eval_feedback_text,
        ],
        outputs=[
            tab_chat_document_oci_cohere_command_a_answer_human_eval_feedback_radio,
            tab_chat_document_oci_cohere_command_a_answer_human_eval_feedback_text,
        ]
    )

    tab_chat_document_oci_meta_llama_4_scout_answer_human_eval_feedback_send_button.click(
        eval_by_human,
        inputs=[
            query_id_state,
            gr.State(value="oci_meta/llama-4-scout-17b-16e-instruct"),
            tab_chat_document_oci_meta_llama_4_scout_answer_human_eval_feedback_radio,
            tab_chat_document_oci_meta_llama_4_scout_answer_human_eval_feedback_text,
        ],
        outputs=[
            tab_chat_document_oci_meta_llama_4_scout_answer_human_eval_feedback_radio,
            tab_chat_document_oci_meta_llama_4_scout_answer_human_eval_feedback_text,
        ]
    )

    tab_chat_document_openai_compatible_answer_human_eval_feedback_send_button.click(
        eval_by_human,
        inputs=[
            query_id_state,
            openai_compatible_llm_name_state,
            tab_chat_document_openai_compatible_answer_human_eval_feedback_radio,
            tab_chat_document_openai_compatible_answer_human_eval_feedback_text,
        ],
        outputs=[
            tab_chat_document_openai_compatible_answer_human_eval_feedback_radio,
            tab_chat_document_openai_compatible_answer_human_eval_feedback_text,
        ]
    )

    tab_download_eval_result_generate_button.click(
        generate_eval_result_file,
        inputs=[lang_state],
        outputs=[
            tab_download_eval_result_download_button,
        ]
    )

    # RAGPrompt設定のイベントハンドラー
    def save_rag_prompt(prompt_text, lang=DEFAULT_LANGUAGE):
        """RAGPromptを保存する"""
        try:
            update_langgpt_rag_prompt(prompt_text)
            return gr.Info(t("info_prompt_saved", lang))
        except Exception as e:
            return gr.Warning(t("warn_prompt_save_failed", lang, error=str(e)))

    def reset_rag_prompt():
        """RAGPromptをデフォルトに戻す"""
        default_prompt = get_langgpt_rag_prompt("{{context}}", "{{query_text}}", False, False)
        update_langgpt_rag_prompt(default_prompt)
        return default_prompt

    tab_chat_document_rag_prompt_save_button.click(
        save_rag_prompt,
        inputs=[tab_chat_document_rag_prompt_text, lang_state],
        outputs=[]
    )

    tab_chat_document_rag_prompt_reset_button.click(
        reset_rag_prompt,
        inputs=[],
        outputs=[tab_chat_document_rag_prompt_text]
    )

    def reset_image_prompt():
        """VisionPromptをデフォルトに戻す"""
        default_prompt = get_image_qa_prompt("{{query_text}}")
        update_image_qa_prompt(default_prompt)
        return default_prompt

    tab_chat_document_image_prompt_reset_button.click(
        reset_image_prompt,
        inputs=[],
        outputs=[tab_chat_document_image_prompt_text]
    )

    def _build_lang_targets(target_lang, current_test_query, adb_map):
        is_en = target_lang == "en"
        openai_msg_label = get_openai_compatible_message_label(target_lang)
        default_en_q = t("oci_test_text_default", "en")
        default_ja_q = t("oci_test_text_default", "ja")
        if (current_test_query or "").strip() in ("", default_en_q, default_ja_q):
            test_query_update = gr.update(
                label=t("oci_test_text_label", target_lang),
                value=t("oci_test_text_default", target_lang),
            )
        else:
            test_query_update = gr.update(label=t("oci_test_text_label", target_lang))

        adb_map_val = adb_map if isinstance(adb_map, dict) else {}
        adb_df_label = (
            t("adb_df_label_count", target_lang, count=len(adb_map_val))
            if adb_map_val
            else t("adb_df_label_zero", target_lang)
        )

        pairs = [
            (lang_state, target_lang),
            (
                lang_en_btn,
                gr.update(
                    variant="primary" if is_en else "secondary",
                    elem_classes=["lang_btn", "lang_btn_active"] if is_en else ["lang_btn"],
                ),
            ),
            (
                lang_ja_btn,
                gr.update(
                    variant="primary" if not is_en else "secondary",
                    elem_classes=["lang_btn", "lang_btn_active"] if not is_en else ["lang_btn"],
                ),
            ),
            (
                guide_en_btn,
                gr.update(
                    variant="primary" if is_en else "secondary",
                    elem_classes=["lang_btn", "lang_btn_active"] if is_en else ["lang_btn"],
                ),
            ),
            (
                guide_ja_btn,
                gr.update(
                    variant="primary" if not is_en else "secondary",
                    elem_classes=["lang_btn", "lang_btn_active"] if not is_en else ["lang_btn"],
                ),
            ),
            (guide_title_md, gr.update(value=t("guide_title", target_lang))),
            (guide_close_btn, gr.update(value=t("guide_back_btn", target_lang))),
            (guide_body_md, gr.update(value=t("guide_body", target_lang))),
            (guide_bottom_close_btn, gr.update(value=t("guide_back_btn", target_lang))),
            (app_title_md, gr.update(value=t("app_title", target_lang))),
            (app_subtitle_md, gr.update(value=t("app_subtitle", target_lang))),
            (footer_disclaimer_md, gr.update(value=t("footer_disclaimer", target_lang))),
            # Tabs
            (tab_setting, gr.update(label=t("tab_setting", target_lang))),
            (tab_create_oci_cred, gr.update(label=t("tab_create_oci_cred", target_lang))),
            (tab_adb, gr.update(label=t("tab_adb", target_lang))),
            (tab_create_table, gr.update(label=t("tab_create_table", target_lang))),
            (tab_create_openai_cred, gr.update(label=t("tab_create_openai_cred", target_lang))),
            (tab_create_langfuse_cred, gr.update(label=t("tab_create_langfuse_cred", target_lang))),
            (tab_llm_evaluation, gr.update(label=t("tab_llm_evaluation", target_lang))),
            (tab_chat_with_llm, gr.update(label=t("tab_chat_with_llm", target_lang))),
            (tab_rag_evaluation, gr.update(label=t("tab_rag_evaluation", target_lang))),
            (tab_convert_document, gr.update(label=t("tab_convert_document", target_lang))),
            (tab_load_document, gr.update(label=t("tab_load_document", target_lang))),
            (tab_split_document, gr.update(label=t("tab_split_document", target_lang))),
            (tab_delete_document, gr.update(label=t("tab_delete_document", target_lang))),
            (tab_chat_document, gr.update(label=t("tab_chat_document", target_lang))),
            (tab_download_eval_result, gr.update(label=t("tab_download_eval_result", target_lang))),
            # Environment Settings
            (tab_create_oci_cred_sql_accordion, gr.update(label=t("used_sql", target_lang))),
            (tab_create_oci_clear_button, gr.update(value=t("clear", target_lang))),
            (tab_create_oci_cred_button, gr.update(value=t("configure_reconfigure", target_lang))),
            (tab_create_oci_cred_test_accordion, gr.update(label=t("oci_test_accordion", target_lang))),
            (tab_create_oci_cred_test_query_text, test_query_update),
            (tab_create_oci_cred_test_vector_text, gr.update(label=t("oci_test_vector_label", target_lang))),
            (tab_create_oci_cred_test_button, gr.update(value=t("test", target_lang))),
            (adb_components["fetch_btn"], gr.update(value=t("adb_fetch_btn", target_lang))),
            (adb_components["adb_list_df"], gr.update(value=_mp_to_df(adb_map_val, target_lang), label=adb_df_label)),
            (adb_components["start_btn"], gr.update(value=t("adb_start_btn", target_lang))),
            (adb_components["stop_btn"], gr.update(value=t("adb_stop_btn", target_lang))),
            (tab_create_table_sql_accordion, gr.update(label=t("used_sql", target_lang))),
            (tab_create_table_button, gr.update(value=t("create_recreate", target_lang))),
            (tab_create_openai_cred_project_text, gr.update(label=t("project_optional", target_lang))),
            (tab_create_openai_cred_button, gr.update(value=t("configure_reconfigure", target_lang))),
            (tab_create_langfuse_cred_button, gr.update(value=t("configure_reconfigure", target_lang))),
            # LLM Evaluation -> Chat with LLM
            (tab_chat_with_llm_answer_checkbox_group, gr.update(label=t("llm_models_required", target_lang))),
            (tab_chat_with_llm_oci_xai_grok_4_accordion, gr.update(label=t("grok_messages", target_lang))),
            (tab_chat_with_llm_oci_cohere_command_a_accordion, gr.update(label=t("command_a_messages", target_lang))),
            (tab_chat_with_llm_oci_meta_llama_4_scout_accordion, gr.update(label=t("llama_scout_messages", target_lang))),
            (tab_chat_with_llm_openai_compatible_accordion, gr.update(label=openai_msg_label)),
            (tab_chat_with_llm_system_accordion, gr.update(label=t("system_message", target_lang))),
            (tab_chat_with_llm_system_text, gr.update(label=t("system_message_required", target_lang))),
            (tab_chat_with_llm_image_accordion, gr.update(label=t("chat_image_accordion", target_lang))),
            (tab_chat_with_llm_query_text, gr.update(label=t("user_message_required", target_lang))),
            (tab_chat_with_llm_clear_button, gr.update(value=t("clear", target_lang))),
            (tab_chat_with_llm_chat_button, gr.update(value=t("send", target_lang))),
            # Step-0 Preprocessing
            (tab_convert_document_convert_pdf_to_markdown_file_text, gr.update(label=t("source_file_required", target_lang))),
            (tab_convert_document_convert_pdf_to_markdown_button, gr.update(value=t("convert_pdf_to_md_btn", target_lang))),
            (tab_convert_document_convert_excel_to_text_file_text, gr.update(label=t("source_file_required", target_lang))),
            (tab_convert_excel_settings_accordion, gr.update(label=t("structured_settings", target_lang))),
            (tab_convert_document_excel_mode, gr.update(label=t("conversion_mode", target_lang), choices=get_excel_mode_choices(target_lang))),
            (tab_convert_document_excel_excluded_sheets, gr.update(label=t("excluded_sheets", target_lang), info=t("excluded_sheets_info", target_lang))),
            (tab_convert_document_excel_include_hidden, gr.update(label=t("include_hidden_sheets", target_lang))),
            (tab_convert_document_excel_max_block_chars, gr.update(label=t("max_block_chars", target_lang))),
            (tab_convert_excel_to_text_button, gr.update(value=t("convert_excel_to_text_btn", target_lang))),
            (tab_convert_document_convert_word_to_text_file_text, gr.update(label=t("source_file_required", target_lang))),
            (tab_convert_document_word_max_block_chars, gr.update(label=t("max_block_chars", target_lang))),
            (tab_convert_word_to_text_button, gr.update(value=t("convert_word_to_text_btn", target_lang))),
            (tab_convert_document_convert_xml_to_text_file_text, gr.update(label=t("source_file_utf8_required", target_lang))),
            (tab_convert_xml_tag_settings_accordion, gr.update(label=t("tag_settings", target_lang))),
            (tab_convert_document_convert_xml_prefix_tag_text, gr.update(label=t("prefix_tag_label", target_lang), info=t("prefix_tag_info", target_lang))),
            (tab_convert_document_convert_xml_main_tag_text, gr.update(label=t("main_tag_label", target_lang), info=t("main_tag_info", target_lang))),
            (tab_convert_document_convert_xml_merge_checkbox, gr.update(label=t("merge_label", target_lang), info=t("merge_info", target_lang))),
            (tab_convert_document_convert_xml_global_tag_text, gr.update(label=t("global_tag_label", target_lang), info=t("global_tag_info", target_lang))),
            (tab_convert_document_convert_xml_fixed_tag_text, gr.update(label=t("fixed_tag_label", target_lang), info=t("fixed_tag_info", target_lang))),
            (tab_convert_document_convert_xml_replace_tag_text, gr.update(label=t("replace_tag_label", target_lang), info=t("replace_tag_info", target_lang))),
            (tab_convert_document_convert_xml_suffix_tag_text, gr.update(label=t("suffix_tag_label", target_lang), info=t("suffix_tag_info", target_lang))),
            (tab_convert_xml_to_text_button, gr.update(value=t("convert_xml_to_text_btn", target_lang))),
            (tab_convert_document_convert_json_to_text_file_text, gr.update(label=t("source_file_utf8_required", target_lang))),
            (tab_convert_json_to_text_button, gr.update(value=t("convert_json_to_text_btn", target_lang))),
            # Step-1 Load
            (tab_load_document_sql_accordion, gr.update(label=t("used_sql", target_lang))),
            (tab_load_document_output_sql_text, gr.update(label=t("used_sql", target_lang))),
            (tab_load_document_page_count_text, gr.update(label=t("page_count", target_lang))),
            (tab_load_document_page_content_text, gr.update(label=t("content_preview", target_lang))),
            (tab_load_document_file_text, gr.update(label=t("load_file_required", target_lang))),
            (tab_load_document_server_directory_text, gr.update(label=t("server_directory_required", target_lang))),
            (tab_load_document_metadata_text, gr.update(label=t("metadata_optional", target_lang), info=t("metadata_optional_info", target_lang))),
            (tab_load_document_load_button, gr.update(value=t("load_btn", target_lang))),
            # Step-2 Split, Vectorize & Save
            (tab_split_document_chunks_settings_accordion, gr.update(label=t("chunks_settings_accordion", target_lang))),
            (tab_split_document_chunks_language_radio, gr.update(info=t("chunks_language_info", target_lang))),
            (tab_split_document_chunks_by_radio, gr.update(info=t("chunks_by_info", target_lang))),
            (tab_split_document_chunks_split_by_radio, gr.update(info=t("chunks_split_by_info", target_lang))),
            (tab_split_document_chunks_split_by_custom_text, gr.update(label=t("chunks_custom_label", target_lang), info=t("chunks_custom_info", target_lang))),
            (tab_split_document_chunks_normalize_radio, gr.update(info=t("chunks_normalize_info", target_lang))),
            (tab_split_document_chunks_normalize_options_checkbox_group, gr.update(label=t("chunks_normalize_options_label", target_lang), info=t("chunks_normalize_options_info", target_lang))),
            (tab_split_document_doc_id_radio, gr.update(label=t("documents_required", target_lang))),
            (tab_split_document_split_button, gr.update(value=t("split_btn", target_lang))),
            (tab_split_document_embed_save_button, gr.update(value=t("embed_save_btn", target_lang))),
            (tab_split_document_sql_accordion, gr.update(label=t("used_sql", target_lang))),
            (tab_split_document_output_sql_text, gr.update(label=t("used_sql", target_lang))),
            (tab_split_document_chunks_count, gr.update(label=t("chunks_count", target_lang))),
            (tab_split_document_chunks_result_dataframe, gr.update(label=t("chunks_result", target_lang))),
            (tab_split_document_chunks_result_detail, gr.update(label=t("chunks_detail", target_lang))),
            (tab_split_document_chunks_result_detail_update_button, gr.update(value=t("update", target_lang))),
            # Step-3 Delete
            (tab_delete_document_sql_accordion, gr.update(label=t("used_sql", target_lang))),
            (tab_delete_document_delete_sql, gr.update(label=t("generated_sql", target_lang))),
            (tab_delete_document_server_directory_text, gr.update(label=t("server_directory_required", target_lang))),
            (tab_delete_document_doc_ids_checkbox_group, gr.update(label=t("documents_required", target_lang))),
            (tab_delete_document_delete_button, gr.update(value=t("delete", target_lang))),
            # Step-4 Chat with Documents
            (tab_chat_document_llm_answer_checkbox_group, gr.update(label=t("llm_models", target_lang))),
            (tab_chat_document_question_embedding_model_checkbox_group, gr.update(label=t("embedding_model_required", target_lang))),
            (tab_chat_document_top_k_slider, gr.update(label=t("top_k_label", target_lang), info=t("top_k_info", target_lang))),
            (tab_chat_document_threshold_value_slider, gr.update(label=t("threshold_label", target_lang), info=t("threshold_info", target_lang))),
            (tab_chat_document_reranker_model_radio, gr.update(label=t("rerank_model_required", target_lang))),
            (tab_chat_document_reranker_top_k_slider, gr.update(label=t("rerank_top_k_label", target_lang), info=t("rerank_top_k_info", target_lang))),
            (tab_chat_document_reranker_threshold_slider, gr.update(label=t("rerank_threshold_label", target_lang), info=t("rerank_threshold_info", target_lang))),
            (tab_chat_document_advanced_settings_accordion, gr.update(label=t("advanced_settings", target_lang))),
            (tab_chat_document_answer_by_one_checkbox, gr.update(label=t("answer_by_one_label", target_lang), info=t("answer_by_one_info", target_lang))),
            (tab_chat_document_partition_by_k_slider, gr.update(info=t("partition_by_k_info", target_lang))),
            (tab_chat_document_extend_first_chunk_size, gr.update(info=t("extend_first_k_info", target_lang))),
            (tab_chat_document_extend_around_chunk_size, gr.update(info=t("extend_around_k_info", target_lang))),
            (tab_chat_document_text_search_checkbox, gr.update(label=t("text_search_label", target_lang), info=t("text_search_info", target_lang))),
            (tab_chat_document_text_search_k_slider, gr.update(label=t("text_search_k_label", target_lang), info=t("text_search_k_info", target_lang))),
            (tab_chat_document_rag_prompt_accordion, gr.update(label=t("rag_prompt_accordion", target_lang))),
            (tab_chat_document_rag_prompt_text, gr.update(label=t("rag_prompt_label", target_lang), info=t("rag_prompt_info", target_lang))),
            (tab_chat_document_rag_prompt_reset_button, gr.update(value=t("reset_to_default", target_lang))),
            (tab_chat_document_rag_prompt_save_button, gr.update(value=t("save", target_lang))),
            (tab_chat_document_include_citation_checkbox, gr.update(label=t("include_citation_label", target_lang), info=t("include_citation_info", target_lang))),
            (tab_chat_document_include_current_time_checkbox, gr.update(label=t("include_current_time_label", target_lang), info=t("include_current_time_info", target_lang))),
            (tab_chat_document_use_image_checkbox, gr.update(label=t("use_image_label", target_lang), info=t("use_image_info", target_lang))),
            (tab_chat_document_image_limit_k_slider, gr.update(label=t("image_limit_k_label", target_lang), info=t("image_limit_k_info", target_lang))),
            (tab_chat_document_single_image_processing_radio, gr.update(label=t("image_proc_label", target_lang), choices=get_image_processing_choices(target_lang), info=t("image_proc_info", target_lang))),
            (tab_chat_document_image_prompt_accordion, gr.update(label=t("image_prompt_accordion", target_lang))),
            (tab_chat_document_image_prompt_text, gr.update(label=t("image_prompt_label", target_lang), info=t("image_prompt_info", target_lang))),
            (tab_chat_document_image_prompt_reset_button, gr.update(value=t("reset_to_default", target_lang))),
            (tab_chat_document_document_metadata_text, gr.update(label=t("metadata_label", target_lang), info=t("metadata_info", target_lang))),
            (tab_chat_document_llm_evaluation_checkbox, gr.update(label=t("llm_eval", target_lang))),
            (tab_chat_document_system_message_text, gr.update(label=t("system_message_required", target_lang))),
            (tab_chat_document_standard_answer_text, gr.update(label=t("standard_answer_required", target_lang))),
            (tab_chat_document_docs_accordion, gr.update(label=t("documents_required", target_lang))),
            (tab_chat_document_doc_id_all_checkbox, gr.update(label=t("all", target_lang))),
            (tab_chat_document_doc_id_checkbox_group, gr.update(label=t("documents_required", target_lang))),
            (tab_chat_document_query_text, gr.update(label=t("query_required", target_lang))),
            (tab_chat_document_query_expansion_accordion, gr.update(label=t("query_expansion_accordion", target_lang))),
            (tab_chat_document_generate_query_radio, gr.update(label=t("generate_query_label", target_lang), choices=get_generate_query_choices(target_lang))),
            (tab_chat_document_sub_query1_text, gr.update(label=t("generated_query_1", target_lang))),
            (tab_chat_document_sub_query2_text, gr.update(label=t("generated_query_2", target_lang))),
            (tab_chat_document_sub_query3_text, gr.update(label=t("generated_query_3", target_lang))),
            (tab_chat_document_chat_document_button, gr.update(value=t("send", target_lang))),
            (tab_chat_document_sql_accordion, gr.update(label=t("used_sql", target_lang))),
            (tab_chat_document_output_sql_text, gr.update(label=t("used_sql", target_lang))),
            (tab_chat_document_download_output_button, gr.update(label=t("download", target_lang))),
            # Grok result accordions
            (tab_chat_document_llm_oci_xai_grok_4_accordion, gr.update(label=t("grok_messages", target_lang))),
            (tab_chat_document_llm_oci_xai_grok_4_image_accordion, gr.update(label=t("vision_answer", target_lang))),
            (tab_chat_document_llm_oci_xai_grok_4_human_evaluation_accordion, gr.update(label=t("human_eval", target_lang))),
            (tab_chat_document_oci_xai_grok_4_answer_human_eval_feedback_text, gr.update(placeholder=t("human_eval_placeholder", target_lang))),
            (tab_chat_document_oci_xai_grok_4_answer_human_eval_feedback_send_button, gr.update(value=t("send", target_lang))),
            (tab_chat_document_llm_oci_xai_grok_4_evaluation_accordion, gr.update(label=t("llm_eval_result", target_lang))),
            # Command-A result accordions
            (tab_chat_document_llm_oci_cohere_command_a_accordion, gr.update(label=t("command_a_messages", target_lang))),
            (tab_chat_document_llm_oci_cohere_command_a_human_evaluation_accordion, gr.update(label=t("human_eval", target_lang))),
            (tab_chat_document_oci_cohere_command_a_answer_human_eval_feedback_text, gr.update(placeholder=t("human_eval_placeholder", target_lang))),
            (tab_chat_document_oci_cohere_command_a_answer_human_eval_feedback_send_button, gr.update(value=t("send", target_lang))),
            (tab_chat_document_llm_oci_cohere_command_a_evaluation_accordion, gr.update(label=t("llm_eval_result", target_lang))),
            # Llama Scout result accordions
            (tab_chat_document_llm_oci_meta_llama_4_scout_accordion, gr.update(label=t("llama_scout_messages", target_lang))),
            (tab_chat_document_llm_oci_meta_llama_4_scout_image_accordion, gr.update(label=t("vision_answer", target_lang))),
            (tab_chat_document_llm_oci_meta_llama_4_scout_human_evaluation_accordion, gr.update(label=t("human_eval", target_lang))),
            (tab_chat_document_oci_meta_llama_4_scout_answer_human_eval_feedback_text, gr.update(placeholder=t("human_eval_placeholder", target_lang))),
            (tab_chat_document_oci_meta_llama_4_scout_answer_human_eval_feedback_send_button, gr.update(value=t("send", target_lang))),
            (tab_chat_document_llm_oci_meta_llama_4_scout_evaluation_accordion, gr.update(label=t("llm_eval_result", target_lang))),
            # OpenAI-Compatible result accordions
            (tab_chat_document_llm_openai_compatible_accordion, gr.update(label=openai_msg_label)),
            (tab_chat_document_llm_openai_compatible_image_accordion, gr.update(label=t("vision_answer", target_lang))),
            (tab_chat_document_llm_openai_compatible_human_evaluation_accordion, gr.update(label=t("human_eval", target_lang))),
            (tab_chat_document_openai_compatible_answer_human_eval_feedback_text, gr.update(placeholder=t("human_eval_placeholder", target_lang))),
            (tab_chat_document_openai_compatible_answer_human_eval_feedback_send_button, gr.update(value=t("send", target_lang))),
            (tab_chat_document_llm_openai_compatible_evaluation_accordion, gr.update(label=t("llm_eval_result", target_lang))),
            # Step-5 Download Evaluation Report
            (tab_download_eval_result_generate_button, gr.update(value=t("generate_eval_report_btn", target_lang))),
            (tab_download_eval_result_download_button, gr.update(label=t("download_eval_report_btn", target_lang))),
        ]
        return pairs

    lang_outputs = [comp for comp, _ in _build_lang_targets(DEFAULT_LANGUAGE, "", {})]

    def _select_language(target_lang, current_test_query, adb_map):
        return tuple(upd for _, upd in _build_lang_targets(target_lang, current_test_query, adb_map))

    def _open_user_guide(current_lang):
        is_en = current_lang == "en"
        return (
            True,
            gr.update(visible=True),
            gr.update(value=t("guide_title", current_lang)),
            gr.update(
                variant="primary" if is_en else "secondary",
                elem_classes=["lang_btn", "lang_btn_active"] if is_en else ["lang_btn"],
            ),
            gr.update(
                variant="primary" if not is_en else "secondary",
                elem_classes=["lang_btn", "lang_btn_active"] if not is_en else ["lang_btn"],
            ),
            gr.update(value=t("guide_back_btn", current_lang)),
            gr.update(value=t("guide_body", current_lang)),
            gr.update(value=t("guide_back_btn", current_lang)),
        )

    def _close_user_guide():
        return False, gr.update(visible=False)

    lang_inputs = [tab_create_oci_cred_test_query_text, adb_components["adb_map_state"]]

    lang_en_btn.click(
        lambda q, m: _select_language("en", q, m),
        inputs=lang_inputs,
        outputs=lang_outputs,
        show_progress="hidden",
    )
    lang_ja_btn.click(
        lambda q, m: _select_language("ja", q, m),
        inputs=lang_inputs,
        outputs=lang_outputs,
        show_progress="hidden",
    )
    guide_en_btn.click(
        lambda q, m: _select_language("en", q, m),
        inputs=lang_inputs,
        outputs=lang_outputs,
        show_progress="hidden",
    )
    guide_ja_btn.click(
        lambda q, m: _select_language("ja", q, m),
        inputs=lang_inputs,
        outputs=lang_outputs,
        show_progress="hidden",
    )
    lang_help_btn.click(
        _open_user_guide,
        inputs=[lang_state],
        outputs=[
            guide_open_state,
            user_guide_modal,
            guide_title_md,
            guide_en_btn,
            guide_ja_btn,
            guide_close_btn,
            guide_body_md,
            guide_bottom_close_btn,
        ],
        show_progress="hidden",
    )
    guide_close_btn.click(
        _close_user_guide,
        inputs=None,
        outputs=[guide_open_state, user_guide_modal],
        show_progress="hidden",
    )
    guide_bottom_close_btn.click(
        _close_user_guide,
        inputs=None,
        outputs=[guide_open_state, user_guide_modal],
        show_progress="hidden",
    )

app.queue()

if __name__ == "__main__":
    enable_resource_warnings()

    parser = argparse.ArgumentParser()
    parser.add_argument("--host", type=str, default="127.0.0.1")
    parser.add_argument("--port", type=int, default=8080)
    args = parser.parse_args()
    app.launch(
        server_name=args.host,
        server_port=args.port,
        max_threads=200,
        show_api=False,
        auth=do_auth,
    )
