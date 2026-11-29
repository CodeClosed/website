/**
 * Vihaan AI — Floating Portfolio Assistant Widget
 * Pure Vanilla JS, zero dependencies, session-persisted history, safe link rendering.
 */
(function () {
  const OPENING_MESSAGE =
    "Hi! I'm Vihaan's AI assistant. Curious about his projects, education, technical skills or experience? Ask me anything.";

  const SUGGESTED_QUESTIONS = [
    'Who is Vihaan Varshney?',
    'What projects has he built?',
    'What are his technical skills?',
    'Where did he study?',
    'What professional experience does he have?',
    'Where can I find his GitHub and LinkedIn?'
  ];

  const SESSION_KEY = 'vihaan_ai_chat_session_v1';

  function resolveApiBaseUrl() {
    if (window.VIHAAN_AI_CONFIG && window.VIHAAN_AI_CONFIG.apiBaseUrl) {
      return window.VIHAAN_AI_CONFIG.apiBaseUrl.replace(/\/+$/, '');
    }
    const host = window.location.hostname;
    if (host === 'localhost' || host === '127.0.0.1' || host === '') {
      return 'http://127.0.0.1:8000';
    }
    const meta = document.querySelector('meta[name="vihaan-ai-api"]');
    if (meta && meta.content) {
      return meta.content.trim().replace(/\/+$/, '');
    }
    return 'https://vihaan-ai-api.onrender.com';
  }

  const API_BASE = resolveApiBaseUrl();

  function loadSession() {
    try {
      const raw = sessionStorage.getItem(SESSION_KEY);
      if (!raw) return { conversationId: null, messages: [] };
      const parsed = JSON.parse(raw);
      return {
        conversationId: parsed.conversationId || null,
        messages: Array.isArray(parsed.messages) ? parsed.messages : []
      };
    } catch {
      return { conversationId: null, messages: [] };
    }
  }

  function saveSession(state) {
    try {
      sessionStorage.setItem(
        SESSION_KEY,
        JSON.stringify({
          conversationId: state.conversationId,
          messages: state.messages.slice(-20)
        })
      );
    } catch {
      // Ignore storage quota errors
    }
  }

  /**
   * Safely render plain text with Markdown **bold** and [label](https://...) links.
   */
  function appendFormattedText(container, text) {
    const tokenPattern = /(\*\*([^*]+)\*\*|\[([^\]]+)\]\((https?:\/\/[^\s)]+)\))/g;
    let lastIndex = 0;
    let match;

    while ((match = tokenPattern.exec(text)) !== null) {
      if (match.index > lastIndex) {
        container.appendChild(document.createTextNode(text.slice(lastIndex, match.index)));
      }
      if (match[2]) {
        const strong = document.createElement('strong');
        strong.textContent = match[2];
        container.appendChild(strong);
      } else if (match[3] && match[4]) {
        const anchor = document.createElement('a');
        anchor.href = match[4];
        anchor.textContent = match[3];
        anchor.target = '_blank';
        anchor.rel = 'noopener noreferrer';
        container.appendChild(anchor);
      }
      lastIndex = tokenPattern.lastIndex;
    }

    if (lastIndex < text.length) {
      container.appendChild(document.createTextNode(text.slice(lastIndex)));
    }
  }

  function initWidget() {
    if (document.getElementById('vaiWidgetRoot')) return;

    const state = loadSession();
    let isLoading = false;
    let lastFailedQuestion = null;

    // Build DOM
    const root = document.createElement('div');
    root.id = 'vaiWidgetRoot';
    root.className = 'vai-widget-root';

    const launcher = document.createElement('button');
    launcher.type = 'button';
    launcher.className = 'vai-launcher';
    launcher.setAttribute('aria-label', "Open Vihaan's AI Assistant");
    launcher.setAttribute('aria-expanded', 'false');
    launcher.innerHTML =
      '<span class="vai-launcher-dot" aria-hidden="true"></span><span>Ask Vihaan AI</span>';

    const panel = document.createElement('section');
    panel.className = 'vai-panel';
    panel.setAttribute('role', 'dialog');
    panel.setAttribute('aria-label', "Vihaan's AI Portfolio Assistant");
    panel.setAttribute('aria-hidden', 'true');

    panel.innerHTML = `
      <header class="vai-header">
        <div class="vai-header-title-wrap">
          <div class="vai-header-title">Vihaan AI</div>
          <div class="vai-header-subtitle">Portfolio RAG Assistant</div>
        </div>
        <div class="vai-header-actions">
          <button type="button" class="vai-icon-btn" data-vai-clear title="New conversation" aria-label="New conversation">
            <svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M3 12a9 9 0 1 0 9-9 9.75 9.75 0 0 0-6.74 2.74L3 8"/><path d="M3 3v5h5"/></svg>
          </button>
          <button type="button" class="vai-icon-btn" data-vai-close title="Close assistant" aria-label="Close assistant">
            <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M18 6 6 18"/><path d="m6 6 12 12"/></svg>
          </button>
        </div>
      </header>
      <div class="vai-messages" id="vaiMessages" aria-live="polite"></div>
      <form class="vai-composer" id="vaiComposer">
        <input type="text" class="vai-input" id="vaiInput" placeholder="Ask about projects, skills, education..." maxlength="1000" autocomplete="off" aria-label="Ask a question about Vihaan" />
        <button type="submit" class="vai-send-btn" id="vaiSendBtn">Send</button>
      </form>
    `;

    root.appendChild(launcher);
    root.appendChild(panel);
    document.body.appendChild(root);

    const messagesEl = panel.querySelector('#vaiMessages');
    const composerEl = panel.querySelector('#vaiComposer');
    const inputEl = panel.querySelector('#vaiInput');
    const sendBtn = panel.querySelector('#vaiSendBtn');
    const closeBtn = panel.querySelector('[data-vai-close]');
    const clearBtn = panel.querySelector('[data-vai-clear]');

    function scrollToBottom() {
      messagesEl.scrollTop = messagesEl.scrollHeight;
    }

    function renderMessageBubble(msg) {
      const bubble = document.createElement('div');
      bubble.className = `vai-msg ${msg.role === 'user' ? 'vai-msg-user' : 'vai-msg-assistant'}`;

      if (msg.role === 'user') {
        bubble.textContent = msg.content;
      } else {
        appendFormattedText(bubble, msg.content);
        if (Array.isArray(msg.sources) && msg.sources.length > 0) {
          const sourcesWrap = document.createElement('div');
          sourcesWrap.className = 'vai-sources';
          const seenUrls = new Set();
          msg.sources.slice(0, 4).forEach((src) => {
            if (!src.url || seenUrls.has(src.url)) return;
            seenUrls.add(src.url);
            const chip = document.createElement('a');
            chip.className = 'vai-source-chip';
            chip.href = src.url;
            chip.target = '_blank';
            chip.rel = 'noopener noreferrer';
            chip.textContent = src.title || src.category || 'Source';
            sourcesWrap.appendChild(chip);
          });
          if (sourcesWrap.childElementCount > 0) {
            bubble.appendChild(sourcesWrap);
          }
        }
      }
      messagesEl.appendChild(bubble);
    }

    function renderSuggestions() {
      const wrap = document.createElement('div');
      wrap.className = 'vai-suggestions';
      SUGGESTED_QUESTIONS.forEach((q) => {
        const btn = document.createElement('button');
        btn.type = 'button';
        btn.className = 'vai-suggestion-btn';
        btn.textContent = q;
        btn.addEventListener('click', () => sendQuestion(q));
        wrap.appendChild(btn);
      });
      messagesEl.appendChild(wrap);
    }

    function renderConversation() {
      messagesEl.innerHTML = '';
      renderMessageBubble({ role: 'assistant', content: OPENING_MESSAGE });
      if (state.messages.length === 0) {
        renderSuggestions();
      } else {
        state.messages.forEach(renderMessageBubble);
      }
      scrollToBottom();
    }

    function setOpen(isOpen) {
      panel.classList.toggle('open', isOpen);
      panel.setAttribute('aria-hidden', String(!isOpen));
      launcher.setAttribute('aria-expanded', String(isOpen));
      if (isOpen) {
        requestAnimationFrame(() => inputEl.focus());
      } else {
        launcher.focus();
      }
    }

    async function sendQuestion(rawQuestion, isRetry = false) {
      const question = rawQuestion.trim();
      if (!question || isLoading) return;

      // Remove existing error banner if any
      const existingErr = messagesEl.querySelector('.vai-error-box');
      if (existingErr) existingErr.remove();

      if (!isRetry) {
        const userMsg = { role: 'user', content: question };
        state.messages.push(userMsg);
        saveSession(state);
        renderConversation();
      }

      isLoading = true;
      sendBtn.disabled = true;
      inputEl.value = '';

      const typingEl = document.createElement('div');
      typingEl.className = 'vai-msg vai-msg-assistant vai-typing';
      typingEl.setAttribute('aria-label', 'Thinking');
      typingEl.innerHTML = '<span></span><span></span><span></span>';
      messagesEl.appendChild(typingEl);
      scrollToBottom();

      try {
        const historyPayload = state.messages
          .slice(0, -1)
          .slice(-8)
          .map((m) => ({ role: m.role, content: m.content }));

        const response = await fetch(`${API_BASE}/chat`, {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({
            question,
            conversation_id: state.conversationId,
            history: historyPayload
          })
        });

        if (!response.ok) {
          let detail = `Request failed (${response.status})`;
          try {
            const errBody = await response.json();
            if (errBody && errBody.detail) detail = errBody.detail;
          } catch {
            // ignore JSON parse error
          }
          throw new Error(detail);
        }

        const data = await response.json();
        state.conversationId = data.conversation_id || state.conversationId;
        state.messages.push({
          role: 'assistant',
          content: data.answer,
          sources: data.sources || []
        });
        lastFailedQuestion = null;
        saveSession(state);
        renderConversation();
      } catch (err) {
        typingEl.remove();
        lastFailedQuestion = question;
        const errBox = document.createElement('div');
        errBox.className = 'vai-error-box';
        const msgSpan = document.createElement('span');
        msgSpan.textContent = err.message || 'Unable to reach Vihaan AI right now.';
        const retryBtn = document.createElement('button');
        retryBtn.type = 'button';
        retryBtn.className = 'vai-retry-btn';
        retryBtn.textContent = 'Retry';
        retryBtn.addEventListener('click', () => {
          if (lastFailedQuestion) sendQuestion(lastFailedQuestion, true);
        });
        errBox.appendChild(msgSpan);
        errBox.appendChild(retryBtn);
        messagesEl.appendChild(errBox);
        scrollToBottom();
      } finally {
        isLoading = false;
        sendBtn.disabled = false;
        inputEl.focus();
      }
    }

    launcher.addEventListener('click', () => setOpen(true));
    closeBtn.addEventListener('click', () => setOpen(false));
    clearBtn.addEventListener('click', () => {
      state.conversationId = null;
      state.messages = [];
      lastFailedQuestion = null;
      saveSession(state);
      renderConversation();
    });

    composerEl.addEventListener('submit', (e) => {
      e.preventDefault();
      sendQuestion(inputEl.value);
    });

    document.addEventListener('keydown', (e) => {
      if (e.key === 'Escape' && panel.classList.contains('open')) {
        setOpen(false);
      }
    });

    renderConversation();
  }

  if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', initWidget);
  } else {
    initWidget();
  }
})();
