import { useEffect, useRef, useState } from "react";
import { uploadPdf } from "../api/chat.js";

export default function ChatInput({ busy, disabled, onSend, onStop }) {
  const [input, setInput] = useState("");
  const [uploading, setUploading] = useState(false);
  const [status, setStatus] = useState("");
  const boxRef = useRef(null);
  const fileRef = useRef(null);

  async function onFile(e) {
    const file = e.target.files[0];
    e.target.value = ""; // lets the same file be picked again
    if (!file) return;
    setUploading(true);
    setStatus(`Uploading ${file.name}…`);
    try {
      await uploadPdf(file);
      setStatus(`${file.name} is ready. Ask about it.`);
    } catch (err) {
      setStatus(`Upload failed: ${err.message}`);
    } finally {
      setUploading(false);
    }
  }

  // Grow with the text
  useEffect(() => {
    const box = boxRef.current;
    box.style.height = "auto";
    box.style.height = `${box.scrollHeight}px`;
  }, [input]);

  function submit() {
    if (busy || disabled || uploading || !input.trim()) return;
    onSend(input);
    setInput("");
  }

  function onKeyDown(e) {
    if (e.key === "Enter" && !e.shiftKey && !e.nativeEvent.isComposing) {
      e.preventDefault();
      submit();
    }
  }

  return (
    <footer>
      <div className="composer">
        <input ref={fileRef} type="file" accept=".pdf" hidden onChange={onFile} />
        <button
          className="icon"
          onClick={() => fileRef.current.click()}
          disabled={busy || uploading}
          aria-label="Upload PDF"
          title="Upload PDF"
        >
          <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.8">
            <path d="M12 5v14M5 12h14" />
          </svg>
        </button>
        <textarea
          ref={boxRef}
          rows={1}
          value={input}
          placeholder="Message Aura"
          aria-label="Message Aura"
          onChange={(e) => setInput(e.target.value)}
          onKeyDown={onKeyDown}
        />
        {busy ? (
          <button className="send" onClick={onStop} aria-label="Stop">■</button>
        ) : (
          <button className="send" onClick={submit} disabled={disabled || uploading || !input.trim()} aria-label="Send">
            <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2.4">
              <path d="M12 19V5M5 12l7-7 7 7" />
            </svg>
          </button>
        )}
      </div>
      <p className="hint" role="status">{status || "Aura can make mistakes. Check important info."}</p>
    </footer>
  );
}