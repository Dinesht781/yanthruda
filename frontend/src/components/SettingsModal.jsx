import React, { useState } from 'react';
import { X, Key, Cpu, Sliders, Check } from 'lucide-react';

export default function SettingsModal({ currentKey, currentModel, currentTemp, serverHasKey, onSave, onClose }) {
  const [key, setKey] = useState(currentKey);
  const [model, setModel] = useState(currentModel);
  const [temp, setTemp] = useState(currentTemp);

  return (
    <div className="fixed inset-0 z-50 bg-black/75 backdrop-blur-sm flex items-center justify-center p-4">
      <div className="bg-[#0d1424] border border-slate-800 rounded-2xl w-full max-w-md p-6 space-y-5 shadow-2xl">
        <div className="flex items-center justify-between border-b border-slate-800 pb-3">
          <h2 className="text-base font-bold text-white flex items-center space-x-2">
            <Sliders className="w-4 h-4 text-emerald-400" />
            <span>LLM & Agent Configuration</span>
          </h2>
          <button
            onClick={onClose}
            className="text-slate-400 hover:text-white p-1 rounded-lg hover:bg-slate-800 transition"
          >
            <X className="w-4 h-4" />
          </button>
        </div>

        <div className="space-y-4 text-xs">
          <div
            className={`px-3 py-2 rounded-xl border text-[11px] ${
              serverHasKey
                ? 'bg-emerald-950/30 border-emerald-500/30 text-emerald-300'
                : 'bg-amber-950/30 border-amber-500/30 text-amber-200'
            }`}
          >
            {serverHasKey
              ? 'Server backend/.env has a GEMINI_API_KEY configured.'
              : 'No GEMINI_API_KEY detected in backend/.env. Paste a key below or add it to backend/.env.'}
          </div>

          <div>
            <label className="block text-slate-300 font-medium mb-1.5 flex items-center space-x-1.5">
              <Key className="w-3.5 h-3.5 text-slate-400" />
              <span>Gemini API Key (Optional Override)</span>
            </label>
            <input
              type="password"
              value={key}
              onChange={(e) => setKey(e.target.value)}
              placeholder="AIzaSy... (Uses backend .env if empty)"
              className="w-full bg-[#070b14] border border-slate-700 rounded-xl px-3 py-2.5 text-slate-100 placeholder-slate-500 outline-none focus:border-emerald-500 transition"
            />
            <p className="text-[11px] text-slate-500 mt-1">Get your API key from Google AI Studio.</p>
          </div>

          <div>
            <label className="block text-slate-300 font-medium mb-1.5 flex items-center space-x-1.5">
              <Cpu className="w-3.5 h-3.5 text-slate-400" />
              <span>Gemini Model</span>
            </label>
            <select
              value={model}
              onChange={(e) => setModel(e.target.value)}
              className="w-full bg-[#070b14] border border-slate-700 rounded-xl px-3 py-2.5 text-slate-100 outline-none focus:border-emerald-500 transition"
            >
              <option value="gemini-3.7-flash">gemini-3.7-flash (Recommended)</option>
              <option value="gemini-3.5-flash-lite">gemini-3.5-flash-lite (Fast & Lightweight)</option>
              <option value="gemini-3.1-pro-preview">gemini-3.1-pro-preview (Deep Reasoning)</option>
            </select>
          </div>

          <div>
            <div className="flex justify-between items-center mb-1.5">
              <label className="text-slate-300 font-medium">Temperature</label>
              <span className="text-emerald-400 font-mono font-semibold">{temp}</span>
            </div>
            <input
              type="range"
              min="0.0"
              max="1.5"
              step="0.1"
              value={temp}
              onChange={(e) => setTemp(parseFloat(e.target.value))}
              className="w-full accent-emerald-500 cursor-pointer"
            />
          </div>
        </div>

        <div className="flex justify-end space-x-3 pt-3 border-t border-slate-800">
          <button
            onClick={onClose}
            className="px-4 py-2 rounded-xl bg-slate-800 hover:bg-slate-700 text-slate-300 text-xs font-medium transition"
          >
            Cancel
          </button>
          <button
            onClick={() => onSave(key, model, temp)}
            className="px-4 py-2 rounded-xl bg-emerald-600 hover:bg-emerald-500 text-white text-xs font-medium shadow-lg shadow-emerald-600/20 flex items-center space-x-1.5 transition"
          >
            <Check className="w-3.5 h-3.5" />
            <span>Save Settings</span>
          </button>
        </div>
      </div>
    </div>
  );
}
