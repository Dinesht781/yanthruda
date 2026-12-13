import React, { useState, useEffect, useRef } from 'react';
import Header from './components/Header';
import Sidebar from './components/Sidebar';
import MessageItem from './components/MessageItem';
import ToolCallBadge from './components/ToolCallBadge';
import ToolsDrawer from './components/ToolsDrawer';
import SettingsModal from './components/SettingsModal';
import {
  Send,
  Bot,
  Calculator,
  CloudSun,
  FileText,
  Clock,
  Sparkles,
  Key,
  AlertTriangle,
} from 'lucide-react';
import { marked } from 'marked';
import {
  STORAGE_KEYS,
  generateConversationTitle,
  loadStoredConversations,
} from './utils/conversations';

export default function App() {
  const [conversations, setConversations] = useState(() => loadStoredConversations());
  const [activeConversationId, setActiveConversationId] = useState(() => {
    const savedId = localStorage.getItem(STORAGE_KEYS.ACTIVE_ID);
    const loaded = loadStoredConversations();
    if (savedId && loaded.some((c) => c.id === savedId)) {
      return savedId;
    }
    return loaded.length > 0 ? loaded[0].id : null;
  });

  const [input, setInput] = useState('');
  const [isLoading, setIsLoading] = useState(false);
  const [streamingText, setStreamingText] = useState('');
  const [activeToolCalls, setActiveToolCalls] = useState([]);
  const [tools, setTools] = useState([]);
  const [isSidebarOpen, setIsSidebarOpen] = useState(true);
  const [isToolsOpen, setIsToolsOpen] = useState(false);
  const [isSettingsOpen, setIsSettingsOpen] = useState(false);
  const [health, setHealth] = useState(null);
  const [backendError, setBackendError] = useState(null);

  // Settings
  const [apiKey, setApiKey] = useState(localStorage.getItem(STORAGE_KEYS.API_KEY) || '');
  const [selectedModel, setSelectedModel] = useState(
    localStorage.getItem(STORAGE_KEYS.MODEL) || 'gemini-3.7-flash'
  );
  const [temperature, setTemperature] = useState(
    parseFloat(localStorage.getItem(STORAGE_KEYS.TEMP) || '0.7')
  );

  const messagesEndRef = useRef(null);
  const textareaRef = useRef(null);

  const activeConversation = conversations.find((c) => c.id === activeConversationId) || null;
  const currentMessages = activeConversation ? activeConversation.messages : [];
  const isLlmReady = Boolean(apiKey.trim()) || Boolean(health && health.llm_configured);

  useEffect(() => {
    try {
      localStorage.setItem(STORAGE_KEYS.CONVERSATIONS, JSON.stringify(conversations));
    } catch (err) {
      console.error('Failed to persist conversations:', err);
    }
  }, [conversations]);

  useEffect(() => {
    if (activeConversationId) {
      localStorage.setItem(STORAGE_KEYS.ACTIVE_ID, activeConversationId);
    } else {
      localStorage.removeItem(STORAGE_KEYS.ACTIVE_ID);
    }
  }, [activeConversationId]);

  useEffect(() => {
    messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' });
  }, [currentMessages.length, streamingText, activeToolCalls]);

  useEffect(() => {
    fetchHealthAndTools();
  }, []);

  const fetchHealthAndTools = async () => {
    try {
      const [healthRes, toolsRes] = await Promise.all([fetch('/api/health'), fetch('/api/tools')]);
      if (!healthRes.ok) {
        throw new Error(`Health check returned HTTP ${healthRes.status}`);
      }
      const hData = await healthRes.json();
      setHealth(hData);
      setBackendError(null);

      if (toolsRes.ok) {
        const tData = await toolsRes.json();
        setTools(tData);
      }
    } catch (err) {
      console.error('Failed to connect to backend:', err);
      setBackendError(err.message || 'Cannot reach backend server on port 8000.');
    }
  };

  const handleSaveSettings = (newKey, newModel, newTemp) => {
    const trimmedKey = (newKey || '').trim();
    setApiKey(trimmedKey);
    setSelectedModel(newModel);
    setTemperature(newTemp);
    localStorage.setItem(STORAGE_KEYS.API_KEY, trimmedKey);
    localStorage.setItem(STORAGE_KEYS.MODEL, newModel);
    localStorage.setItem(STORAGE_KEYS.TEMP, newTemp.toString());
    setIsSettingsOpen(false);
  };

  const handleNewChat = () => {
    if (isLoading) return;
    setActiveConversationId(null);
    setInput('');
    setStreamingText('');
    setActiveToolCalls([]);
    textareaRef.current?.focus();
  };

  const handleSelectConversation = (convId) => {
    if (isLoading) return;
    setActiveConversationId(convId);
    setStreamingText('');
    setActiveToolCalls([]);
  };

  const handleDeleteConversation = (e, convId) => {
    e.stopPropagation();
    if (isLoading && convId === activeConversationId) return;
    setConversations((prev) => {
      const remaining = prev.filter((c) => c.id !== convId);
      if (activeConversationId === convId) {
        setActiveConversationId(remaining.length > 0 ? remaining[0].id : null);
      }
      return remaining;
    });
  };

  const appendMessageToConversation = (convId, msgObj, initialTitleIfNew = null) => {
    const nowIso = new Date().toISOString();
    setConversations((prev) => {
      const exists = prev.some((c) => c.id === convId);
      if (!exists) {
        const newConv = {
          id: convId,
          title: initialTitleIfNew || 'New Conversation',
          createdAt: nowIso,
          updatedAt: nowIso,
          messages: [msgObj],
        };
        return [newConv, ...prev];
      }
      const updated = prev.map((c) => {
        if (c.id !== convId) return c;
        return {
          ...c,
          updatedAt: nowIso,
          messages: [...c.messages, msgObj],
        };
      });
      const target = updated.find((c) => c.id === convId);
      const others = updated.filter((c) => c.id !== convId);
      return target ? [target, ...others] : updated;
    });
  };

  const handleSendMessage = async (e, overridePrompt = null) => {
    if (e) e.preventDefault();
    const query = (overridePrompt !== null ? overridePrompt : input).trim();
    if (!query || isLoading) return;

    const nowIso = new Date().toISOString();
    const targetConvId = activeConversationId || `conv_${Date.now()}`;
    const isNewConv = !activeConversationId;
    const priorMessages = activeConversation ? activeConversation.messages : [];

    const userMsg = {
      id: `msg_${Date.now()}`,
      role: 'user',
      content: query,
      timestamp: nowIso,
    };

    if (isNewConv) {
      setActiveConversationId(targetConvId);
    }

    appendMessageToConversation(
      targetConvId,
      userMsg,
      isNewConv ? generateConversationTitle(query) : null
    );

    setInput('');
    setIsLoading(true);
    setStreamingText('');
    setActiveToolCalls([]);

    const payload = {
      message: query,
      history: priorMessages
        .filter((m) => !m.is_error)
        .map((m) => ({ role: m.role, content: m.content })),
      model: selectedModel,
      temperature: temperature,
      api_key: apiKey.trim() || null,
      stream: true,
    };

    try {
      const response = await fetch('/api/chat/stream', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(payload),
      });

      if (!response.ok) {
        let detail = `Server returned HTTP ${response.status}`;
        try {
          const errJson = await response.json();
          if (errJson.detail) detail = errJson.detail;
        } catch {}
        throw new Error(detail);
      }

      const reader = response.body.getReader();
      const decoder = new TextDecoder();
      let accumulatedText = '';
      let accumulatedTools = [];
      let doneMeta = {};
      let buffer = '';

      while (true) {
        const { value, done } = await reader.read();
        if (done) break;

        buffer += decoder.decode(value, { stream: true });
        const lines = buffer.split('\n');
        buffer = lines.pop() || '';

        for (const line of lines) {
          if (line.startsWith('data: ')) {
            const jsonStr = line.slice(6).trim();
            if (!jsonStr) continue;
            try {
              const event = JSON.parse(jsonStr);
              if (event.type === 'tool_call') {
                accumulatedTools.push(event.tool);
                setActiveToolCalls([...accumulatedTools]);
              } else if (event.type === 'text_delta') {
                accumulatedText += event.delta;
                setStreamingText(accumulatedText);
              } else if (event.type === 'done') {
                doneMeta = event;
              }
            } catch (err) {
              console.error('SSE parse error', err);
            }
          }
        }
      }

      appendMessageToConversation(targetConvId, {
        id: `msg_${Date.now() + 1}`,
        role: 'assistant',
        content: accumulatedText || 'No response was returned by the backend.',
        tool_calls: accumulatedTools,
        execution_time_ms: doneMeta.execution_time_ms,
        model: doneMeta.model,
        is_error: Boolean(doneMeta.is_error),
        timestamp: new Date().toISOString(),
      });
      setBackendError(null);
    } catch (err) {
      const guidanceMessage =
        `### Unable to Reach Yanthruda Backend\n\n` +
        `Your message could not be processed because the frontend failed to communicate with the FastAPI server.\n\n` +
        `**What to do:**\n` +
        `1. Make sure the backend server is running (\`python run.py\` in \`C:\\projects\\yanthruda\`).\n` +
        `2. Verify \`http://localhost:8000/api/health\` responds in your browser.\n` +
        `3. Check the backend terminal for any errors or port conflicts on port \`8000\`.\n\n` +
        `**Error details:** \`${err.message}\``;

      appendMessageToConversation(targetConvId, {
        id: `msg_${Date.now() + 1}`,
        role: 'assistant',
        content: guidanceMessage,
        tool_calls: [],
        is_error: true,
        timestamp: new Date().toISOString(),
      });
      setBackendError(err.message);
    } finally {
      setIsLoading(false);
      setStreamingText('');
      setActiveToolCalls([]);
    }
  };

  const starterPrompts = [
    {
      icon: Calculator,
      iconColor: 'text-emerald-400',
      title: 'Math Calculation',
      subtitle: 'Evaluate expressions via FastMCP',
      prompt: 'Calculate (450 * 12) + sqrt(1024) / 2',
    },
    {
      icon: CloudSun,
      iconColor: 'text-amber-400',
      title: 'Weather Forecast',
      subtitle: 'Check live conditions & 3-day outlook',
      prompt: 'What is the weather forecast for Bengaluru and Tokyo?',
    },
    {
      icon: FileText,
      iconColor: 'text-indigo-400',
      title: 'Save a Note',
      subtitle: 'Persist notes in local MCP storage',
      prompt: "Save a note titled 'MCP Ideas' with content 'Build agentic workflows with FastMCP'",
    },
    {
      icon: Clock,
      iconColor: 'text-teal-400',
      title: 'System Time',
      subtitle: 'Query exact host date & timestamp',
      prompt: 'What is the current exact system time and day?',
    },
  ];

  return (
    <div className="flex h-screen overflow-hidden bg-[#070b14] text-slate-100">
      <Sidebar
        isOpen={isSidebarOpen}
        onClose={() => setIsSidebarOpen(false)}
        conversations={conversations}
        activeConversationId={activeConversationId}
        onNewChat={handleNewChat}
        onSelectConversation={handleSelectConversation}
        onDeleteConversation={handleDeleteConversation}
        isLoading={isLoading}
        isLlmReady={isLlmReady}
        selectedModel={selectedModel}
        onOpenSettings={() => setIsSettingsOpen(true)}
      />

      <div className="flex-1 flex flex-col min-w-0 overflow-hidden">
        <Header
          title={activeConversation ? activeConversation.title : 'New Chat'}
          subtitle={
            activeConversation
              ? `${currentMessages.length} message${currentMessages.length === 1 ? '' : 's'} • Saved locally`
              : 'Ask anything or run a connected MCP tool'
          }
          isSidebarOpen={isSidebarOpen}
          onToggleSidebar={() => setIsSidebarOpen(!isSidebarOpen)}
          toolsCount={tools.length}
          onToggleTools={() => setIsToolsOpen(!isToolsOpen)}
          isToolsOpen={isToolsOpen}
          onOpenSettings={() => setIsSettingsOpen(true)}
        />

        {backendError ? (
          <div className="bg-red-950/40 border-b border-red-500/30 px-4 md:px-6 py-2.5 flex items-center justify-between gap-3 text-xs">
            <div className="flex items-center space-x-2 text-red-200">
              <AlertTriangle className="w-4 h-4 text-red-400 shrink-0" />
              <span>
                <strong>Backend disconnected:</strong> {backendError} Make sure{' '}
                <code className="bg-red-900/50 px-1.5 py-0.5 rounded">python run.py</code> is running.
              </span>
            </div>
            <button
              onClick={fetchHealthAndTools}
              className="px-2.5 py-1 rounded-lg bg-red-500/20 hover:bg-red-500/30 text-red-200 font-medium shrink-0 transition"
            >
              Retry
            </button>
          </div>
        ) : health && !isLlmReady ? (
          <div className="bg-amber-950/35 border-b border-amber-500/30 px-4 md:px-6 py-2.5 flex items-center justify-between gap-3 text-xs">
            <div className="flex items-center space-x-2 text-amber-200">
              <Key className="w-4 h-4 text-amber-400 shrink-0" />
              <span>
                <strong>Gemini API key not configured.</strong> Add your key in <strong>Settings</strong> or{' '}
                <code className="bg-amber-900/50 px-1.5 py-0.5 rounded">backend/.env</code> to ask general questions.
              </span>
            </div>
            <button
              onClick={() => setIsSettingsOpen(true)}
              className="px-3 py-1 rounded-lg bg-amber-500 hover:bg-amber-400 text-slate-950 font-semibold shrink-0 transition"
            >
              Configure Key
            </button>
          </div>
        ) : null}

        <div className="flex-1 flex overflow-hidden relative">
          <main className="flex-1 flex flex-col overflow-hidden">
            <div className="flex-1 overflow-y-auto px-4 md:px-8 py-6">
              <div className="max-w-4xl mx-auto space-y-6">
                {currentMessages.length === 0 ? (
                  <div className="py-10 md:py-16 flex flex-col items-center text-center">
                    <div className="w-16 h-16 rounded-2xl bg-gradient-to-tr from-emerald-500 to-teal-400 flex items-center justify-center shadow-2xl shadow-emerald-500/20 mb-5">
                      <Sparkles className="w-8 h-8 text-slate-950" />
                    </div>
                    <h2 className="text-2xl font-bold text-white tracking-tight">How can I help you today?</h2>
                    <p className="text-sm text-slate-400 max-w-lg mt-2 leading-relaxed">
                      Yanthruda connects Gemini reasoning with live{' '}
                      <strong>Model Context Protocol (MCP)</strong> tools for calculations, weather, web content,
                      notes, and system time.
                    </p>

                    <div className="grid grid-cols-1 sm:grid-cols-2 gap-3 w-full max-w-2xl mt-8 text-left">
                      {starterPrompts.map((item) => {
                        const Icon = item.icon;
                        return (
                          <button
                            key={item.title}
                            onClick={(e) => handleSendMessage(e, item.prompt)}
                            className="p-4 rounded-2xl bg-[#0d1424] hover:bg-[#131c31] border border-slate-800 hover:border-emerald-500/40 transition group shadow-sm"
                          >
                            <div className="flex items-center space-x-2.5">
                              <Icon className={`w-4 h-4 ${item.iconColor}`} />
                              <span className="text-xs font-semibold text-white group-hover:text-emerald-300 transition">
                                {item.title}
                              </span>
                            </div>
                            <p className="text-[11px] text-slate-400 mt-1.5">{item.subtitle}</p>
                          </button>
                        );
                      })}
                    </div>
                  </div>
                ) : (
                  currentMessages.map((msg) => (
                    <MessageItem
                      key={msg.id}
                      message={msg}
                      onOpenSettings={() => setIsSettingsOpen(true)}
                    />
                  ))
                )}

                {isLoading && (
                  <div className="flex items-start space-x-3.5">
                    <div className="w-8 h-8 rounded-xl bg-gradient-to-tr from-emerald-600 to-teal-500 flex items-center justify-center text-white text-sm font-bold shadow-md shrink-0 mt-1">
                      <Bot className="w-4 h-4" />
                    </div>
                    <div className="flex-1 space-y-3 min-w-0">
                      {activeToolCalls.map((tc, idx) => (
                        <ToolCallBadge key={idx} toolCall={tc} />
                      ))}
                      {streamingText ? (
                        <div
                          className="markdown-content p-4 rounded-2xl rounded-tl-sm bg-[#0d1424] border border-slate-800 text-slate-100 text-sm shadow-sm"
                          dangerouslySetInnerHTML={{ __html: marked.parse(streamingText) }}
                        />
                      ) : (
                        <div className="flex items-center space-x-2.5 text-xs text-slate-400 bg-[#0d1424] border border-slate-800 rounded-2xl px-4 py-3 w-max">
                          <div className="w-2 h-2 rounded-full bg-emerald-400 animate-ping"></div>
                          <span>Thinking & coordinating MCP tools...</span>
                        </div>
                      )}
                    </div>
                  </div>
                )}
                <div ref={messagesEndRef} />
              </div>
            </div>

            <div className="px-4 md:px-8 py-4 border-t border-slate-800/80 bg-[#0d1424]/75 backdrop-blur shrink-0">
              <div className="max-w-4xl mx-auto">
                <form
                  onSubmit={handleSendMessage}
                  className="relative flex items-end bg-[#070b14] border border-slate-700/80 focus-within:border-emerald-500 focus-within:ring-1 focus-within:ring-emerald-500 rounded-2xl p-2 transition shadow-inner"
                >
                  <textarea
                    ref={textareaRef}
                    value={input}
                    onChange={(e) => setInput(e.target.value)}
                    onKeyDown={(e) => {
                      if (e.key === 'Enter' && !e.shiftKey) {
                        e.preventDefault();
                        handleSendMessage();
                      }
                    }}
                    placeholder="Ask anything or request an MCP tool action... (Enter to send, Shift+Enter for new line)"
                    rows={1}
                    disabled={isLoading}
                    className="flex-1 bg-transparent px-3 py-2 text-sm text-slate-100 placeholder-slate-500 resize-none outline-none max-h-36 disabled:opacity-50"
                  />
                  <button
                    type="submit"
                    disabled={isLoading || !input.trim()}
                    className="ml-2 px-4 py-2 rounded-xl bg-emerald-600 hover:bg-emerald-500 disabled:opacity-40 text-white font-semibold text-xs flex items-center space-x-1.5 shadow-md transition shrink-0"
                  >
                    <span>Send</span>
                    <Send className="w-3.5 h-3.5" />
                  </button>
                </form>
                <div className="flex items-center justify-between mt-2 text-[11px] text-slate-500 px-1">
                  <span>
                    Model: <strong className="text-slate-300">{selectedModel}</strong>
                  </span>
                  <span>
                    MCP Server: <span className="text-emerald-400 font-mono">yanthruda-tools-server</span>
                  </span>
                </div>
              </div>
            </div>
          </main>

          {isToolsOpen && <ToolsDrawer tools={tools} onClose={() => setIsToolsOpen(false)} />}
        </div>
      </div>

      {isSettingsOpen && (
        <SettingsModal
          currentKey={apiKey}
          currentModel={selectedModel}
          currentTemp={temperature}
          serverHasKey={Boolean(health && health.llm_configured)}
          onSave={handleSaveSettings}
          onClose={() => setIsSettingsOpen(false)}
        />
      )}
    </div>
  );
}
