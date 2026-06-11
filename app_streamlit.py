import streamlit as st
import pandas as pd
import csv
import io
import json
from pathlib import Path
from src.settings import Settings
from qa import initialize_runtime, run_questions, read_csv_column_a_bytes

# 頁面配置
st.set_page_config(
    page_title="NLP 問答系統",
    page_icon="🤖",
    layout="wide",
    initial_sidebar_state="collapsed"
)

# 自訂 CSS
st.markdown("""
<style>
    body {
        font-family: 'Microsoft YaHei', Arial, sans-serif;
    }
    .main {
        max-width: 1000px;
        margin: 0 auto;
    }
    .stButton > button {
        width: 100%;
        height: 40px;
        font-size: 16px;
    }
</style>
""", unsafe_allow_html=True)

# 初始化 Session State
if "runtime_initialized" not in st.session_state:
    st.session_state.runtime_initialized = False
    st.session_state.settings = None
    st.session_state.processing_results = None

# 頁面標題
st.title("🤖 NLP 問答系統")
st.markdown("上傳 CSV 檔案，系統將自動回答所有問題")

# 側邊欄配置
with st.sidebar:
    st.header("⚙️ 設定")
    
    # 讀取設定
    settings_path = Path("settings.json")
    if settings_path.exists():
        with open(settings_path) as f:
            settings_data = json.load(f)
        st.session_state.settings = Settings(settings_data)
    else:
        st.session_state.settings = Settings()
    
    # 顯示當前設定
    with st.expander("查看目前設定"):
        st.json({
            "chunk_size": st.session_state.settings.chunk_size,
            "top_k": st.session_state.settings.top_k,
            "answer_max_chars": st.session_state.settings.answer_max_chars,
            "max_workers": st.session_state.settings.max_workers,
            "llm_provider": st.session_state.settings.llm_provider,
        })

# 初始化運行時
if not st.session_state.runtime_initialized:
    with st.spinner("初始化系統（載入 BM25 索引和 LLM 客戶端）..."):
        try:
            initialize_runtime(st.session_state.settings)
            st.session_state.runtime_initialized = True
            st.success("✅ 系統初始化完成")
        except Exception as e:
            st.error(f"❌ 初始化失敗：{str(e)}")
            st.stop()

# 主要內容區域
col1, col2 = st.columns([1, 1], gap="large")

with col1:
    st.subheader("📤 上傳檔案")
    uploaded_file = st.file_uploader(
        "選擇包含問題的 CSV 檔案（第一行開始為問題）",
        type="csv",
        accept_multiple_files=False
    )
    
    if uploaded_file:
        # 顯示檔案信息
        file_size = len(uploaded_file.getvalue())
        st.info(f"📋 檔案大小：{file_size / 1024:.2f} KB")
        
        # 預覽上傳的檔案
        try:
            file_bytes = uploaded_file.getvalue()
            questions = read_csv_column_a_bytes(file_bytes)
            
            st.success(f"✅ 成功讀取 {len(questions)} 個問題")
            
            with st.expander("預覽前 5 個問題"):
                for i, q in enumerate(questions[:5], 1):
                    st.text(f"{i}. {q}")
            
            if len(questions) > 5:
                st.caption(f"... 還有 {len(questions) - 5} 個問題")
        
        except Exception as e:
            st.error(f"❌ 讀取檔案失敗：{str(e)}")
            uploaded_file = None

with col2:
    st.subheader("⚙️ 處理選項")
    
    workers = st.slider(
        "並行處理器數量",
        min_value=1,
        max_value=8,
        value=st.session_state.settings.max_workers,
        help="增加數量可加快處理，但會消耗更多資源"
    )
    
    st.markdown("---")
    
    # 處理按鈕
    if uploaded_file:
        col_process, col_clear = st.columns(2)
        
        with col_process:
            process_btn = st.button(
                "🚀 開始處理",
                use_container_width=True,
                type="primary"
            )
        
        with col_clear:
            clear_btn = st.button(
                "🗑️ 清除",
                use_container_width=True
            )
        
        if clear_btn:
            st.session_state.processing_results = None
            st.rerun()
    else:
        st.info("👆 請先上傳 CSV 檔案")
        process_btn = False

# 處理邏輯
if uploaded_file and process_btn:
    st.markdown("---")
    st.subheader("📊 處理進度")
    
    try:
        # 讀取問題
        file_bytes = uploaded_file.getvalue()
        questions = read_csv_column_a_bytes(file_bytes)
        
        # 進度條和狀態顯示
        progress_bar = st.progress(0)
        status_text = st.empty()
        results_container = st.container()
        
        # 運行 QA 處理
        with st.spinner("正在處理問題..."):
            # 建立進度追蹤
            current_count = 0
            total = len(questions)
            
            # 執行批量處理
            results = run_questions(
                questions=questions,
                workers=workers,
                settings=st.session_state.settings,
                initialize=False
            )
            
            # 顯示完成狀態
            progress_bar.progress(100)
            status_text.success(f"✅ 完成！共處理 {len(results)} 個問題")
            
            # 儲存結果到 session state
            st.session_state.processing_results = results
    
    except Exception as e:
        st.error(f"❌ 處理失敗：{str(e)}")
        st.session_state.processing_results = None

# 結果顯示和下載
if st.session_state.processing_results:
    st.markdown("---")
    st.subheader("📥 下載結果")
    
    results = st.session_state.processing_results
    
    # 建立 DataFrame
    df_results = pd.DataFrame(results)
    
    # 顯示結果預覽
    st.dataframe(df_results, use_container_width=True, height=300)
    
    # 統計資訊
    col_stats1, col_stats2, col_stats3 = st.columns(3)
    with col_stats1:
        st.metric("問題總數", len(results))
    with col_stats2:
        answered = sum(1 for r in results if r.get("answer") and r["answer"].strip())
        st.metric("已回答", answered)
    with col_stats3:
        st.metric("未回答", len(results) - answered if answered else len(results))
    
    # 下載按鈕
    csv_buffer = io.StringIO()
    
    # 寫入 CSV
    if results:
        fieldnames = list(results[0].keys())
        writer = csv.DictWriter(csv_buffer, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(results)
    
    csv_bytes = csv_buffer.getvalue().encode('utf-8-sig')
    
    st.download_button(
        label="📥 下載 result.csv",
        data=csv_bytes,
        file_name="result.csv",
        mime="text/csv",
        use_container_width=True
    )

# 頁尾信息
st.markdown("---")
st.markdown("""
### 📚 說明
- **上傳檔案**：單欄 CSV，第一行開始為問題
- **系統處理**：自動使用 BM25 檢索 + LLM 生成回答
- **下載結果**：包含問題、檢索到的文本段落和 AI 生成的答案

---
💡 **提示**：首次執行會初始化 BM25 索引，後續執行會使用快取以加快速度
""")
