export default function Sidebar({ threads, activeId, open, disabled, onSelect, onDelete, onNewChat }) {
  return (
    <aside className={open ? "sidebar open" : "sidebar"}>
      <button className="new-chat" disabled={disabled} onClick={onNewChat}>New chat</button>
      <nav aria-label="Your chats">
        {threads.length === 0 && <p className="thinking">Your chats will show here.</p>}
        {threads.map((t) => (
          <div key={t.id} className={t.id === activeId ? "row active" : "row"}>
            <button className="thread" disabled={disabled} onClick={() => onSelect(t.id)}>
              {t.title}
            </button>
            <button
              className="delete"
              disabled={disabled}
              aria-label={`Delete chat: ${t.title}`}
              onClick={() => window.confirm(`Delete “${t.title}”?`) && onDelete(t.id)}
            >
              <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.8">
                <path d="M4 7h16M10 11v6M14 11v6M5 7l1 13h12l1-13M9 7V4h6v3" />
              </svg>
            </button>
          </div>
        ))}
      </nav>
    </aside>
  );
}
