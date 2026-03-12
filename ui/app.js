const dropZone = document.getElementById("dropZone");
const fileInput = document.getElementById("fileInput");
const fileList = document.getElementById("fileList");
const clearBtn = document.getElementById("clearBtn");
const loadingOverlay = document.getElementById("loadingOverlay");
const resultOverlay = document.getElementById("resultOverlay");
const resultSummary = document.getElementById("resultSummary");
const closeResultBtn = document.getElementById("closeResultBtn");
const resultBody = document.getElementById("resultBody");
const downloadCleaned = document.getElementById("downloadCleaned");
const downloadReport = document.getElementById("downloadReport");

const staged = [];
const fileMap = new Map();
const STORAGE_KEY = "agent-workflow-staged";

function formatBytes(bytes) {
  if (bytes === 0) return "0 B";
  const k = 1024;
  const sizes = ["B", "KB", "MB", "GB"];
  const i = Math.floor(Math.log(bytes) / Math.log(k));
  return `${(bytes / Math.pow(k, i)).toFixed(1)} ${sizes[i]}`;
}

function renderList() {
  fileList.innerHTML = "";
  if (staged.length === 0) {
    const empty = document.createElement("li");
    empty.className = "file-item";
    empty.textContent = "No files staged yet.";
    fileList.appendChild(empty);
    return;
  }

  staged.forEach((file) => {
    const item = document.createElement("li");
    item.className = `file-item${file.ready ? " is-ready clickable" : ""}`;
    item.tabIndex = 0;

    const meta = document.createElement("div");
    meta.className = "file-meta";

    const name = document.createElement("div");
    name.className = "file-name";
    name.textContent = file.name;

    const size = document.createElement("div");
    size.className = "file-size";
    size.textContent = formatBytes(file.size);

    const status = document.createElement("div");
    status.className = `pill${file.ready ? " ready-pill" : ""}`;
    status.textContent = file.ready ? "ready" : file.persisted ? "stored" : "staging";

    const actions = document.createElement("div");
    actions.className = "file-actions";
    actions.appendChild(status);

    const removeBtn = document.createElement("button");
    removeBtn.className = "remove-btn";
    removeBtn.type = "button";
    removeBtn.textContent = "Remove";
    removeBtn.addEventListener("click", (event) => {
      event.stopPropagation();
      removeFile(file.id);
    });
    actions.appendChild(removeBtn);

    meta.appendChild(name);
    meta.appendChild(size);
    item.appendChild(meta);
    item.appendChild(actions);
    fileList.appendChild(item);

    item.addEventListener("click", () => handleRun(file));
    item.addEventListener("keypress", (event) => {
      if (event.key === "Enter") handleRun(file);
    });
  });
}

function addFiles(files) {
  Array.from(files).forEach((file) => {
    const stagedFile = {
      id: crypto.randomUUID(),
      name: file.name,
      size: file.size,
      type: file.type,
      ready: false,
      persisted: false,
      lastResult: null,
    };
    staged.push(stagedFile);
    fileMap.set(stagedFile.id, file);
    setTimeout(() => {
      stagedFile.ready = true;
      renderList();
      persist();
    }, 600);
  });
  persist();
  renderList();
}

dropZone.addEventListener("click", () => fileInput.click());

dropZone.addEventListener("dragover", (event) => {
  event.preventDefault();
  dropZone.classList.add("is-dragging");
});

dropZone.addEventListener("dragleave", () => {
  dropZone.classList.remove("is-dragging");
});

dropZone.addEventListener("drop", (event) => {
  event.preventDefault();
  dropZone.classList.remove("is-dragging");
  if (event.dataTransfer.files.length > 0) {
    addFiles(event.dataTransfer.files);
  }
});

fileInput.addEventListener("change", (event) => {
  if (event.target.files.length > 0) {
    addFiles(event.target.files);
    fileInput.value = "";
  }
});

clearBtn.addEventListener("click", () => {
  staged.length = 0;
  fileMap.clear();
  persist();
  renderList();
});

closeResultBtn.addEventListener("click", () => {
  resultOverlay.classList.remove("is-visible");
  resultOverlay.setAttribute("aria-hidden", "true");
});

function handleRun(file) {
  if (!file.ready) return;
  const actualFile = fileMap.get(file.id);
  if (!actualFile) {
    resultSummary.textContent = `Please re-add ${file.name} to process.`;
    resultBody.textContent =
      "This file was restored from a previous session and needs to be re-uploaded.";
    downloadCleaned.href = "#";
    downloadReport.href = "#";
    resultOverlay.classList.add("is-visible");
    resultOverlay.setAttribute("aria-hidden", "false");
    return;
  }

  loadingOverlay.classList.add("is-visible");
  loadingOverlay.setAttribute("aria-hidden", "false");

  const formData = new FormData();
  formData.append("file", actualFile);

  fetch("/process", { method: "POST", body: formData })
    .then((response) => response.json())
    .then((data) => {
      loadingOverlay.classList.remove("is-visible");
      loadingOverlay.setAttribute("aria-hidden", "true");

      file.lastResult = data;
      persist();

      resultSummary.textContent = data.pass
        ? `${file.name} passed QA.`
        : `${file.name} has QA issues.`;
      resultBody.innerHTML = buildQaDetails(data);

      downloadCleaned.href = data.output_files.cleaned_csv;
      downloadReport.href = data.output_files.qa_report_md;

      resultOverlay.classList.add("is-visible");
      resultOverlay.setAttribute("aria-hidden", "false");
    })
    .catch(() => {
      loadingOverlay.classList.remove("is-visible");
      loadingOverlay.setAttribute("aria-hidden", "true");
      resultSummary.textContent = "Processing failed.";
      resultBody.textContent = "Make sure the local server is running.";
      downloadCleaned.href = "#";
      downloadReport.href = "#";
      resultOverlay.classList.add("is-visible");
      resultOverlay.setAttribute("aria-hidden", "false");
    });
}

function removeFile(id) {
  const index = staged.findIndex((item) => item.id === id);
  if (index !== -1) {
    staged.splice(index, 1);
    fileMap.delete(id);
    persist();
    renderList();
  }
}

function persist() {
  const payload = staged.map((item) => ({
    id: item.id,
    name: item.name,
    size: item.size,
    type: item.type,
    ready: item.ready,
    persisted: true,
    lastResult: item.lastResult,
  }));
  localStorage.setItem(STORAGE_KEY, JSON.stringify(payload));
}

function hydrate() {
  const raw = localStorage.getItem(STORAGE_KEY);
  if (!raw) return;
  try {
    const items = JSON.parse(raw);
    items.forEach((item) => staged.push({ ...item, persisted: true }));
  } catch {
    localStorage.removeItem(STORAGE_KEY);
  }
}

function formatMap(mapObj) {
  return Object.entries(mapObj || {})
    .map(([key, value]) => `${key}: ${value}`)
    .join(", ");
}

function buildQaDetails(data) {
  const missingCols = data.missing_required_columns || [];
  const missingVals = formatMap(data.missing_required_values);
  const typeErrors = formatMap(data.type_errors);
  const rangeErrors = formatMap(data.range_errors);
  const regexErrors = formatMap(data.regex_errors);

  return `
    <div><strong>Rows:</strong> ${data.row_count}</div>
    <div><strong>Missing columns:</strong> ${missingCols.length ? missingCols.join(", ") : "none"}</div>
    <div><strong>Missing values:</strong> ${missingVals || "none"}</div>
    <div><strong>Duplicates:</strong> ${data.duplicate_count}</div>
    <div><strong>Type errors:</strong> ${typeErrors || "none"}</div>
    <div><strong>Range errors:</strong> ${rangeErrors || "none"}</div>
    <div><strong>Regex errors:</strong> ${regexErrors || "none"}</div>
  `;
}

hydrate();
renderList();
