import React from 'react';
import { Wrench, Settings, Menu } from 'lucide-react';

export default function Header({
  title,
  subtitle,
  isSidebarOpen,
  onToggleSidebar,
  toolsCount,
  onToggleTools,
  isToolsOpen,
  onOpenSettings,
}) {
  return (
    <header className="h-16 border-b border-slate-800/80 bg-[#0d1424]/75 backdrop-blur px-4 md:px-6 flex items-center justify-between shrink-0">
      <div className="flex items-center space-x-3 min-w-0">
        <button
          onClick={onToggleSidebar}
          className="p-2 rounded-xl bg-slate-800/80 hover:bg-slate-700 text-slate-300 border border-slate-700/70 transition shrink-0"
          title={isSidebarOpen ? 'Hide sidebar' : 'Show sidebar'}
        >
          <Menu className="w-4 h-4" />
        </button>
        <div className="min-w-0">
          <h1 className="font-semibold text-sm md:text-base text-white truncate">{title}</h1>
          <p className="text-[11px] text-slate-400 truncate">{subtitle}</p>
        </div>
      </div>

      <div className="flex items-center space-x-2 shrink-0">
        <button
          onClick={onToggleTools}
          className={`flex items-center space-x-1.5 px-3 py-1.5 rounded-xl text-xs font-medium transition border ${
            isToolsOpen
              ? 'bg-emerald-600/20 border-emerald-500/40 text-emerald-300'
              : 'bg-slate-800/80 hover:bg-slate-700 text-slate-300 border-slate-700/70'
          }`}
          title="Toggle MCP Tools Panel"
        >
          <Wrench className="w-3.5 h-3.5 text-emerald-400" />
          <span>Tools ({toolsCount})</span>
        </button>

        <button
          onClick={onOpenSettings}
          className="px-3 py-1.5 rounded-xl bg-slate-800/80 hover:bg-slate-700 text-slate-300 text-xs font-medium transition border border-slate-700/70 flex items-center space-x-1.5"
          title="Configure API & Model Settings"
        >
          <Settings className="w-3.5 h-3.5" />
          <span className="hidden sm:inline">Settings</span>
        </button>
      </div>
    </header>
  );
}
