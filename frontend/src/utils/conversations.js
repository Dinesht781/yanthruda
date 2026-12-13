export const STORAGE_KEYS = {
  CONVERSATIONS: 'yanthruda_conversations_v1',
  ACTIVE_ID: 'yanthruda_active_conversation_v1',
  API_KEY: 'yanthruda_api_key',
  MODEL: 'yanthruda_model',
  TEMP: 'yanthruda_temp',
};

export function generateConversationTitle(rawText) {
  if (!rawText || typeof rawText !== 'string') return 'Untitled Chat';
  let cleaned = rawText.replace(/\s+/g, ' ').trim();

  const fillerPattern = /^(?:hi|hello|hey|please|can you|could you|would you|will you|help me(?:\s+to)?|i want to|i need to)\b[,:\s]+/i;
  for (let i = 0; i < 2; i++) {
    const next = cleaned.replace(fillerPattern, '').trim();
    if (next && next.length >= 6) {
      cleaned = next;
    } else {
      break;
    }
  }

  const noteTitleMatch = cleaned.match(
    /(?:save|create|add|take)\s+(?:a\s+)?note\s+(?:titled|about)\s+['"]?([^'"]+?)['"]?(?:\s+(?:with|content)\b|$)/i
  );
  if (noteTitleMatch && noteTitleMatch[1]) {
    cleaned = `Note: ${noteTitleMatch[1].trim()}`;
  }

  cleaned = cleaned.replace(/[?!.]+$/, '').trim();
  if (!cleaned) cleaned = rawText.replace(/\s+/g, ' ').trim();

  const maxLen = 46;
  if (cleaned.length > maxLen) {
    const sliced = cleaned.slice(0, maxLen);
    const lastSpace = sliced.lastIndexOf(' ');
    cleaned = (lastSpace > 20 ? sliced.slice(0, lastSpace) : sliced).trim() + '…';
  }

  return cleaned.charAt(0).toUpperCase() + cleaned.slice(1);
}

export function formatRelativeTime(isoString) {
  if (!isoString) return '';
  const date = new Date(isoString);
  if (Number.isNaN(date.getTime())) return '';
  const diffMs = Date.now() - date.getTime();
  const diffMin = Math.floor(diffMs / 60000);
  if (diffMin < 1) return 'Just now';
  if (diffMin < 60) return `${diffMin}m ago`;
  const diffHr = Math.floor(diffMin / 60);
  if (diffHr < 24) return `${diffHr}h ago`;
  const diffDays = Math.floor(diffHr / 24);
  if (diffDays === 1) return 'Yesterday';
  if (diffDays < 7) return `${diffDays}d ago`;
  return date.toLocaleDateString(undefined, { month: 'short', day: 'numeric' });
}

export function loadStoredConversations() {
  try {
    const raw = localStorage.getItem(STORAGE_KEYS.CONVERSATIONS);
    if (!raw) return [];
    const parsed = JSON.parse(raw);
    return Array.isArray(parsed) ? parsed : [];
  } catch {
    return [];
  }
}
