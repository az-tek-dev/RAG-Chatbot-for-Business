const state = {
  apiKey: localStorage.getItem("rag_api_key") || "",
  tenantId: localStorage.getItem("rag_tenant_id") || "demo",
  knowledgeBaseId: null,
  conversationId: null,
};

const els = {
  apiKey: document.getElementById("apiKey"),
  tenantId: document.getElementById("tenantId"),
  saveAuth: document.getElementById("saveAuth"),
  kbForm: document.getElementById("kbForm"),
  kbName: document.getElementById("kbName"),
  kbDescription: document.getElementById("kbDescription"),
  kbList: document.getElementById("kbList"),
  refreshKb: document.getElementById("refreshKb"),
  fileInput: document.getElementById("fileInput"),
  docList: document.getElementById("docList"),
  messages: document.getElementById("messages"),
  chatForm: document.getElementById("chatForm"),
  chatInput: document.getElementById("chatInput"),
  activeKbName: document.getElementById("activeKbName"),
  statusLine: document.getElementById("statusLine"),
  newChat: document.getElementById("newChat"),
};

els.apiKey.value = state.apiKey;
els.tenantId.value = state.tenantId;

function headers(json = true) {
  const result = {
    "X-API-Key": state.apiKey,
    "X-Tenant-Id": state.tenantId,
  };
  if (json) result["Content-Type"] = "application/json";
  return result;
}

async function api(path, options = {}) {
  const response = await fetch(path, options);
  if (!response.ok) {
    let detail = `Request failed (${response.status})`;
    try {
      const body = await response.json();
      detail = body.detail || detail;
    } catch (_) {
      /* ignore */
    }
    throw new Error(detail);
  }
  if (response.status === 204) return null;
  return response.json();
}

function setStatus(text, isError = false) {
  els.statusLine.textContent = text;
  els.statusLine.className = isError ? "error" : "";
}

function renderEmpty() {
  els.messages.innerHTML = `
    <div class="empty-state">
      <h3>Ask about your product docs</h3>
      <p>Create a knowledge base, upload files, then ask a question. The assistant cites the source chunks it used.</p>
    </div>
  `;
}

function appendBubble(role, text, citations = []) {
  const empty = els.messages.querySelector(".empty-state");
  if (empty) empty.remove();
  const bubble = document.createElement("div");
  bubble.className = `bubble ${role}`;
  bubble.textContent = text;
  if (citations.length) {
    const wrap = document.createElement("div");
    wrap.className = "citations";
    citations.forEach((item) => {
      const citation = document.createElement("div");
      citation.className = "citation";
      citation.textContent = `${item.filename} #${item.chunk_index}: ${item.snippet}`;
      wrap.appendChild(citation);
    });
    bubble.appendChild(wrap);
  }
  els.messages.appendChild(bubble);
  els.messages.scrollTop = els.messages.scrollHeight;
  return bubble;
}

async function loadKnowledgeBases() {
  const items = await api("/api/v1/knowledge-bases", { headers: headers() });
  els.kbList.innerHTML = "";
  items.forEach((item) => {
    const li = document.createElement("li");
    li.className = item.id === state.knowledgeBaseId ? "active" : "";
    li.innerHTML = `<strong>${item.name}</strong><div class="meta">${item.document_count} documents</div>`;
    li.onclick = () => selectKnowledgeBase(item);
    els.kbList.appendChild(li);
  });
}

async function selectKnowledgeBase(item) {
  state.knowledgeBaseId = item.id;
  state.conversationId = null;
  els.activeKbName.textContent = item.name;
  renderEmpty();
  await loadKnowledgeBases();
  await loadDocuments();
}

async function loadDocuments() {
  els.docList.innerHTML = "";
  if (!state.knowledgeBaseId) return;
  const items = await api(`/api/v1/knowledge-bases/${state.knowledgeBaseId}/documents`, {
    headers: headers(),
  });
  items.forEach((item) => {
    const li = document.createElement("li");
    li.innerHTML = `<strong>${item.filename}</strong><div class="meta">${item.chunk_count} chunks · ${item.status}</div>`;
    els.docList.appendChild(li);
  });
}

els.saveAuth.onclick = async () => {
  state.apiKey = els.apiKey.value.trim();
  state.tenantId = els.tenantId.value.trim() || "demo";
  localStorage.setItem("rag_api_key", state.apiKey);
  localStorage.setItem("rag_tenant_id", state.tenantId);
  try {
    await loadKnowledgeBases();
    setStatus("Access saved. Knowledge bases loaded.");
  } catch (error) {
    setStatus(error.message, true);
  }
};

els.refreshKb.onclick = async () => {
  try {
    await loadKnowledgeBases();
  } catch (error) {
    setStatus(error.message, true);
  }
};

els.kbForm.onsubmit = async (event) => {
  event.preventDefault();
  try {
    const created = await api("/api/v1/knowledge-bases", {
      method: "POST",
      headers: headers(),
      body: JSON.stringify({
        name: els.kbName.value.trim(),
        description: els.kbDescription.value.trim(),
      }),
    });
    els.kbName.value = "";
    els.kbDescription.value = "";
    await selectKnowledgeBase(created);
    setStatus(`Created knowledge base "${created.name}".`);
  } catch (error) {
    setStatus(error.message, true);
  }
};

els.fileInput.onchange = async () => {
  const file = els.fileInput.files[0];
  if (!file || !state.knowledgeBaseId) {
    setStatus("Select a knowledge base before uploading.", true);
    return;
  }
  const form = new FormData();
  form.append("file", file);
  try {
    setStatus(`Indexing ${file.name}...`);
    await api(`/api/v1/knowledge-bases/${state.knowledgeBaseId}/documents`, {
      method: "POST",
      headers: headers(false),
      body: form,
    });
    els.fileInput.value = "";
    await loadDocuments();
    await loadKnowledgeBases();
    setStatus(`${file.name} indexed.`);
  } catch (error) {
    setStatus(error.message, true);
  }
};

els.newChat.onclick = () => {
  state.conversationId = null;
  renderEmpty();
};

els.chatForm.onsubmit = async (event) => {
  event.preventDefault();
  const message = els.chatInput.value.trim();
  if (!message) return;
  if (!state.knowledgeBaseId) {
    setStatus("Select a knowledge base first.", true);
    return;
  }

  appendBubble("user", message);
  els.chatInput.value = "";
  const assistantBubble = appendBubble("assistant", "");
  const answerNode = document.createTextNode("");
  assistantBubble.appendChild(answerNode);
  setStatus("Retrieving sources and generating an answer...");

  try {
    const response = await fetch("/api/v1/chat/stream", {
      method: "POST",
      headers: headers(),
      body: JSON.stringify({
        knowledge_base_id: state.knowledgeBaseId,
        conversation_id: state.conversationId,
        message,
        stream: true,
      }),
    });
    if (!response.ok) {
      const body = await response.json().catch(() => ({}));
      throw new Error(body.detail || `Chat failed (${response.status})`);
    }

    const reader = response.body.getReader();
    const decoder = new TextDecoder();
    let buffer = "";
    let citations = [];

    while (true) {
      const { value, done } = await reader.read();
      if (done) break;
      buffer += decoder.decode(value, { stream: true });
      const parts = buffer.split("\n\n");
      buffer = parts.pop();
      for (const part of parts) {
        const eventLine = part.split("\n").find((line) => line.startsWith("event:"));
        const dataLine = part.split("\n").find((line) => line.startsWith("data:"));
        if (!eventLine || !dataLine) continue;
        const event = eventLine.replace("event:", "").trim();
        const data = JSON.parse(dataLine.replace("data:", "").trim());
        if (event === "meta") {
          state.conversationId = data.conversation_id;
          citations = data.citations || [];
        }
        if (event === "token") {
          answerNode.textContent += data.text;
        }
        if (event === "done") {
          if (citations.length) {
            const wrap = document.createElement("div");
            wrap.className = "citations";
            citations.forEach((item) => {
              const citation = document.createElement("div");
              citation.className = "citation";
              citation.textContent = `${item.filename} #${item.chunk_index}: ${item.snippet}`;
              wrap.appendChild(citation);
            });
            assistantBubble.appendChild(wrap);
          }
          setStatus("Answer grounded in retrieved knowledge-base chunks.");
        }
      }
    }
  } catch (error) {
    assistantBubble.textContent = error.message;
    setStatus(error.message, true);
  }
};

if (state.apiKey) {
  loadKnowledgeBases().catch((error) => setStatus(error.message, true));
}
