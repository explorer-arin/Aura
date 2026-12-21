import { useState } from "react";
import Sidebar from "./components/Sidebar.jsx";
import Header from "./components/Header.jsx";
import Welcome from "./components/Welcome.jsx";
import MessageList from "./components/MessageList.jsx";
import ChatInput from "./components/ChatInput.jsx";
import useChat from "./hooks/useChat.js";

export default function App() {
  const chat = useChat();
  const [open, setOpen] = useState(() => window.innerWidth > 720);
  const closeOnPhone = () => window.innerWidth <= 720 && setOpen(false);
  const { messages, busy, loading } = chat;

  return (
    <div className="layout">
      <Sidebar
        threads={chat.threads}
        activeId={chat.threadId}
        open={open}
        disabled={busy || loading}
        onSelect={(id) => { chat.openThread(id); closeOnPhone(); }}
        onDelete={chat.deleteThread}
        onNewChat={() => { chat.newChat(); closeOnPhone(); }}
      />
      <div className={messages.length ? "app" : "app empty"}>
        <Header onToggleSidebar={() => setOpen(!open)} />
        {chat.notice && <p className="error notice" role="alert">{chat.notice}</p>}
        <main>
          {messages.length === 0 ? (
            <Welcome onPick={chat.send} />
          ) : (
            <MessageList key={chat.threadId} messages={messages} busy={busy} />
          )}
        </main>
        <ChatInput busy={busy} disabled={loading} onSend={chat.send} onStop={chat.stop} />
      </div>
    </div>
  );
}
