import { useEffect, useRef, useState } from "react";

export default function ChatInput({ busy, disabled, onSend, onStop }) {
  const [input, setInput] = useState("");
  const boxRef = useRef(null);

  // Grow with the text
  useEffect(() => {
    const box = boxRef.current;
    box.style.height = "auto";
    box.style.height = `${box.scrollHeight}px`;
  }, [input]);

  function submit() {
    if (busy || disabled || !input.trim()) return;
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
          <button className="send" onClick={submit} disabled={disabled || !input.trim()} aria-label="Send">
            <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2.4">
              <path d="M12 19V5M5 12l7-7 7 7" />
            </svg>
          </button>
        )}
      </div>
      <p className="hint">Aura can make mistakes. Check important info.</p>
    </footer>
  );
}
