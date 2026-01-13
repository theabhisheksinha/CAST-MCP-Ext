const chat = document.getElementById('chat');
const promptInput = document.getElementById('prompt');
const sendBtn = document.getElementById('sendBtn');
const settingsBtn = document.getElementById('settingsBtn');
const settingsModal = document.getElementById('settings');
const backendUrlInput = document.getElementById('backendUrl');
const modelSelect = document.getElementById('model');
const appInput = document.getElementById('application');
const saveSettingsBtn = document.getElementById('saveSettings');
const closeSettingsBtn = document.getElementById('closeSettings');
const quickButtons = document.querySelectorAll('.quick');

mermaid.initialize({ startOnLoad: false });

const Storage = {
  async get() {
    return new Promise((resolve) => {
      chrome.storage.sync.get({ backendUrl: 'http://localhost:8000', model: 'gemini-1.5-pro', application: '' }, resolve);
    });
  },
  async set(values) {
    return new Promise((resolve) => {
      chrome.storage.sync.set(values, resolve);
    });
  }
};

function addMessage(role, html) {
  const wrap = document.createElement('div');
  wrap.className = role === 'user' ? 'flex justify-end' : 'flex justify-start';
  const bubble = document.createElement('div');
  bubble.className = role === 'user' ? 'max-w-[80%] bg-indigo-600 text-white p-3 rounded-lg' : 'max-w-[80%] bg-white border p-3 rounded-lg';
  bubble.innerHTML = html;
  wrap.appendChild(bubble);
  chat.appendChild(wrap);
  chat.scrollTop = chat.scrollHeight;
}

function renderMarkdown(md) {
  const html = marked.parse(md);
  const container = document.createElement('div');
  container.innerHTML = html;
  const blocks = container.querySelectorAll('code.language-mermaid, pre code.language-mermaid');
  blocks.forEach(async (block) => {
    const code = block.textContent;
    const id = 'm' + Math.random().toString(36).slice(2);
    const d = document.createElement('div');
    d.className = 'my-3';
    block.parentElement.replaceWith(d);
    try {
      const { svg } = await mermaid.render(id, code);
      d.innerHTML = svg;
    } catch (e) {
      d.innerHTML = `<pre class="bg-red-50 text-red-700 p-2 rounded">${e.message}</pre>`;
    }
  });
  return container.innerHTML;
}

async function send(prompt, trigger) {
  const { backendUrl, model, application } = await Storage.get();
  addMessage('user', renderMarkdown(prompt));
  addMessage('assistant', '<div class="text-sm text-gray-500">Thinking…</div>');
  try {
    const r = await fetch(`${backendUrl}/chat`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ prompt, trigger, model, application })
    });
    const data = await r.json();
    const last = chat.lastElementChild;
    last.querySelector('div').innerHTML = renderMarkdown(data.markdown || '');
  } catch (e) {
    const last = chat.lastElementChild;
    last.querySelector('div').innerHTML = `<pre class="bg-red-50 text-red-700 p-2 rounded">${e.message}</pre>`;
  }
}

sendBtn.addEventListener('click', () => {
  const text = promptInput.value.trim();
  if (!text) return;
  promptInput.value = '';
  send(text);
});

promptInput.addEventListener('keydown', (e) => {
  if (e.key === 'Enter') sendBtn.click();
});

quickButtons.forEach((b) => {
  b.addEventListener('click', () => {
    const trigger = b.dataset.trigger;
    send(`Generate a ${trigger} using CAST insights. Include diagrams.`, trigger);
  });
});

settingsBtn.addEventListener('click', async () => {
  const { backendUrl, model, application } = await Storage.get();
  backendUrlInput.value = backendUrl;
  modelSelect.value = model;
  appInput.value = application || '';
  settingsModal.classList.remove('hidden');
});

closeSettingsBtn.addEventListener('click', () => {
  settingsModal.classList.add('hidden');
});

saveSettingsBtn.addEventListener('click', async () => {
  const backendUrl = backendUrlInput.value.trim() || 'http://localhost:8000';
  const model = modelSelect.value;
  const application = appInput.value.trim();
  await Storage.set({ backendUrl, model, application });
  settingsModal.classList.add('hidden');
});
