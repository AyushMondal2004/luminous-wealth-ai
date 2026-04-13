/**
 * Luminous Wealth AI — AI Chat Module
 * Handles multi-turn Claude conversation, message rendering,
 * streaming indicator, voice input, history, and context injection.
 *
 * Dependencies: api.js, app.js
 * Works on: ai-chat.html (sidebar chat page)
 * Also used by: index.html (embedded chat panel)
 */

window.LWChat = (() => {

  // ─── Chat State ──────────────────────────────────────────────────────────
  const _state = {
    isLoading:  false,
    messages:   [],          // { role, content, timestamp }
    context:    null,        // Last-loaded financial context
    inputEl:    null,
    messagesEl: null,
    sendBtn:    null,
  };

  // ─── Config ───────────────────────────────────────────────────────────────
  const CONFIG = {
    maxHistoryDisplay: 50,     // Max messages to show in the thread
    typingDelayMs:     600,    // Time before AI response appears
    contextRefreshMs:  60_000, // How often to refresh financial context
  };

  // ═══════════════════════════════════════════════════════════════════════
  // INIT
  // ═══════════════════════════════════════════════════════════════════════
  function init({
    messagesId  = "chat-messages",
    inputId     = "chat-input",
    sendBtnId   = "send-btn",
    welcomeMsg  = true,
  } = {}) {
    _state.messagesEl = document.getElementById(messagesId);
    _state.inputEl    = document.getElementById(inputId);
    _state.sendBtn    = document.getElementById(sendBtnId);

    if (!_state.messagesEl || !_state.inputEl) return;

    // Wire up events
    _state.inputEl.addEventListener("keydown", e => {
      if (e.key === "Enter" && !e.shiftKey) { e.preventDefault(); send(); }
    });

    if (_state.sendBtn) {
      _state.sendBtn.addEventListener("click", send);
    }

    if (welcomeMsg) _appendWelcome();

    // Load financial context in background
    _refreshContext();
    setInterval(_refreshContext, CONFIG.contextRefreshMs);
  }

  // ═══════════════════════════════════════════════════════════════════════
  // CONTEXT LOADER
  // ═══════════════════════════════════════════════════════════════════════
  async function _refreshContext() {
    const summary = await LW.Analytics.summary().catch(() => null);
    if (summary) _state.context = summary;
  }

  // ═══════════════════════════════════════════════════════════════════════
  // MESSAGE RENDERING
  // ═══════════════════════════════════════════════════════════════════════
  function _getTime() {
    return new Date().toLocaleTimeString("en-US", { hour: "2-digit", minute: "2-digit" });
  }

  function _escapeHtml(text) {
    const div = document.createElement("div");
    div.appendChild(document.createTextNode(text));
    return div.innerHTML;
  }

  /**
   * Convert markdown-lite to HTML (bold, inline code, bullets, line breaks)
   */
  function _formatMarkdown(text) {
    return _escapeHtml(text)
      // Bold
      .replace(/\*\*(.*?)\*\*/g, "<strong style='color:#e2e2f0'>$1</strong>")
      // Italic
      .replace(/\*(.*?)\*/g, "<em style='color:#c0c0d4'>$1</em>")
      // Inline code
      .replace(/`(.*?)`/g, "<code style='background:rgba(110,155,255,0.1);padding:1px 6px;border-radius:4px;font-size:0.82em;color:#6e9bff'>$1</code>")
      // Numbered lists
      .replace(/^(\d+)\.\s(.+)/gm, "<span style='color:#6e9bff;font-weight:600;margin-right:6px'>$1.</span>$2")
      // Bullet lists
      .replace(/^[•\-\*]\s(.+)/gm, "<span style='color:#6e9bff;margin-right:6px'>▸</span>$1")
      // Double newlines → paragraph break
      .replace(/\n\n/g, "<br><br>")
      // Single newlines → line break
      .replace(/\n/g, "<br>");
  }

  function _appendMessage(role, htmlContent, time) {
    if (!_state.messagesEl) return null;
    const isUser = role === "user";
    const div    = document.createElement("div");

    div.className = `msg-row animate-fadeIn${isUser ? " user" : ""}`;
    div.style.cssText = "display:flex;gap:12px;margin-bottom:16px" + (isUser ? ";flex-direction:row-reverse" : "");

    const avatarHtml = isUser
      ? `<div style="width:34px;height:34px;border-radius:12px;background:rgba(200,177,240,0.1);border:1px solid rgba(200,177,240,0.15);display:flex;align-items:center;justify-content:center;font-size:13px;font-weight:700;color:#c8b1f0;flex-shrink:0">${(LWApp?.state?.user?.name?.[0] ?? "U").toUpperCase()}</div>`
      : `<div style="width:34px;height:34px;border-radius:12px;background:rgba(110,155,255,0.1);border:1px solid rgba(110,155,255,0.2);display:flex;align-items:center;justify-content:center;flex-shrink:0;color:#6e9bff"><span class="material-symbols-outlined" style="font-size:16px">smart_toy</span></div>`;

    const bubbleStyle = isUser
      ? "background:rgba(110,155,255,0.1);border:1px solid rgba(110,155,255,0.15);border-radius:18px 4px 18px 18px"
      : "background:rgba(17,17,21,0.8);border:1px solid rgba(37,37,48,0.8);border-radius:4px 18px 18px 18px";

    const timeStyle   = `font-size:0.68rem;color:#8888a0;margin-top:4px;padding:0 ${isUser ? "2px 0 0" : "0 0 2px"};text-align:${isUser ? "right" : "left"}`;

    div.innerHTML = `
      ${avatarHtml}
      <div style="max-width:75%;display:flex;flex-direction:column">
        <div style="padding:13px 17px;${bubbleStyle};font-size:0.875rem;line-height:1.65;color:#e2e2f0">${htmlContent}</div>
        <div style="${timeStyle}">${time || _getTime()}</div>
      </div>`;

    _state.messagesEl.appendChild(div);
    _state.messagesEl.scrollTop = _state.messagesEl.scrollHeight;
    return div;
  }

  function _appendWelcome() {
    _appendMessage("assistant", `
      <div style="color:#6e9bff;font-weight:600;margin-bottom:10px">
        <span class="material-symbols-outlined" style="font-size:14px;vertical-align:-3px">auto_awesome</span>
        Obsidian AI · Powered by Claude
      </div>
      I have real-time access to your financial data. Ask me anything:<br><br>
      <span style="color:#8888a0">
        ▸ Analyze spending patterns<br>
        ▸ Predict future expenses<br>
        ▸ Build a savings plan<br>
        ▸ Review your goals<br>
        ▸ General finance questions
      </span>`, "Now");
  }

  // ─── Typing Indicator ─────────────────────────────────────────────────
  function _showTyping() {
    const div = document.createElement("div");
    div.id = "typing-indicator";
    div.style.cssText = "display:flex;gap:12px;margin-bottom:16px;align-items:flex-start";
    div.innerHTML = `
      <div style="width:34px;height:34px;border-radius:12px;background:rgba(110,155,255,0.1);border:1px solid rgba(110,155,255,0.2);display:flex;align-items:center;justify-content:center;flex-shrink:0;color:#6e9bff">
        <span class="material-symbols-outlined" style="font-size:16px">smart_toy</span>
      </div>
      <div style="padding:14px 18px;background:rgba(17,17,21,0.8);border:1px solid rgba(37,37,48,0.8);border-radius:4px 18px 18px 18px;display:flex;gap:5px;align-items:center">
        <div style="width:7px;height:7px;border-radius:50%;background:#6e9bff;animation:blink 1.2s infinite"></div>
        <div style="width:7px;height:7px;border-radius:50%;background:#6e9bff;animation:blink 1.2s infinite 0.2s"></div>
        <div style="width:7px;height:7px;border-radius:50%;background:#6e9bff;animation:blink 1.2s infinite 0.4s"></div>
      </div>`;

    if (!document.getElementById("blink-style")) {
      const style = document.createElement("style");
      style.id = "blink-style";
      style.textContent = "@keyframes blink{0%,80%,100%{opacity:.2}40%{opacity:1}}";
      document.head.appendChild(style);
    }

    _state.messagesEl?.appendChild(div);
    _state.messagesEl.scrollTop = _state.messagesEl.scrollHeight;
    return div;
  }

  function _removeTyping() {
    document.getElementById("typing-indicator")?.remove();
  }

  // ═══════════════════════════════════════════════════════════════════════
  // SEND MESSAGE
  // ═══════════════════════════════════════════════════════════════════════
  async function send(messageOverride = null) {
    const input = _state.inputEl;
    const msg   = (messageOverride ?? input?.value ?? "").trim();
    if (!msg || _state.isLoading) return;

    if (input) input.value = "";
    if (_state.sendBtn) _state.sendBtn.disabled = true;
    _state.isLoading = true;

    // Hide suggestions once user starts chatting
    const suggestions = document.getElementById("suggestions");
    if (suggestions) suggestions.style.display = "none";

    // Record in history
    _state.messages.push({ role: "user", content: msg, timestamp: new Date() });

    // Render user bubble
    _appendMessage("user", _escapeHtml(msg));

    // Show typing
    const typingEl = _showTyping();

    // Call API (with slight delay for natural feel)
    await new Promise(r => setTimeout(r, CONFIG.typingDelayMs));
    const result = await LW.AIAdvisor.chat(msg, true);
    _removeTyping();

    let replyHtml;
    if (result?.reply) {
      const formatted = _formatMarkdown(result.reply);
      replyHtml = formatted;
      _state.messages.push({ role: "assistant", content: result.reply, timestamp: new Date() });
    } else {
      replyHtml = `<span style="color:var(--error)">⚠️ Could not reach the AI. Check that the backend is running and your <code style="color:#6e9bff">ANTHROPIC_API_KEY</code> is set.</span>`;
    }

    _appendMessage("assistant", replyHtml);

    _state.isLoading = false;
    if (_state.sendBtn) _state.sendBtn.disabled = false;
    input?.focus();
  }

  // ─── Send a preset suggestion ─────────────────────────────────────────
  function sendSuggestion(text) {
    if (_state.inputEl) _state.inputEl.value = text;
    send();
  }

  // ─── Quick action shortcuts ────────────────────────────────────────────
  const QUICK_ACTIONS = {
    "full-analysis": "Please give me a full financial analysis. Cover my income, expense patterns, savings rate, top spending categories, and your top 3 recommendations.",
    "predict":       "Using my historical data, what are your predictions for my spending next month? Which categories will increase or decrease and why?",
    "goals-check":   "Can you review my financial goals and tell me the realistic probability of hitting each one? What specific actions should I take?",
    "budget-plan":   "Based on my current income and spending, suggest an optimized monthly budget using the 50/30/20 rule. Customize it for my actual spending patterns.",
    "save-more":     "I want to save an extra $500 per month. Analyze my spending and tell me exactly which categories I should cut and by how much.",
  };

  function quickAction(key) {
    const prompt = QUICK_ACTIONS[key];
    if (prompt) sendSuggestion(prompt);
  }

  // ═══════════════════════════════════════════════════════════════════════
  // VOICE INPUT (Web Speech API)
  // ═══════════════════════════════════════════════════════════════════════
  let _recognition = null;

  function toggleVoice(micBtnId = "mic-btn") {
    const btn = document.getElementById(micBtnId);

    if (!("webkitSpeechRecognition" in window) && !("SpeechRecognition" in window)) {
      LWApp?.toast("Voice input not supported in your browser", "error");
      return;
    }

    const SR = window.SpeechRecognition || window.webkitSpeechRecognition;

    if (_recognition) {
      _recognition.stop();
      _recognition = null;
      if (btn) { btn.style.color = ""; btn.title = "Start voice input"; }
      return;
    }

    _recognition = new SR();
    _recognition.lang = "en-US";
    _recognition.continuous  = false;
    _recognition.interimResults = false;

    if (btn) { btn.style.color = "var(--error)"; btn.title = "Stop recording"; }
    LWApp?.toast("🎤 Listening...", "info", 10_000);

    _recognition.onresult = e => {
      const transcript = e.results[0][0].transcript;
      if (_state.inputEl) _state.inputEl.value = transcript;
    };

    _recognition.onend = () => {
      _recognition = null;
      if (btn) { btn.style.color = ""; btn.title = "Start voice input"; }
    };

    _recognition.onerror = err => {
      console.warn("Speech recognition error:", err);
      _recognition = null;
      if (btn) btn.style.color = "";
      LWApp?.toast("Voice input failed: " + err.error, "error");
    };

    _recognition.start();
  }

  // ═══════════════════════════════════════════════════════════════════════
  // CLEAR / RESET
  // ═══════════════════════════════════════════════════════════════════════
  function clear() {
    _state.messages = [];
    if (_state.messagesEl) _state.messagesEl.innerHTML = "";
    _appendWelcome();
    const suggestions = document.getElementById("suggestions");
    if (suggestions) suggestions.style.display = "flex";
  }

  // ─── Public API ──────────────────────────────────────────────────────────
  return {
    init,
    send,
    sendSuggestion,
    quickAction,
    toggleVoice,
    clear,
    get isLoading() { return _state.isLoading; },
    get messages()  { return [..._state.messages]; },
    QUICK_ACTIONS,
  };
})();