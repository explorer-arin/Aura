const SUGGESTIONS = [
  "Explain LangGraph in simple words",
  "Write a Python function to clean a CSV",
  "Quiz me on machine learning basics",
];

export default function Welcome({ onPick }) {
  return (
    <div className="column welcome">
      <h1>What can I help with?</h1>
      <div className="chips">
        {SUGGESTIONS.map((s) => (
          <button key={s} onClick={() => onPick(s)}>{s}</button>
        ))}
      </div>
    </div>
  );
}
