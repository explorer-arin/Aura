export default function Header({ onToggleSidebar }) {
  return (
    <header>
      <button className="icon" onClick={onToggleSidebar} aria-label="Show or hide chats">
        <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.8">
          <rect x="3" y="4" width="18" height="16" rx="3" />
          <path d="M9 4v16" />
        </svg>
      </button>
      Aura AI
    </header>
  );
}
