const uploadForm = document.querySelector("#uploadForm");
const fileInput = document.querySelector("#fileInput");
const uploadStatus = document.querySelector("#uploadStatus");
const documentsEl = document.querySelector("#documents");
const docCountEl = document.querySelector("#docCount");
const questionEl = document.querySelector("#question");
const askButton = document.querySelector("#askButton");
const answerEl = document.querySelector("#answer");
const sourcesEl = document.querySelector("#sources");
const providerEl = document.querySelector("#provider");
const promptButtons = document.querySelectorAll("[data-prompt]");
const themeToggle = document.querySelector("#themeToggle");

const themes = ["light", "dark"];
const savedTheme = localStorage.getItem("document-assistant-theme");
applyTheme(themes.includes(savedTheme) ? savedTheme : "light");
syncThemeToggle();

async function loadDocuments() {
  const response = await fetch("/api/documents");
  const data = await response.json();
  renderDocuments(data.documents);
}

function renderDocuments(documents) {
  docCountEl.textContent = documents.length;
  documentsEl.innerHTML = documents.length
    ? documents
        .map(
          (doc) => `
            <article class="doc-item">
              <span class="doc-icon ${fileKind(doc.filename)}" aria-hidden="true">${fileIcon(doc.filename)}</span>
              <div>
                <div class="doc-name">${escapeHtml(doc.filename)}</div>
                <div class="doc-meta">${doc.chunks} ${doc.chunks === 1 ? "chunk" : "chunks"} · ${doc.char_count.toLocaleString()} chars</div>
              </div>
            </article>
          `
        )
        .join("")
    : `<p class="empty-state">No documents indexed yet.</p>`;
}

uploadForm.addEventListener("submit", async (event) => {
  event.preventDefault();
  if (!fileInput.files.length) {
    uploadStatus.textContent = "Choose one or more files first.";
    return;
  }

  const formData = new FormData();
  Array.from(fileInput.files).forEach((file) => formData.append("files", file));

  uploadStatus.textContent = "Extracting text and building embeddings...";
  const button = uploadForm.querySelector("button");
  button.disabled = true;
  try {
    const response = await fetch("/api/upload", { method: "POST", body: formData });
    const data = await response.json();
    if (!response.ok) throw new Error(data.detail || "Upload failed");
    uploadStatus.textContent = `Indexed ${data.processed.length} file(s).`;
    renderDocuments(data.documents);
    fileInput.value = "";
  } catch (error) {
    uploadStatus.textContent = error.message;
  } finally {
    button.disabled = false;
  }
});

askButton.addEventListener("click", askQuestion);
questionEl.addEventListener("keydown", (event) => {
  if ((event.metaKey || event.ctrlKey) && event.key === "Enter") askQuestion();
});
promptButtons.forEach((button) => {
  button.addEventListener("click", () => {
    questionEl.value = button.dataset.prompt;
    askQuestion();
  });
});

themeToggle.addEventListener("click", () => {
  const currentTheme = document.body.dataset.theme || "light";
  const nextTheme = themes[(themes.indexOf(currentTheme) + 1) % themes.length];
  applyTheme(nextTheme);
  localStorage.setItem("document-assistant-theme", nextTheme);
  syncThemeToggle();
});

function applyTheme(theme) {
  document.body.classList.toggle("dark-mode", theme === "dark");
  document.body.dataset.theme = theme;
}

function syncThemeToggle() {
  const currentTheme = document.body.dataset.theme || "light";
  themeToggle.innerHTML = themeIcon(currentTheme);
  themeToggle.setAttribute("aria-label", `Switch to ${currentTheme === "light" ? "dark" : "light"} mode`);
  themeToggle.setAttribute("aria-pressed", String(currentTheme !== "light"));
}

function themeIcon(theme) {
  if (theme === "dark") {
    return `
      <svg viewBox="0 0 24 24" fill="none" aria-hidden="true">
        <path d="M20.5 14.4A7.8 7.8 0 0 1 9.6 3.5 8.3 8.3 0 1 0 20.5 14.4Z"></path>
      </svg>
    `;
  }
  return `
    <svg viewBox="0 0 24 24" fill="none" aria-hidden="true">
      <circle cx="12" cy="12" r="4"></circle>
      <path d="M12 2.5v2.2M12 19.3v2.2M4.6 4.6l1.6 1.6M17.8 17.8l1.6 1.6M2.5 12h2.2M19.3 12h2.2M4.6 19.4l1.6-1.6M17.8 6.2l1.6-1.6"></path>
    </svg>
  `;
}

async function askQuestion() {
  const question = questionEl.value.trim();
  if (!question) return;

  askButton.disabled = true;
    answerEl.textContent = "Searching stored chunks and composing an answer...";
    answerEl.classList.remove("is-empty");
    sourcesEl.innerHTML = "";
    setProvider("Running");
  try {
    const response = await fetch("/api/ask", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ question }),
    });
    const data = await response.json();
    if (!response.ok) throw new Error(data.detail || "Question failed");
    answerEl.textContent = data.answer;
    answerEl.classList.remove("is-empty");
    setProvider(data.provider);
    renderSources(data.sources);
  } catch (error) {
    answerEl.textContent = error.message;
    answerEl.classList.remove("is-empty");
    setProvider("Error");
  } finally {
    askButton.disabled = false;
  }
}

function renderSources(sources) {
  const uniqueSources = uniqueSourcesByDocument(sources);
  sourcesEl.innerHTML = uniqueSources.length
    ? uniqueSources
        .map(
          (source) => `
            <article class="source-item">
              <div class="source-name">${escapeHtml(source.filename)}</div>
              <div class="source-meta">${source.chunk_count} ${source.chunk_count === 1 ? "chunk" : "chunks"} matched · best score ${source.score}</div>
              <div class="source-text">${escapeHtml(source.text.slice(0, 520))}</div>
            </article>
          `
        )
        .join("")
    : `<p class="empty-state">No matching chunks found.</p>`;
}

function uniqueSourcesByDocument(sources) {
  const byDocument = new Map();
  sources.forEach((source) => {
    const key = source.document_id ?? source.filename;
    const existing = byDocument.get(key);
    if (existing) {
      existing.chunk_count += 1;
      return;
    }
    byDocument.set(key, { ...source, chunk_count: 1 });
  });
  return Array.from(byDocument.values());
}

function escapeHtml(value) {
  return value.replace(/[&<>"']/g, (char) => {
    const map = { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#039;" };
    return map[char];
  });
}

function fileKind(filename) {
  const ext = filename.split(".").pop().toLowerCase();
  return ext || "file";
}

function fileIcon(filename) {
  const ext = fileKind(filename);
  if (["csv", "xlsx", "xls"].includes(ext)) {
    return `
      <svg viewBox="0 0 24 24" fill="none">
        <rect x="4" y="4" width="16" height="16" rx="1.5"></rect>
        <path d="M4 10h16M4 15h16M10 4v16"></path>
      </svg>
    `;
  }
  return `
    <svg viewBox="0 0 24 24" fill="none">
      <path d="M7 3.5h7l3 3V20.5H7z"></path>
      <path d="M14 3.5v3h3M9 11h6M9 14h6M9 17h4"></path>
    </svg>
  `;
}

function setProvider(label) {
  providerEl.innerHTML = `<i></i>${escapeHtml(label)}`;
}

loadDocuments();
