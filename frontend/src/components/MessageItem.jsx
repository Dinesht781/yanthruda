import React from 'react';
import { marked } from 'marked';
import ToolCallBadge from './ToolCallBadge';
import { Bot, User, Clock, AlertTriangle } from 'lucide-react';

export default function MessageItem({ message, onOpenSettings }) {
  const isUser = message.role === 'user';
  const isError = Boolean(message.is_error);

  return (
    <div className={`flex items-start space-x-3.5 ${isUser ? 'flex-row-reverse space-x-reverse' : ''}`}>
      <div
        className={`w-8 h-8 rounded-xl flex items-center justify-center text-sm font-bold shadow-md shrink-0 mt-1 ${
          isUser
            ? 'bg-indigo-600 text-white'
            : isError
              ? 'bg-amber-500/20 border border-amber-500/40 text-amber-300'
              : 'bg-gradient-to-tr from-emerald-600 to-teal-500 text-white'
        }`}
      >
        {isUser ? (
          <User className="w-4 h-4" />
        ) : isError ? (
          <AlertTriangle className="w-4 h-4" />
        ) : (
          <Bot className="w-4 h-4" />
        )}
      </div>

      <div className="max-w-[85%] md:max-w-[78%] space-y-2 min-w-0">
        {message.tool_calls && message.tool_calls.length > 0 && (
          <div className="space-y-1.5">
            {message.tool_calls.map((tc, idx) => (
              <ToolCallBadge key={idx} toolCall={tc} />
            ))}
          </div>
        )}

        <div
          className={`p-4 rounded-2xl shadow-sm text-sm ${
            isUser
              ? 'bg-indigo-600/90 text-white rounded-tr-sm whitespace-pre-wrap'
              : isError
                ? 'bg-amber-950/25 border border-amber-500/40 text-slate-100 rounded-tl-sm markdown-content'
                : 'bg-[#0d1424] border border-slate-800 text-slate-100 rounded-tl-sm markdown-content'
          }`}
        >
          {!isUser ? (
            <div dangerouslySetInnerHTML={{ __html: marked.parse(message.content || '') }} />
          ) : (
            message.content
          )}

          {isError && (
            <div className="mt-3 pt-3 border-t border-amber-500/20 flex flex-wrap gap-2">
              <button
                onClick={onOpenSettings}
                className="px-3 py-1.5 rounded-lg bg-amber-500 hover:bg-amber-400 text-slate-950 text-xs font-semibold transition"
              >
                Open Settings
              </button>
            </div>
          )}
        </div>

        {message.execution_time_ms && (
          <div className="text-[10px] text-slate-500 flex items-center space-x-2 px-1">
            <span className="flex items-center space-x-1">
              <Clock className="w-3 h-3 text-slate-600" />
              <span>{message.execution_time_ms}ms</span>
            </span>
            {message.model && <span>• {message.model}</span>}
          </div>
        )}
      </div>
    </div>
  );
}
