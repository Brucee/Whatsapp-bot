const stateUrl = 'api.php?action=state';

const settingMap = new Map();
const botEnabled = document.querySelector('#bot-enabled');
const approvalMode = document.querySelector('#approval-mode');
const checkinEnabled = document.querySelector('#checkin-enabled');
const checkinInterval = document.querySelector('#checkin-interval');
const checkinText = document.querySelector('#checkin-text');
const messagesEl = document.querySelector('#messages');
const lastSync = document.querySelector('#last-sync');
const messageCount = document.querySelector('#message-count');
const botStatus = document.querySelector('#bot-status');
const modeStatus = document.querySelector('#mode-status');
const checkinStatus = document.querySelector('#checkin-status');
const intervalStatus = document.querySelector('#interval-status');

function settingValue(key, fallback = '') {
  return settingMap.get(key) ?? fallback;
}

function item(title, meta, body) {
  const el = document.createElement('div');
  el.className = 'item';
  el.innerHTML = `<strong></strong><small></small><p></p>`;
  el.querySelector('strong').textContent = title;
  el.querySelector('small').textContent = meta;
  el.querySelector('p').textContent = body;
  return el;
}

function renderList(selector, rows, mapper) {
  const target = document.querySelector(selector);
  target.replaceChildren(...rows.map(mapper));
  if (rows.length === 0) {
    target.append(item('Vuoto', '', 'Ancora nessun dato.'));
  }
}

function formatTime(value) {
  if (!value) return '';
  return value.replace(' ', ' - ');
}

function modeLabel(value) {
  const labels = {
    dry_run: 'Dry run',
    approve: 'Approva',
    auto: 'Auto',
  };
  return labels[value] ?? value;
}

function renderMessages(rows) {
  messagesEl.replaceChildren(...rows.map((row) => {
    const bubble = document.createElement('article');
    bubble.className = `message-bubble ${row.direction === 'out' ? 'outgoing' : 'incoming'}`;
    bubble.innerHTML = `<div class="bubble-body"></div><time></time>`;
    bubble.querySelector('.bubble-body').textContent = row.body;
    bubble.querySelector('time').textContent = formatTime(row.created_at);
    return bubble;
  }));

  if (rows.length === 0) {
    const empty = document.createElement('div');
    empty.className = 'empty-state';
    empty.textContent = 'La conversazione live apparira qui.';
    messagesEl.append(empty);
  }

  messageCount.textContent = rows.length === 1 ? '1 messaggio' : `${rows.length} messaggi`;
  messagesEl.scrollTop = messagesEl.scrollHeight;
}

function renderDraft(row) {
  return item(`#${row.id} ${row.status}`, formatTime(row.created_at), row.response);
}

function renderEvent(row) {
  return item(row.level, formatTime(row.created_at), row.message);
}

async function loadState() {
  const response = await fetch(stateUrl);
  const data = await response.json();

  settingMap.clear();
  data.settings.forEach((row) => settingMap.set(row.key, row.value));

  botEnabled.value = settingValue('bot_enabled', 'false');
  approvalMode.value = settingValue('approval_mode', 'dry_run');
  checkinEnabled.value = settingValue('checkin_enabled', 'false');
  checkinInterval.value = settingValue('checkin_interval_minutes', '30');
  checkinText.value = settingValue('checkin_text', '');

  botStatus.textContent = botEnabled.value === 'true' ? 'Acceso' : 'Spento';
  modeStatus.textContent = modeLabel(approvalMode.value);
  checkinStatus.textContent = checkinEnabled.value === 'true' ? 'Acceso' : 'Spento';
  intervalStatus.textContent = `${checkinInterval.value} min`;
  lastSync.textContent = `Aggiornato ${new Date().toLocaleTimeString('it-IT', { hour: '2-digit', minute: '2-digit', second: '2-digit' })}`;

  renderMessages(data.messages);
  renderList('#drafts', data.drafts, renderDraft);
  renderList('#events', data.events, renderEvent);
}

async function saveSetting(key, value) {
  await fetch('api.php?action=setting', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ key, value }),
  });
  await loadState();
}

document.querySelector('#refresh').addEventListener('click', loadState);
botEnabled.addEventListener('change', () => saveSetting('bot_enabled', botEnabled.value));
approvalMode.addEventListener('change', () => saveSetting('approval_mode', approvalMode.value));
checkinEnabled.addEventListener('change', () => saveSetting('checkin_enabled', checkinEnabled.value));
checkinInterval.addEventListener('change', () => saveSetting('checkin_interval_minutes', checkinInterval.value));
checkinText.addEventListener('change', () => saveSetting('checkin_text', checkinText.value));

loadState();
setInterval(loadState, 10000);
