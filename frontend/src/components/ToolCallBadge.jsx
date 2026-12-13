import React, { useState } from 'react';
import { Wrench, ChevronDown, ChevronUp, CheckCircle2, AlertCircle, Clock } from 'lucide-react';

export default function ToolCallBadge({ toolCall }) {
  const [isExpanded, setIsExpanded] = useState(false);
  const isSuccess = toolCall.status === 'completed';

  return (
    <div className="rounded-xl bg-slate-950 border border-emerald-500/30 overflow-hidden text-xs my-2">
      <button
        onClick={() => setIsExpanded(!isExpanded)}
        className="w-full px-3 py-2 bg-emerald-950/30 hover:bg-emerald-950/50 flex items-center justify-between text-left transition"
      >
        <div className="flex items-center space-x-2">
          <Wrench className="w-3.5 h-3.5 text-emerald-400" />
          <span className="text-emerald-400 font-medium">MCP Tool:</span>
          <span className="font-mono font-semibold text-slate-200">{toolCall.name}</span>
          <span className="px-1.5 py-0.2 rounded bg-emerald-500/20 text-emerald-300 text-[10px] font-bold uppercase tracking-wider">
            {toolCall.status}
          </span>
        </div>
        <div className="flex items-center space-x-2 text-slate-400">
          {toolCall.duration_ms && (
            <span className="flex items-center space-x-1 text-[11px]">
              <Clock className="w-3 h-3 text-slate-500" />
              <span>{toolCall.duration_ms}ms</span>
            </span>
          )}
          {isExpanded ? <ChevronUp className="w-3.5 h-3.5" /> : <ChevronDown className="w-3.5 h-3.5" />}
        </div>
      </button>

      {isExpanded && (
        <div className="p-3 bg-slate-950/90 space-y-2 border-t border-slate-800 font-mono text-[11px]">
          <div>
            <span className="text-slate-400 block mb-1">Arguments:</span>
            <pre className="bg-slate-900 p-2.5 rounded-lg text-emerald-300 overflow-x-auto border border-slate-800">
              {JSON.stringify(toolCall.arguments, null, 2)}
            </pre>
          </div>
          {toolCall.result && (
            <div>
              <span className="text-slate-400 block mb-1">MCP Response Output:</span>
              <pre className="bg-slate-900 p-2.5 rounded-lg text-slate-300 overflow-x-auto max-h-48 border border-slate-800">
                {toolCall.result}
              </pre>
            </div>
          )}
        </div>
      )}
    </div>
  );
}

