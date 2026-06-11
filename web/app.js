const fileInput = document.getElementById("fileInput");
const dropzone = document.getElementById("dropzone");
const fileHint = document.getElementById("fileHint");
const selectedFileName = document.getElementById("selectedFileName");
const selectedFileMeta = document.getElementById("selectedFileMeta");
const runBtn = document.getElementById("runBtn");
const statusBox = document.getElementById("statusBox");
const statusTitle = document.getElementById("statusTitle");
const statusText = document.getElementById("statusText");
const downloadLink = document.getElementById("downloadLink");

let selectedFile = null;
let downloadUrl = null;

function parseQuestions(text) {
  return text
    .split(/\r?\n/)
    .map((line) => line.trim())
    .filter(Boolean);
}

function buildCsvBlob(rows) {
  const body = ["問題,答案,模式"];
  for (const question of rows) {
    const escapedQuestion = String(question).replace(/"/g, '""');
    const escapedAnswer = "GitHub Pages 展示版：完整 QA 需連到本機或外部後端".replace(/"/g, '""');
    body.push(`"${escapedQuestion}","${escapedAnswer}","demo"`);
  }
  return new Blob(["\ufeff" + body.join("\n")], { type: "text/csv;charset=utf-8" });
}

function formatBytes(bytes) {
  if (!Number.isFinite(bytes) || bytes <= 0) {
    return "-";
  }
  const units = ["B", "KB", "MB", "GB"];
  let value = bytes;
  let index = 0;
  while (value >= 1024 && index < units.length - 1) {
    value /= 1024;
    index += 1;
  }
  return `${value.toFixed(value >= 10 || index === 0 ? 0 : 1)} ${units[index]}`;
}

function setStatus(kind, title, text) {
  statusBox.classList.remove("processing", "error");
  if (kind) {
    statusBox.classList.add(kind);
  }
  statusTitle.textContent = title;
  statusText.textContent = text;
}

function clearDownload() {
  if (downloadUrl) {
    URL.revokeObjectURL(downloadUrl);
    downloadUrl = null;
  }
  downloadLink.classList.add("hidden");
  downloadLink.href = "#";
}

function updateSelection(file) {
  selectedFile = file;
  clearDownload();

  if (!file) {
    selectedFileName.textContent = "尚未選擇";
    selectedFileMeta.textContent = "-";
    fileHint.textContent = "或點擊選擇檔案";
    runBtn.disabled = true;
    setStatus("", "等待上傳檔案", "請先選擇一個 CSV 檔案。");
    return;
  }

  selectedFileName.textContent = file.name;
  selectedFileMeta.textContent = `${formatBytes(file.size)} · ${file.type || "text/csv"}`;
  fileHint.textContent = file.name;
  runBtn.disabled = false;
  setStatus("", "檔案已就緒", "按下開始處理即可產生 result.csv。");
}

async function readPreview(file) {
  try {
    const text = await file.text();
    const lines = parseQuestions(text).slice(0, 5);
    if (lines.length) {
      selectedFileMeta.textContent = `${formatBytes(file.size)} · 預覽 ${lines.length} 行`;
    }
  } catch {
    // Ignore preview failures.
  }
}

fileInput.addEventListener("change", () => {
  const [file] = fileInput.files || [];
  updateSelection(file || null);
  if (file) {
    readPreview(file);
  }
});

dropzone.addEventListener("dragover", (event) => {
  event.preventDefault();
  dropzone.classList.add("dragover");
});

dropzone.addEventListener("dragleave", () => {
  dropzone.classList.remove("dragover");
});

dropzone.addEventListener("drop", (event) => {
  event.preventDefault();
  dropzone.classList.remove("dragover");
  const [file] = event.dataTransfer.files || [];
  if (file) {
    fileInput.value = "";
    updateSelection(file);
    readPreview(file);
  }
});

runBtn.addEventListener("click", async () => {
  if (!selectedFile) {
    return;
  }

  clearDownload();
  runBtn.disabled = true;
  setStatus("processing", "處理中", "正在嘗試連到本機後端；如果失敗，會自動產生展示版 CSV...");

  let usedBackend = false;

  try {
    const formData = new FormData();
    formData.append("input_csv", selectedFile, selectedFile.name);

    const response = await fetch("/api/process", {
      method: "POST",
      body: formData,
    });

    if (response.ok) {
      const blob = await response.blob();
      const filename = (() => {
        const header = response.headers.get("content-disposition") || "";
        const match = /filename=\"?([^\"]+)\"?/i.exec(header);
        return match ? match[1] : "result.csv";
      })();

      downloadUrl = URL.createObjectURL(blob);
      downloadLink.href = downloadUrl;
      downloadLink.download = filename;
      downloadLink.textContent = `下載 ${filename}`;
      downloadLink.classList.remove("hidden");

      usedBackend = true;
      setStatus("", "完成", "已透過本機後端產生 result.csv。");
      return;
    }
  } catch (error) {
    // Fall through to the static demo export.
    console.debug("Backend unavailable, using demo export.", error);
  } finally {
    if (!usedBackend) {
      try {
        const text = await selectedFile.text();
        const rows = parseQuestions(text);
        const blob = buildCsvBlob(rows);
        downloadUrl = URL.createObjectURL(blob);
        downloadLink.href = downloadUrl;
        downloadLink.download = "result.csv";
        downloadLink.textContent = "下載 result.csv";
        downloadLink.classList.remove("hidden");
        setStatus("", "展示版完成", "本頁面目前使用 GitHub Pages 相容的 demo 輸出。");
      } catch (error) {
        setStatus("error", "失敗", error.message || "無法產生 demo result.csv。");
      }
    }

    runBtn.disabled = !selectedFile;
  }
});

updateSelection(null);
