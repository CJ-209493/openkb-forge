const projectInput = document.querySelector('#project-id');
const projectStatus = document.querySelector('#project-status');
const buildStatus = document.querySelector('#build-status');
const messages = document.querySelector('#messages');

async function request(url, options = {}) {
  const response = await fetch(url, options);
  const payload = await response.json().catch(() => ({}));
  if (!response.ok) throw new Error(payload.detail || `Request failed: ${response.status}`);
  return payload;
}

function projectId() {
  return projectInput.value.trim();
}

function addMessage(role, text) {
  const item = document.createElement('article');
  item.className = `message ${role}`;
  const content = document.createElement('pre');
  content.textContent = text;
  item.appendChild(content);
  messages.appendChild(item);
  messages.scrollTop = messages.scrollHeight;
  return content;
}

async function pollJob(jobId) {
  for (;;) {
    const job = await request(`/v1/projects/${encodeURIComponent(projectId())}/jobs/${jobId}`);
    buildStatus.textContent = `Build status: ${job.status}${job.doc_id ? `\nDocument: ${job.doc_id}` : ''}${job.error ? `\n${job.error}` : ''}`;
    if (['added', 'skipped', 'failed'].includes(job.status)) return;
    await new Promise((resolve) => window.setTimeout(resolve, 1200));
  }
}

document.querySelector('#create-project').addEventListener('click', async () => {
  try {
    const payload = await request('/v1/projects', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ project_id: projectId() }),
    });
    projectStatus.textContent = `Ready: ${payload.project_id}`;
  } catch (error) {
    projectStatus.textContent = error.message;
  }
});

document.querySelector('#provider-check').addEventListener('click', async (event) => {
  event.currentTarget.disabled = true;
  try {
    const payload = await request('/v1/provider/health');
    document.querySelector('#service-status').textContent = payload.ok ? `Provider ready: ${payload.model || 'connected'}` : payload.error;
  } catch (error) {
    document.querySelector('#service-status').textContent = error.message;
  } finally {
    event.currentTarget.disabled = false;
  }
});

document.querySelector('#upload-form').addEventListener('submit', async (event) => {
  event.preventDefault();
  const button = event.currentTarget.querySelector('button');
  button.disabled = true;
  buildStatus.textContent = 'Uploading';
  try {
    const payload = await request(`/v1/projects/${encodeURIComponent(projectId())}/documents`, {
      method: 'POST', body: new FormData(event.currentTarget),
    });
    await pollJob(payload.job_id);
  } catch (error) {
    buildStatus.textContent = error.message;
  } finally {
    button.disabled = false;
  }
});

document.querySelector('#chat-form').addEventListener('submit', async (event) => {
  event.preventDefault();
  const question = document.querySelector('#question');
  const text = question.value.trim();
  if (!text) return;
  addMessage('user', text);
  question.value = '';
  const pending = addMessage('assistant', 'Searching knowledge base');
  try {
    const payload = await request(`/v1/projects/${encodeURIComponent(projectId())}/chat`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ question: text }),
    });
    pending.textContent = payload.answer_markdown;
  } catch (error) {
    pending.textContent = `Request failed: ${error.message}`;
  }
});

request('/health')
  .then(() => { document.querySelector('#service-status').textContent = 'Service ready'; })
  .catch((error) => { document.querySelector('#service-status').textContent = error.message; });
