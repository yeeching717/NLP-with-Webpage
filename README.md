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

#### 5. 本地靜態網頁測試

如果你想用瀏覽器上傳自己的 CSV，並直接下載 `result.csv`，可以啟動本地 Web UI：

```bash
python web_server.py
```

或直接雙擊 `run_web.bat`。

打開 `http://127.0.0.1:8000` 後，上傳 CSV 並按下處理按鈕即可。

注意：GitHub Pages 只能放靜態前端，真正的問答處理仍需要像這個本地伺服器一樣的後端。前端頁面已獨立放在 `web/` 目錄，之後若要正式部署到 GitHub Pages，可以保留這份靜態頁面，再把 API 接到其他可運作的服務。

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

## 網頁前端集成

### 新增檔案

本專案已新增純靜態網頁功能，可直接放到 GitHub Pages 使用：

```
├── web/                     # 靜態前端
│   ├── index.html          # 主頁面（可直接放到 GitHub Pages）
│   ├── styles.css          # 樣式表
│   └── app.js              # 前端邏輯（自動降級為 demo 版）
├── web_server.py           # 本地 Python 伺服器（可選）
└── run_web.bat             # Windows 快速啟動腳本
```

### 本地測試 (localhost)

如果要在本機測試完整 QA 流程並透過網頁操作：

#### 方法一：雙擊 `run_web.bat`

```bash
雙擊 run_web.bat
# 自動啟動 venv、安裝套件、初始化 BM25、啟動伺服器
# 打開 http://127.0.0.1:8000 即可使用
```

#### 方法二：命令列啟動

```bash
python web_server.py
# 啟動後打開瀏覽器到 http://127.0.0.1:8000
```

本機伺服器會：
- 載入 BM25 索引與 LLM 連線池
- 接收前端上傳的 CSV
- 呼叫 `qa.py` 的 `run_questions()` 函式產生完整答案
- 回傳下載檔案

### GitHub Pages 部署

網頁已設計成可直接放到 GitHub Pages。即使沒有後端，前端也會自動降級為展示版本。

#### 步驟 1：複製靜態頁面

將 `web/` 資料夾複製到你的 GitHub 倉庫的 `docs/` 目錄下：

```bash
mkdir docs
cp web/* docs/
```

#### 步驟 2：啟用 GitHub Pages

1. 進入 Repository Settings → Pages
2. 選擇 "Deploy from a branch"
3. 選擇 branch: `main`，目錄: `/ (root)` 或 `/docs`（根據上一步選擇）
4. 點擊 Save

#### 步驟 3：訪問頁面

GitHub Pages 會在幾分鐘內發佈你的頁面，網址通常是：
```
https://你的username.github.io/倉庫名稱/
```

若是個人倉庫名為 `NLP-Final-Project-latest`，則網址為：
```
https://你的username.github.io/NLP-Final-Project-latest/
```

### 頁面功能說明

#### GitHub Pages 模式（無後端）

- ✅ 支援拖曳或選擇 CSV 檔案
- ✅ 預覽檔案行數與檔案大小
- ✅ 產生「展示版」result.csv（內容為示例說明）
- ❌ 無法執行真實 QA 邏輯（需要 Python 後端）

#### 本機模式（有後端）

- ✅ 支援拖曳或選擇 CSV 檔案
- ✅ 預覽檔案行數與檔案大小
- ✅ 連接本機伺服器執行完整 QA 流程
- ✅ 產生真實 result.csv（包含實際答案和檢索層資訊）
- ✅ 自動回退：若伺服器不可用，自動產生展示版 CSV

### 如何修改其他部分程式而不影響網頁

#### 修改 QA 邏輯

如果要修改問答流程（如 `answerer.py`、`retriever.py` 等），只需要修改對應的 Python 檔案，**不需要**改網頁代碼。

前端透過 `/api/process` 端點呼叫後端，而 `web_server.py` 會自動使用最新的 `qa.py` 邏輯。

#### 修改 BM25 索引或快取

如果要重新建立 BM25 索引或調整快取設定：

```bash
python build_corpus.py --corpus ./corpus
```

網頁本身無須修改。下次啟動 `web_server.py` 時會自動載入新的索引。

#### 修改 settings.json

`settings.json` 中的所有設定（`chunk_size`、`top_k`、`answer_max_chars` 等）會自動被網頁和命令列版本共用，無須在前端特別修改。

#### 修改前端顯示

如要修改網頁外觀、文案或功能：

- **HTML 結構**：編輯 `web/index.html`
- **樣式**：編輯 `web/styles.css`
- **JavaScript 邏輯**：編輯 `web/app.js`

修改後在本機重新整理瀏覽器即可看到效果；若要推到 GitHub Pages，只需 `git push` 即可自動發佈。

### 後端 API 規格

若要在其他平台（如 Vercel、Heroku、AWS Lambda）部署完整後端，可以參考 `web_server.py` 的 `/api/process` 端點實作：

```
POST /api/process

Form Data:
  input_csv: (multipart file, CSV format)
  
Response:
  Content-Type: text/csv
  Content-Disposition: attachment; filename="result.csv"
  
  Body: UTF-8 BOM + CSV format
    - 第一欄：問題
    - 第二欄：答案
    - （可選）第三欄：檢索層資訊
```

### 常見問題

**Q: 為什麼 GitHub Pages 版本沒有真正的答案？**  
A: GitHub Pages 只能放靜態檔案，無法執行 Python。如要完整功能，需要部署 API 後端到 Vercel/Heroku/自有伺服器。

**Q: 本機版本要多久啟動一次？**  
A: 只要啟動一次 `web_server.py`，就可以重複上傳多個 CSV 而無須重新啟動。BM25 和 LLM 會在背景保持連線。

**Q: 如何關閉本機伺服器？**  
A: 在終端按 `Ctrl+C` 或關閉終端視窗即可。

**Q: 如何在 GitHub Pages 上實現真實 QA？**  
A: 有兩個方向：
- 方向 1：部署 Python 後端（Heroku/Railway/自有伺服器），改 `web/app.js` 中的 `/api/process` 為後端 URL
- 方向 2：使用 WebAssembly 或 WASM 版本的模型（目前不適用於此專案）
