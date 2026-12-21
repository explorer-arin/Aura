import ReactMarkdown from "react-markdown";
import remarkGfm from "remark-gfm";

export default function Message({ role, text, error, pending }) {
  if (role === "user") return <div className="msg user">{text}</div>;

  return (
    <div className="msg ai">
      <ReactMarkdown remarkPlugins={[remarkGfm]}>{text}</ReactMarkdown>
      {pending && <span className="thinking">Thinking…</span>}
      {error && <p className="error">{error}</p>}
    </div>
  );
}
