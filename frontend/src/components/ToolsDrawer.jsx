import React from 'react';
import { X, Wrench, Sparkles, Terminal } from 'lucide-react';

export default function ToolsDrawer({ tools, onClose }) {
  return (
    <aside className="w-80 border-l border-slate-800 bg-slate-900 flex flex-col shrink-0 animate-in slide-in-from-right duration-200">
      <div className="p-4 border-b border-slate-800 flex items-center justify-between">
        <div className="flex items-center space-x-2">
          <Wrench className="w-4 h-4 text-emerald-400" />
          <span className="text-sm font-bold text-white">Registered MCP Tools</span>
          <span className="text-[10px] bg-emerald-500/20 text-emerald-300 font-mono px-2 py-0.5 rounded-full border border-emerald-500/30">
            {tools.length}
          </span>
        </div>
        <button onClick={onClose} className="text-slate-400 hover:text-white p-1 rounded-lg hover:bg-slate-800 transition">
          <X className="w-4 h-4" />
        </button>
      </div>

      <div className="flex-1 overflow-y-auto p-4 space-y-4">
        {tools.map((t) => (
          <div key={t.name} className="p-3.5 rounded-xl bg-slate-950 border border-slate-800 space-y-2 hover:border-slate-700 transition group">
            <div className="flex items-center justify-between">
              <span className="font-mono text-xs font-semibold text-emerald-400 group-hover:text-emerald-300 flex items-center space-x-1.5">
                <Terminal className="w-3 h-3 text-slate-500" />
                <span>{t.name}</span>
              </span>
            </div>
            <p className="text-xs text-slate-400 leading-relaxed">{t.description}</p>
          </div>
        ))}
      </div>
    </aside>
  );
}

