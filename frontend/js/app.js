const sessionId = 'sess_' + Math.random().toString(36).slice(2, 10);
const ws = new WebSocket(`ws://${window.location.host}/ws/${sessionId}`);

const chatMessages = document.getElementById('chat-messages');
const chatInput = document.getElementById('chat-input');
const btnSend = document.getElementById('btn-send');
const btnToggleForm = document.getElementById('btn-toggle-form');
const btnCloseForm = document.getElementById('btn-close-form');
const equipmentPanel = document.getElementById('equipment-panel');
const btnSubmitEquipment = document.getElementById('btn-submit-equipment');
const btnNewChat = document.getElementById('btn-new-chat');
const historyList = document.getElementById('history-list');
const agentChips = document.querySelectorAll('.agent-chip');

let selectedAgent = null;
let isReceiving = false;
let currentBubble = null;

// Agent metadata
const AGENT_META = {
  '装备分析师': { avatar: '分', class: 'avatar-analyst', color: '#00D4AA' },
  '价格评估师': { avatar: '估', class: 'avatar-evaluator', color: '#FFB800' },
  '装备对比顾问': { avatar: '比', class: 'avatar-comparison', color: '#8B5CF6' },
  '出装顾问': { avatar: '装', class: 'avatar-build', color: '#F43F5E' },
};

// WebSocket events
ws.onopen = () => {
  document.getElementById('model-status').textContent = '模型在线';
};

ws.onclose = () => {
  document.getElementById('model-status').textContent = '连接断开';
};

ws.onmessage = (event) => {
  const data = JSON.parse(event.data);
  if (data.type === 'agent_start') {
    isReceiving = true;
    currentBubble = createAgentBubble(data.agent);
  } else if (data.type === 'token') {
    if (currentBubble) {
      appendToBubble(currentBubble, data.content);
    }
  } else if (data.type === 'agent_end') {
    isReceiving = false;
    if (currentBubble) {
      const markdownText = currentBubble.textContent;
      currentBubble.innerHTML = marked.parse(markdownText);
      if (currentBubble.parentElement) {
        addActionButtons(currentBubble.parentElement);
      }
    }
    currentBubble = null;
  } else if (data.type === 'error') {
    appendSystemMessage(data.message, 'danger');
    isReceiving = false;
  }
};

function createAgentBubble(agentName) {
  const meta = AGENT_META[agentName] || { avatar: 'AI', class: 'avatar-analyst', color: '#00D4AA' };
  const wrapper = document.createElement('div');
  wrapper.className = 'flex gap-3 animate-fade-in-up';
  wrapper.innerHTML = `
    <div class="w-9 h-9 rounded-full flex-shrink-0 flex items-center justify-center text-xs font-bold ${meta.class} text-white">${meta.avatar}</div>
    <div class="flex-1 max-w-3xl">
      <div class="text-xs font-medium mb-1" style="color: ${meta.color}">${agentName}</div>
      <div class="msg-bubble-agent rounded-2xl rounded-tl-sm px-5 py-3 text-sm leading-relaxed" style="color: var(--text-primary);"></div>
    </div>
  `;
  chatMessages.appendChild(wrapper);
  chatMessages.scrollTop = chatMessages.scrollHeight;
  return wrapper.querySelector('.msg-bubble-agent');
}

function appendToBubble(bubble, text) {
  bubble.textContent += text;
  chatMessages.scrollTop = chatMessages.scrollHeight;
}

function appendUserMessage(text) {
  const wrapper = document.createElement('div');
  wrapper.className = 'flex gap-3 justify-end animate-fade-in-up';
  wrapper.innerHTML = `
    <div class="msg-bubble-user rounded-2xl rounded-tr-sm px-5 py-3 max-w-3xl text-sm leading-relaxed" style="color: var(--text-primary);">${escapeHtml(text)}</div>
    <div class="w-9 h-9 rounded-full flex-shrink-0 flex items-center justify-center text-xs font-bold avatar-user text-white">我</div>
  `;
  chatMessages.appendChild(wrapper);
  chatMessages.scrollTop = chatMessages.scrollHeight;
}

function appendSystemMessage(text, level) {
  const color = level === 'danger' ? 'var(--danger)' : 'var(--text-muted)';
  const wrapper = document.createElement('div');
  wrapper.className = 'flex justify-center animate-fade-in-up';
  wrapper.innerHTML = `<span class="text-xs px-3 py-1 rounded-full" style="background: var(--bg-card); color: ${color};">${escapeHtml(text)}</span>`;
  chatMessages.appendChild(wrapper);
  chatMessages.scrollTop = chatMessages.scrollHeight;
}

function escapeHtml(text) {
  const div = document.createElement('div');
  div.textContent = text;
  return div.innerHTML;
}

function sendChat(text) {
  if (!text.trim() || isReceiving) return;
  appendUserMessage(text);
  ws.send(JSON.stringify({ type: 'chat', text: text, agent_type: selectedAgent }));
  addHistoryItem(text);
}

function addActionButtons(wrapper) {
  const actions = document.createElement('div');
  actions.className = 'flex gap-2 mt-2 ml-12';
  actions.innerHTML = `
    <button class="action-confirm px-3 py-1.5 rounded-lg text-xs font-medium btn-cyber" style="background: rgba(0,212,170,0.15); color: var(--accent-cyan); border: 1px solid rgba(0,212,170,0.3);">确认结果</button>
    <button class="action-search px-3 py-1.5 rounded-lg text-xs font-medium" style="background: rgba(255,184,0,0.15); color: var(--accent-amber); border: 1px solid rgba(255,184,0,0.3);">重新分析</button>
  `;
  actions.querySelector('.action-confirm').addEventListener('click', () => {
    sendChat('确认，结果没问题');
    actions.remove();
  });
  actions.querySelector('.action-search').addEventListener('click', () => {
    sendChat('请重新分析');
    actions.remove();
  });
  wrapper.appendChild(actions);
  chatMessages.scrollTop = chatMessages.scrollHeight;
}

function addHistoryItem(text) {
  const div = document.createElement('div');
  div.className = 'history-item px-3 py-2 rounded-lg cursor-pointer text-sm truncate';
  div.style.color = 'var(--text-secondary)';
  div.textContent = text.slice(0, 30) + (text.length > 30 ? '...' : '');
  historyList.prepend(div);
}

// Input handling
btnSend.addEventListener('click', () => {
  sendChat(chatInput.value);
  chatInput.value = '';
  chatInput.style.height = 'auto';
});

chatInput.addEventListener('keydown', (e) => {
  if (e.key === 'Enter' && !e.shiftKey) {
    e.preventDefault();
    btnSend.click();
  }
});

chatInput.addEventListener('input', () => {
  chatInput.style.height = 'auto';
  chatInput.style.height = Math.min(chatInput.scrollHeight, 120) + 'px';
});

// Equipment form
btnToggleForm.addEventListener('click', () => {
  equipmentPanel.classList.toggle('hidden');
});

btnCloseForm.addEventListener('click', () => {
  equipmentPanel.classList.add('hidden');
});

btnSubmitEquipment.addEventListener('click', () => {
  const game = document.getElementById('eq-game').value;
  const name = document.getElementById('eq-name').value.trim();
  const quality = document.getElementById('eq-quality').value;
  const level = document.getElementById('eq-level').value;
  const category = document.getElementById('eq-category').value.trim();
  const attributesRaw = document.getElementById('eq-attributes').value.trim();
  const description = document.getElementById('eq-description').value.trim();

  if (!name) {
    alert('请输入装备名称');
    return;
  }

  const attributes = attributesRaw.split('\n').filter(Boolean).map(line => {
    const [n, v] = line.split(/[:：]/);
    return { name: (n || '').trim(), value: (v || '').trim() };
  }).filter(a => a.name);

  const data = {
    type: 'equipment',
    data: { game, name, quality, level: parseInt(level) || 1, category, attributes, description },
    agent_type: selectedAgent,
  };

  const gameLabelMap = { lol: '英雄联盟', hok: '王者荣耀' };
  appendUserMessage(`[装备录入] ${name} (${gameLabelMap[game] || game})`);
  ws.send(JSON.stringify(data));
  addHistoryItem(`装备: ${name}`);
  equipmentPanel.classList.add('hidden');
});

// Agent chips
agentChips.forEach(chip => {
  chip.addEventListener('click', () => {
    const agent = chip.dataset.agent;
    if (selectedAgent === agent) {
      selectedAgent = null;
      chip.style.background = 'var(--bg-card)';
      chip.style.color = 'var(--text-secondary)';
      chip.style.borderColor = 'rgba(55,65,81,1)';
    } else {
      selectedAgent = agent;
      agentChips.forEach(c => {
        c.style.background = 'var(--bg-card)';
        c.style.color = 'var(--text-secondary)';
        c.style.borderColor = 'rgba(55,65,81,1)';
      });
      const colors = { analyst: '#00D4AA', evaluator: '#FFB800', comparison: '#8B5CF6', build: '#F43F5E' };
      chip.style.background = colors[agent] + '22';
      chip.style.color = colors[agent];
      chip.style.borderColor = colors[agent];
    }
  });
});

// Quick build / compare buttons
const btnQuickBuild = document.getElementById('btn-quick-build');
const btnQuickCompare = document.getElementById('btn-quick-compare');

btnQuickBuild.addEventListener('click', () => {
  const game = document.getElementById('eq-game').value;
  const hero = document.getElementById('eq-hero').value.trim();
  const name = document.getElementById('eq-name').value.trim();
  if (!hero) {
    alert('请输入英雄名称');
    return;
  }
  const eqs = name ? [name] : [];
  const text = `请分析${hero}在${game === 'hok' ? '王者荣耀' : '英雄联盟'}的出装收益，当前装备：${eqs.join('、') || '暂无'}`;
  sendChat(text);
  equipmentPanel.classList.add('hidden');
});

btnQuickCompare.addEventListener('click', () => {
  const game = document.getElementById('eq-game').value;
  const name = document.getElementById('eq-name').value.trim();
  if (!name) {
    alert('请输入至少一件装备名称');
    return;
  }
  // 支持用逗号、顿号分隔多件装备
  const names = name.split(/[,，、/]/).map(s => s.trim()).filter(Boolean);
  const text = `请对比以下${game === 'hok' ? '王者荣耀' : '英雄联盟'}装备：${names.join('、')}`;
  sendChat(text);
  equipmentPanel.classList.add('hidden');
});

// New chat
btnNewChat.addEventListener('click', () => {
  chatMessages.innerHTML = '';
  const welcome = document.createElement('div');
  welcome.className = 'flex gap-3 animate-fade-in-up';
  welcome.innerHTML = `
    <div class="w-9 h-9 rounded-full flex-shrink-0 flex items-center justify-center text-xs font-bold avatar-analyst text-white">分</div>
    <div class="msg-bubble-agent rounded-2xl rounded-tl-sm px-5 py-3 max-w-3xl text-sm leading-relaxed" style="color: var(--text-primary);">
      新对话已开启！支持查询装备价格、装备对比和英雄出装分析。
    </div>
  `;
  chatMessages.appendChild(welcome);
});
