import { useEffect, useRef, useState } from "react";
import { streamChat, fetchThreads, fetchMessages, removeThread } from "../api/chat.js";

export default function useChat() {
  const [threads, setThreads] = useState([]);
  const [messages, setMessages] = useState([]);
  const [busy, setBusy] = useState(false);
  const [loading, setLoading] = useState(false);
  const [notice, setNotice] = useState("");
  const [threadId, setThreadId] = useState(() => crypto.randomUUID());
  const abortRef = useRef(null);

  useEffect(() => {
    fetchThreads()
      .then(setThreads)
      .catch(() => setNotice("Couldn’t load your chats. Start the backend, then reload."));
  }, []);

  // Change the last message (the reply being streamed)
  const updateReply = (change) =>
    setMessages((all) => [...all.slice(0, -1), change(all[all.length - 1])]);

  async function send(text) {
    const message = text.trim();
    if (!message || busy || loading) return;

    const controller = new AbortController();
    abortRef.current = controller;

    setBusy(true);
    setNotice("");
    setMessages((all) => [...all, { role: "user", text: message }, { role: "ai", text: "" }]);
    setThreads((all) =>
      all.some((t) => t.id === threadId)
        ? all
        : [{ id: threadId, title: message.slice(0, 40) }, ...all]
    );

    try {
      await streamChat({
        message,
        threadId,
        signal: controller.signal,
        onChunk: (chunk) => updateReply((m) => ({ ...m, text: m.text + chunk })),
      });
    } catch (err) {
      if (err.name !== "AbortError") {
        updateReply((m) => ({
          ...m,
          error: "Couldn’t get a reply. Check that the FastAPI server is running, then send again.",
        }));
      }
    } finally {
      setBusy(false);
    }
  }

  const stop = () => abortRef.current?.abort();

  async function openThread(id) {
    if (busy || loading || id === threadId) return;
    setLoading(true);
    setNotice("");
    try {
      const history = await fetchMessages(id);
      setMessages(history);
      setThreadId(id);
    } catch {
      setNotice("Couldn’t open that chat. Check that the backend is running.");
    } finally {
      setLoading(false);
    }
  }

  function newChat() {
    if (busy || loading) return;
    setMessages([]);
    setNotice("");
    setThreadId(crypto.randomUUID());
  }

  async function deleteThread(id) {
    if (busy || loading) return;
    setLoading(true);
    setNotice("");
    try {
      await removeThread(id);
      setThreads((all) => all.filter((t) => t.id !== id));
      if (id === threadId) {
        setMessages([]);
        setThreadId(crypto.randomUUID());
      }
    } catch {
      setNotice("Couldn’t delete that chat. Check that the backend is running.");
    } finally {
      setLoading(false);
    }
  }

  return { deleteThread, threads, threadId, messages, busy, loading, notice, send, stop, openThread, newChat };
}
