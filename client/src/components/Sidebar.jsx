export default function Sidebar({ threads, activeId, open, disabled, onSelect, onNewChat }) {
  return (
    <aside className={open ? "sidebar open" : "sidebar"}>
      <button className="new-chat" disabled={disabled} onClick={onNewChat}>New chat</button>
      <nav aria-label="Your chats">
        {threads.length === 0 && <p className="thinking">Your chats will show here.</p>}
        {threads.map((t) => (
          <button
            key={t.id}
            className={t.id === activeId ? "thread active" : "thread"}
            disabled={disabled}
            onClick={() => onSelect(t.id)}
          >
            {t.title}
          </button>
        ))}
      </nav>
    </aside>
  );
}
