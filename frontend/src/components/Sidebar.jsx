import React from 'react';
import { Plus, Trash2, Sparkles, Settings, X } from 'lucide-react';
import { formatRelativeTime } from '../utils/conversations';

export default function Sidebar({
  isOpen,
  onClose,
  conversations,
  activeConversationId,
  onNewChat,
  onSelectConversation,
  onDeleteConversation,
  isLoading,
  isLlmReady,
  selectedModel,
  onOpenSettings,
}) {
  return (
    <aside
      className={`${
        isOpen ? 'w-72 translate-x-0' : 'w-0 -translate-x-full overflow-hidden border-r-0'
      } transition-all duration-200 bg-[#0d1424] border-r border-slate-800/80 flex flex-col shrink-0 z-20`}
    >
      {/* Brand Header */}
      <div className="h-16 px-4 flex items-center justify-between border-b border-slate-800/80 shrink-0">
        <div className="flex items-center space-x-2.5">
          <div className="w-8 h-8 rounded-xl bg-gradient-to-tr from-emerald-500 to-teal-400 flex items-center justify-center shadow-lg shadow-emerald-500/20">
            <Sparkles className="w-4 h-4 text-slate-950" />
          </div>
          <div>
            <span className="font-bold text-sm tracking-tight text-white block leading-tight">Yanthruda</span>
            <span className="text-[10px] text-emerald-400 font-medium tracking-wide uppercase">MCP AI Workspace</span>
          </div>
        </div>
        <button
          onClick={onClose}
          className="p-1.5 rounded-lg text-slate-400 hover:text-white hover:bg-slate-800 transition lg:hidden"
          title="Close sidebar"
        >
          <X className="w-4 h-4" />
        </button>
      </div>

      {/* New Chat Button */}
      <div className="p-3 shrink-0">
        <button
          onClick={onNewChat}
          disabled={isLoading}
          className="w-full flex items-center justify-center space-x-2 px-4 py-2.5 rounded-xl bg-emerald-600 hover:bg-emerald-500 disabled:opacity-50 text-white text-xs font-semibold shadow-lg shadow-emerald-600/20 transition"
        >
          <Plus className="w-4 h-4" />
          <span>New Chat</span>
        </button>
      </div>

      {/* My Conversations Section */}
      <div className="px-3 pb-2 flex items-center justify-between shrink-0">
        <span className="text-[11px] font-semibold uppercase tracking-wider text-slate-400 px-1">
          My Conversations
        </span>
        <span className="text-[10px] font-mono text-slate-500 px-1.5 py-0.5 rounded bg-slate-800/70">
          {conversations.length}
        </span>
      </div>

      <div className="flex-1 overflow-y-auto px-2.5 pb-3 space-y-1">
        {conversations.length === 0 ? (
          <div className="px-3 py-6 text-center rounded-xl border border-dashed border-slate-800/90 bg-[#070b14]/40">
            <p className="text-xs text-slate-400 font-medium">No past conversations yet</p>
            <p className="text-[11px] text-slate-500 mt-1">Start chatting to see your history here.</p>
          </div>
        ) : (
          conversations.map((conv) => {
            const isActive = conv.id === activeConversationId;
            const msgCount = conv.messages ? conv.messages.length : 0;
            return (
              <div
                key={conv.id}
                onClick={() => onSelectConversation(conv.id)}
                className={`group flex items-center justify-between px-3 py-2.5 rounded-xl cursor-pointer transition border ${
                  isActive
                    ? 'bg-slate-800/90 border-emerald-500/40 text-white shadow-sm'
                    : 'border-transparent hover:bg-slate-800/50 text-slate-300 hover:text-white'
                }`}
              >
                <div className="min-w-0 flex-1 pr-2">
                  <p className="text-xs font-medium truncate" title={conv.title}>
                    {conv.title}
                  </p>
                  <div className="flex items-center space-x-1.5 mt-0.5 text-[10px] text-slate-500">
                    <span>{formatRelativeTime(conv.updatedAt || conv.createdAt)}</span>
                    <span>•</span>
                    <span>
                      {msgCount} msg{msgCount === 1 ? '' : 's'}
                    </span>
                  </div>
                </div>
                <button
                  onClick={(e) => onDeleteConversation(e, conv.id)}
                  title="Delete conversation"
                  className={`p-1.5 rounded-lg text-slate-500 hover:text-red-400 hover:bg-red-500/10 transition shrink-0 ${
                    isActive ? 'opacity-100' : 'opacity-0 group-hover:opacity-100'
                  }`}
                >
                  <Trash2 className="w-3.5 h-3.5" />
                </button>
              </div>
            );
          })
        )}
      </div>

      {/* Footer Connection Status */}
      <div className="p-3 border-t border-slate-800/80 bg-[#070b14]/50 shrink-0">
        <button
          onClick={onOpenSettings}
          className="w-full flex items-center justify-between px-3 py-2 rounded-xl bg-slate-900 hover:bg-slate-800 border border-slate-800 transition text-left"
        >
          <div className="flex items-center space-x-2 min-w-0">
            <span
              className={`w-2 h-2 rounded-full shrink-0 ${
                isLlmReady ? 'bg-emerald-400' : 'bg-amber-400 animate-pulse'
              }`}
            ></span>
            <div className="min-w-0">
              <p className="text-[11px] font-medium text-slate-200 truncate">
                {isLlmReady ? 'Gemini LLM Ready' : 'API Key Needed'}
              </p>
              <p className="text-[10px] text-slate-500 truncate">{selectedModel}</p>
            </div>
          </div>
          <Settings className="w-3.5 h-3.5 text-slate-400 shrink-0" />
        </button>
      </div>
    </aside>
  );
}
