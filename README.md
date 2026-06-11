# NLP 課程 QA 系統

基於 BM25 檢索 + LLM 生成的課程文件問答系統。讀取 CSV 問題，從課程教材中檢索相關段落，透過 LLM 生成簡短精確的答案。

## 系統架構

```
問題 CSV → BM25 檢索 Top-k 段落 → LLM 生成答案 → 答案 CSV
```

**答案產生流程（優先順序）：**

1. **Cache** — 命中快取直接回傳
2. **規則層** — 高信心度的日期/數值/定義直接抽取（跳過 LLM）
3. **LLM** — Groq（主要）→ Gemini（備援），自動切換
4. **句子選取** — 所有 LLM 失敗時，從段落中選最相關句子

## 專案結構

```
├── qa.py                 # 主程式：批次 CSV → CSV
├── build_corpus.py       # 建立 BM25 索引
├── run.bat               # 一鍵執行
├── settings.json         # 系統設定
├── requirements.txt      # Python 套件
├── .env                  # API 金鑰
│
├── corpus/               # 課程教材（PDF/PPTX/DOCX/TXT/SRT）
│   ├── slides/
│   ├── handouts/
│   └── transcripts/
│
├── input/
│   └── questions.csv     # 輸入問題
├── output/
│   └── answers.csv       # 輸出答案
├── data/
│   ├── bm25_cache.pkl    # BM25 索引快取
│   └── llm_cache.json    # LLM 回應快取
│
└── src/
    ├── answerer.py       # 答案產生管線
    ├── retriever.py      # BM25 + WAND 檢索
    ├── bm25_store.py     # BM25 索引儲存
    ├── chunker.py        # 文本切段（size=300, overlap=60）
    ├── tokenizer.py      # jieba + 英文分詞
    ├── parser.py         # 多格式文件解析
    ├── llm_client.py     # LLM 客戶端（Groq/Gemini）
    ├── cache.py          # LLM 快取
    ├── post_process.py   # 答案後處理
    └── extractors/       # 規則抽取器
        ├── factoid.py    # 日期/數值/人名
        ├── definition.py # 定義題
        ├── enumeration.py# 列舉題
        └── sentence_picker.py # 句子選取
```

## 快速開始

### 一鍵執行

將課程教材放入 `corpus/` 資料夾後，雙擊 `run.bat` 即可。
首次執行會自動建立 venv、安裝套件、提示填入 API 金鑰、建立索引並執行問答。

### 手動執行

#### 1. 安裝

```bash
python -m venv venv
venv\Scripts\activate        # Windows CMD
# source venv/bin/activate   # Linux/macOS

pip install -r requirements.txt
```

#### 2. 設定 API 金鑰

```bash
cp .env.example .env
```

編輯 `.env`，填入 API 金鑰：

```
GROQ_API_KEY=...
GEMINI_API_KEY=...
```

- **Groq**（主要）：到 [console.groq.com](https://console.groq.com) 免費申請
- **Gemini**（備援）：到 [aistudio.google.com](https://aistudio.google.com/apikey) 免費申請

#### 3. 建立索引

將課程教材放入 `corpus/` 資料夾後：

```bash
python build_corpus.py --corpus ./corpus
```

#### 4. 執行問答

```bash
python qa.py --input input/questions.csv --output output/answers.csv --workers 4
```

#### 5. 網頁介面（推薦）

如果你想用瀏覽器上傳 CSV 並下載結果，可以啟動 Streamlit 應用：

```bash
streamlit run app_streamlit.py
```

或直接雙擊 `run_streamlit.bat`。

打開瀏覽器到 `http://localhost:8501` 即可使用完全動態的網頁介面。

注意：GitHub Pages 只能放靜態檔案。若要部署到網路，請使用 Streamlit Cloud 或自有伺服器。

## 設定說明

`settings.json` 主要參數：

| 參數 | 預設值 | 說明 |
|------|--------|------|
| `chunk_size` | 300 | 文本切段大小（字元） |
| `chunk_overlap` | 60 | 段落重疊區域 |
| `top_k` | 5 | BM25 檢索段落數 |
| `bm25_min_score` | 0.5 | BM25 最低分數門檻 |
| `answer_max_chars` | 200 | 答案最大字數 |
| `workers` | 4 | 並行處理線程數 |

## 技術細節

- **檢索**：BM25 + WAND 剪枝，jieba 中文斷詞 + 英文 lowercase
- **LLM**：Groq `llama-3.3-70b-versatile`（主要）/ Gemini `gemini-2.5-flash`（備援）
- **速率限制**：Gemini 內建 4 RPM 限速 + 429 自動重試
- **快取**：LLM 回應以 SHA-256 hash 快取，避免重複 API 呼叫
- **評分標準**：80% 答案正確性 + 20% 效率/簡潔度

## 網頁介面 (Streamlit)

本專案提供 Streamlit 應用，提供完全動態和互動式的網頁介面。

### 新增檔案

```
├── app_streamlit.py        # Streamlit 應用程式（主程式）
└── run_streamlit.bat       # Windows 快速啟動腳本
```

### 快速啟動

#### 方法一：雙擊 `run_streamlit.bat`（推薦）

```bash
雙擊 run_streamlit.bat
# 自動啟動 venv、安裝套件、初始化 BM25、啟動 Streamlit
# 瀏覽器自動開啟 http://localhost:8501
```

#### 方法二：命令列啟動

```bash
python -m venv venv
venv\Scripts\activate        # Windows CMD
# source venv/bin/activate   # Linux/macOS

pip install -r requirements.txt
streamlit run app_streamlit.py
```

### 功能特色

✅ **完全動態介面**
- 實時檔案上傳預覽（檔案大小、行數預估）
- 拖曳或點擊選擇 CSV 檔案
- 實況處理進度條

✅ **完整 QA 流程**
- 使用本機 BM25 索引
- 連接 LLM API（Groq + Gemini 備援）
- 自動快取避免重複呼叫

✅ **結果管理**
- 表格預覽（可滾動）
- 統計資訊（總問題數、已回答、未回答）
- CSV 下載（UTF-8 BOM 格式）

✅ **設定面板**
- 調整並行處理器數量（1-8）
- 查看當前設定（chunk_size、top_k 等）

### 介面說明

**上傳區域**
- 支援拖曳或點擊選擇 CSV 檔案
- 顯示檔案大小和預估問題行數
- 預覽前 5 個問題

**處理選項**
- **並行處理器**：滑桿調整 1-8 個線程
- **開始處理**：綠色按鈕，開啟完整 QA 流程
- **清除**：重置所有輸入和結果

**進度顯示**
- 進度條：0-100%
- 狀態文字：實況更新
- 完成後顯示已處理的問題數

**結果卡**
- 表格預覽（可滾動左右查看全部欄位）
- 統計指標（3 列）
- 下載按鈕：產生 result.csv

### 修改程式而無須改動介面

#### 修改 QA 邏輯

編輯 `answerer.py`、`retriever.py` 等，然後重啟 Streamlit：

```bash
streamlit run app_streamlit.py
```

Streamlit 會自動重新載入最新的邏輯。

#### 修改 BM25 索引

```bash
python build_corpus.py --corpus ./corpus
```

重啟 Streamlit 時，新索引會自動載入。

#### 修改 settings.json

直接編輯 `settings.json`，重啟 Streamlit 後生效：

```json
{
  "chunk_size": 300,
  "top_k": 5,
  "answer_max_chars": 200,
  "max_workers": 4
}
```

#### 修改 Streamlit 介面

編輯 `app_streamlit.py`：
- **修改文案**：編輯 `st.title()`, `st.subheader()` 等
- **調整佈局**：改 `st.columns()`、`st.expander()` 等
- **新增功能**：參考 [Streamlit 文檔](https://docs.streamlit.io/)

改動後重啟 Streamlit 或按 `R` 鍵重新執行。

### 進階部署

#### 在本機持續運行

```bash
# 後台運行（Windows PowerShell）
Start-Process powershell -ArgumentList "streamlit run app_streamlit.py"

# 或使用 nohup（Linux/macOS）
nohup streamlit run app_streamlit.py &
```

#### 部署到 Streamlit Cloud（免費）

1. 上傳到 GitHub
2. 進入 [streamlit.io/cloud](https://streamlit.io/cloud)
3. 連接 GitHub 倉庫
4. 選擇分支和檔案 (`app_streamlit.py`)
5. 點擊 Deploy

注意：Streamlit Cloud 執行需要 API 金鑰，請在設定中新增 Secret：
- `GROQ_API_KEY`
- `GEMINI_API_KEY`

#### 部署到 Heroku/Railway/自有伺服器

```bash
# 建立 Procfile
echo "web: streamlit run app_streamlit.py --server.port=\$PORT --server.address=0.0.0.0" > Procfile

# 或使用 Railway 一鍵部署
```

### 常見問題

**Q: Streamlit 頁面要多久重新整理一次？**  
A: Streamlit 每次執行時會完全重新運行腳本。如要保持狀態，使用 `st.session_state`（已在 `app_streamlit.py` 中使用）。

**Q: 如何加快處理速度？**  
A: 
- 增加 **並行處理器**（滑桿）
- 若需要即時回應，改小 `chunk_size` 或 `top_k`
- 確保 API 金鑰有效且無速率限制

**Q: 如何關閉 Streamlit？**  
A: 在終端按 `Ctrl+C` 或關閉終端視窗即可。

**Q: 能否將 Streamlit 頁面靜態化到 GitHub Pages？**  
A: 不行。Streamlit 需要 Python 伺服器。若需靜態頁面，請使用舊的 `web/` 目錄（HTML/CSS/JS）搭配 Python 後端。

**Q: 為什麼第一次執行很慢？**  
A: 首次初始化需要：
- 建立虛擬環境
- 安裝套件（15-30 秒）
- 載入 BM25 索引（5-10 秒）
- 連接 LLM API（5 秒）

後續執行會快很多（直接使用快取索引）。
