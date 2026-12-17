const storageKeys = {
  session: "llmInference.session",
  responses: "llmInference.responses",
  activeModel: "llmInference.activeModel",
};
const legacyConversationKey = "llmInference.conversation";
const AVAILABLE_MODELS = ["gpt-5.6-terra", "gpt-6-astra", "DeepSeek-V4-Pro", "gpt-5.5"];
const $ = (selector) => document.querySelector(selector);

function session() { return JSON.parse(localStorage.getItem(storageKeys.session) || "null"); }
function saveSession(value) { localStorage.setItem(storageKeys.session, JSON.stringify(value)); }
function responses() { return JSON.parse(localStorage.getItem(storageKeys.responses) || "[]"); }
function saveResponses(items) { localStorage.setItem(storageKeys.responses, JSON.stringify(items)); }
function activeModel() { return localStorage.getItem(storageKeys.activeModel) || AVAILABLE_MODELS[0]; }
function saveActiveModel(model) { localStorage.setItem(storageKeys.activeModel, model); }
function showError(selector, message = "") { const node = $(selector); node.textContent = message; node.hidden = !message; }

function migrateResponseStorage() {
  if (localStorage.getItem(storageKeys.responses) === null) {
    const legacyResponses = localStorage.getItem(legacyConversationKey);
    if (legacyResponses !== null) localStorage.setItem(storageKeys.responses, legacyResponses);
  }
  localStorage.removeItem(legacyConversationKey);
}

function renderMarkdown(markdown) {
  const parsed = marked.parse(markdown, { gfm: true, breaks: true });
  return DOMPurify.sanitize(parsed, { USE_PROFILES: { html: true } });
}

async function copyResponse(button, content) {
  try {
    await navigator.clipboard.writeText(content);
    button.textContent = "Copied";
  } catch {
    button.textContent = "Copy failed";
  }
  window.setTimeout(() => { button.textContent = "Copy"; }, 1_500);
}

function createCopyButton(content) {
  const button = document.createElement("button");
  button.className = "badge theme-secondary badge-subtle rounded-pill ms-2 align-baseline";
  button.type = "button";
  button.textContent = "Copy";
  button.addEventListener("click", () => copyResponse(button, content));
  return button;
}

function appendInlineCopyButton(container, content) {
  const target = container.querySelector("p:last-of-type") || container;
  target.append(createCopyButton(content));
}

async function requireSession() {
  const active = session() && session().expiresAt > Math.floor(Date.now() / 1000);
  if (!active) {
    localStorage.removeItem(storageKeys.session);
    location.replace("/");
    return false;
  }
  try {
    await api("/api/auth/session");
    return true;
  } catch {
    localStorage.removeItem(storageKeys.session);
    location.replace("/");
    return false;
  }
}

function searchingIndicator() {
  return '<span class="d-inline-flex align-items-center gap-2 fg-2"><span class="spinner-border spinner-sm" role="status"><span class="visually-hidden">Searching...</span></span>Searching...</span>';
}

function renderResponses() {
  const items = responses();
  const root = $("#responses");
  if (root) {
    root.replaceChildren();
    items.forEach((item) => {
      const line = document.createElement("div");
      line.className = `message ${item.role} ${item.role === "user" ? "fg-success" : "fg-primary"}`;
      line.innerHTML = item.pending ? searchingIndicator() : renderMarkdown(item.content);
      line.querySelectorAll("p").forEach((paragraph) => paragraph.classList.add("mb-0"));
      if (item.role === "assistant") {
        if (!item.pending) appendInlineCopyButton(line, item.content);
        const divider = document.createElement("hr");
        divider.className = "my-2";
        line.append(divider);
      }
      root.append(line);
    });
    root.scrollTop = root.scrollHeight;
  }
  renderQuestionAnswerCards(items);
}

function renderQuestionAnswerCards(items) {
  const historyCards = $("#qa-history-cards");
  if (!historyCards) return;
  historyCards.replaceChildren();

  const pairs = [];
  for (let index = 0; index < items.length; index += 1) {
    if (items[index].role !== "user") continue;
    const answer = items[index + 1]?.role === "assistant" ? items[index + 1] : null;
    pairs.push({ question: items[index].content, answer });
  }

  pairs.forEach(({ question, answer }, index) => {
    const card = document.createElement("article");
    const isLatest = index === pairs.length - 1;
    const isDesktop = window.matchMedia("(min-width: 768px)").matches;
    card.className = "card shadow-sm flex-shrink-0 d-flex flex-column h-100";
    card.style.width = isDesktop
      ? (isLatest ? "min(44rem, 60vw)" : "min(22rem, 30vw)")
      : (isLatest ? "min(22rem, 85vw)" : "min(18rem, 70vw)");
    if (isLatest) card.id = "latest-qa-card";
    const answerContent = answer?.pending
      ? searchingIndicator()
      : answer ? renderMarkdown(answer.content) : '<span class="fg-2">Waiting for response?</span>';
    card.innerHTML = `<header class="card-header bg-body fg-success overflow-auto flex-shrink-0"><strong>Q</strong> ${renderMarkdown(question)}</header><footer class="card-footer bg-body fg-primary flex-grow-1 overflow-auto"><strong>A</strong> ${answerContent}</footer>`;
    card.querySelectorAll("p").forEach((paragraph) => paragraph.classList.add("mb-0"));
    if (answer && !answer.pending) appendInlineCopyButton(card.querySelector("footer"), answer.content);
    historyCards.append(card);
  });

  requestAnimationFrame(() => requestAnimationFrame(focusLatestQuestionAnswerCard));
}

function focusLatestQuestionAnswerCard() {
  const latestCard = $("#latest-qa-card");
  const historyCards = $("#qa-history-cards");
  if (latestCard && historyCards) historyCards.scrollTo({ left: latestCard.offsetLeft, behavior: "auto" });
}

function resizePrompt(prompt = $("#prompt")) {
  const lineHeight = parseFloat(getComputedStyle(prompt).lineHeight);
  const maxHeight = lineHeight * 10;
  const minHeight = lineHeight * 2;
  prompt.style.height = "auto";
  prompt.style.height = `${Math.max(minHeight, Math.min(prompt.scrollHeight, maxHeight))}px`;
  prompt.classList.toggle("has-overflow", prompt.scrollHeight > maxHeight);
}

async function api(path, options = {}) {
  const current = session();
  const headers = { ...(options.headers || {}) };
  if (!(options.body instanceof FormData)) headers["Content-Type"] = "application/json";
  if (current?.token) headers.Authorization = `Bearer ${current.token}`;
  const response = await fetch(path, { ...options, headers });
  const data = await response.json().catch(() => ({}));
  if (!response.ok) throw new Error(data.error?.message || "Request failed.");
  return data;
}

async function checkHealth() {
  const statusNodes = document.querySelectorAll(".service-status");
  try { const data = await api("/api/health"); statusNodes.forEach((node) => { node.textContent = `Inference: ${data.services.inference}`; }); }
  catch { statusNodes.forEach((node) => { node.textContent = "Service unavailable"; }); }
}

function selectedDocument(form) {
  return form.querySelector('input[type="file"]').files[0] || null;
}

function documentSelection(form) {
  return form.id === "inference-form" ? $("#document-selection") : $("#document-selection-tab-2");
}

function clearDocument(form) {
  form.querySelector('input[type="file"]').value = "";
  const selection = documentSelection(form);
  selection.replaceChildren();
  selection.hidden = true;
}

function renderDocumentSelection(form) {
  const file = selectedDocument(form);
  const selection = documentSelection(form);
  selection.replaceChildren();
  selection.hidden = !file;
  if (!file) return;

  const badge = document.createElement("span");
  badge.className = "badge theme-secondary";
  badge.textContent = file.name;
  const remove = document.createElement("button");
  remove.className = "btn-close ms-2";
  remove.type = "button";
  remove.ariaLabel = "Remove attached document";
  remove.addEventListener("click", () => clearDocument(form));
  badge.append(remove);
  selection.append(badge);
}

async function submitInference(event) {
  event.preventDefault();
  const form = event.currentTarget;
  const input = form.querySelector("textarea");
  const errorSelector = form.id === "inference-form" ? "#inference-error" : "#inference-error-tab-2";
  showError(errorSelector);
  const prompt = input.value.trim();
  if (!prompt) return;

  const document = selectedDocument(form);
  const displayPrompt = document ? `${prompt}

[${document.name}]` : prompt;
  const priorHistory = $("#use-history").checked
    ? responses().filter((item) => !item.pending).slice(-20).map(({ role, content }) => ({ role, content }))
    : [];
  const items = responses();
  const pendingAnswer = { role: "assistant", content: "", pending: true, at: Date.now() };
  items.push({ role: "user", content: displayPrompt, at: Date.now() }, pendingAnswer);
  saveResponses(items);
  input.value = "";
  clearDocument(form);
  resizePrompt(input);
  renderResponses();
  input.disabled = true;

  try {
    const payload = new FormData();
    payload.append("prompt", prompt);
    payload.append("history", JSON.stringify(priorHistory));
    payload.append("model", activeModel());
    if (document) payload.append("document", document);
    const data = await api("/api/inference", { method: "POST", body: payload });
    pendingAnswer.content = data.response;
    delete pendingAnswer.pending;
    saveResponses(items);
    renderResponses();
  } catch (error) {
    if (error.message === "Authentication is required.") {
      localStorage.removeItem(storageKeys.session);
      location.replace("/");
      return;
    }
    pendingAnswer.content = error.message;
    delete pendingAnswer.pending;
    saveResponses(items);
    renderResponses();
    showError(errorSelector, error.message);
  } finally {
    input.disabled = false;
    input.focus();
  }
}

[ $("#inference-form"), $("#inference-form-tab-2") ].forEach((form) => {
  form.addEventListener("submit", submitInference);
  form.querySelector('input[type="file"]').addEventListener("change", () => renderDocumentSelection(form));
});
document.querySelectorAll("[data-document-picker]").forEach((button) => {
  button.addEventListener("click", () => $(`#${button.dataset.documentPicker}`).click());
});
[ $("#prompt"), $("#prompt-tab-2") ].forEach((prompt) => {
  prompt.addEventListener("input", () => resizePrompt(prompt));
  prompt.addEventListener("keydown", (event) => {
    if (!(event.ctrlKey && event.key === "Enter")) return;
    event.preventDefault();
    prompt.closest("form").requestSubmit();
  });
});

function logout() {
  localStorage.removeItem(storageKeys.session);
  location.assign("/");
}

$("#logout-button").addEventListener("click", logout);
migrateResponseStorage();
[ $("#clear-history"), $("#clear-history-tab-2") ].forEach((button) => button.addEventListener("click", () => { localStorage.removeItem(storageKeys.responses); renderResponses(); }));
$("#alternate-tab").addEventListener("shown.bs.tab", () => {
  renderResponses();
  resizePrompt($("#prompt-tab-2"));
  $("#prompt-tab-2").focus();
});
$("#models-tab").addEventListener("shown.bs.tab", () => {
  loadModels();
});
function updateActiveModelBadge() {
  const model = activeModel();
  const badge = $("#active-model-badge");
  if (badge) badge.textContent = model;
}

async function loadModels() {
  try {
    const data = await api("/api/models");
    const current = data.active || activeModel();
    saveActiveModel(current);
    updateActiveModelBadge();
    renderModelSelector(data.models, current);
  } catch {
    updateActiveModelBadge();
    renderModelSelector(AVAILABLE_MODELS, activeModel());
  }
}

function renderModelSelector(models, current) {
  const body = $("#model-selector-body");
  if (!body) return;
  body.replaceChildren();

  const form = document.createElement("form");
  form.id = "model-selector-form";

  models.forEach((model) => {
    const div = document.createElement("div");
    div.className = "form-check mb-3";

    const input = document.createElement("input");
    input.className = "form-check-input";
    input.type = "radio";
    input.name = "model";
    input.id = `model-${model.replace(/\s+/g, "-")}`;
    input.value = model;
    input.checked = model === current;

    const label = document.createElement("label");
    label.className = "form-check-label";
    label.htmlFor = input.id;
    label.textContent = model;

    div.append(input, label);
    form.append(div);
  });

  form.addEventListener("change", async (event) => {
    if (event.target.name !== "model") return;
    const model = event.target.value;
    try {
      await api("/api/models/select", { method: "POST", body: JSON.stringify({ model }) });
      saveActiveModel(model);
      updateActiveModelBadge();
    } catch (error) {
      showError("#model-error", error.message);
      event.target.checked = false;
      const currentInput = form.querySelector(`input[value="${activeModel()}"]`);
      if (currentInput) currentInput.checked = true;
    }
  });

  body.append(form);

  const error = document.createElement("p");
  error.id = "model-error";
  error.className = "fg-danger small mt-2 mb-0";
  error.role = "alert";
  error.hidden = true;
  body.append(error);
}

async function initializeWorkspace() {
  if (!await requireSession()) return;
  document.body.hidden = false;
  [$("#prompt"), $("#prompt-tab-2")].forEach(resizePrompt);
  renderResponses();
  checkHealth();
  loadModels();
  $("#prompt").focus();
}

initializeWorkspace();
