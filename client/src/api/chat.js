const API_URL = import.meta.env.VITE_API_URL || "http://localhost:8000";

export async function streamChat({ message, threadId, signal, onChunk }) {
  const res = await fetch(`${API_URL}/chat`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ message, thread_id: threadId }),
    signal,
  });
  if (!res.ok) throw new Error(`Server returned ${res.status}`);

  const reader = res.body.getReader();
  const decoder = new TextDecoder();
  while (true) {
    const { done, value } = await reader.read();
    if (done) break;
    onChunk(decoder.decode(value, { stream: true }));
  }
}

async function getJson(path) {
  const res = await fetch(`${API_URL}${path}`);
  if (!res.ok) throw new Error(`Server returned ${res.status}`);
  return res.json();
}

export const fetchThreads = () => getJson("/threads");
export const fetchMessages = (threadId) => getJson(`/threads/${threadId}`);

export async function removeThread(threadId) {
  const res = await fetch(`${API_URL}/threads/${threadId}`, { method: "DELETE" });
  if (!res.ok) throw new Error(`Server returned ${res.status}`);
}
