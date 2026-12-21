import { useEffect, useRef } from "react";
import Message from "./Message.jsx";

export default function MessageList({ messages, busy }) {
  const listRef = useRef(null);
  const stick = useRef(true);
  const count = useRef(0);

  useEffect(() => {
    const box = listRef.current.parentElement; // <main> is the scroller
    const onScroll = () => {
      stick.current = box.scrollHeight - box.scrollTop - box.clientHeight < 80;
    };
    box.addEventListener("scroll", onScroll);
    return () => box.removeEventListener("scroll", onScroll);
  }, []);

  // Follow the reply, unless the reader has scrolled up
  useEffect(() => {
    const box = listRef.current.parentElement;
    if (stick.current || messages.length !== count.current) box.scrollTop = box.scrollHeight;
    count.current = messages.length;
  }, [messages]);

  return (
    <div className="column" ref={listRef}>
      {messages.map((m, i) => (
        <Message key={i} {...m} pending={busy && i === messages.length - 1 && !m.text} />
      ))}
    </div>
  );
}
