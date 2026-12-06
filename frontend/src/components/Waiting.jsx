import { useEffect, useState } from "react";

// No head-count on purpose: "1 of 2 joined" would reveal how many humans
// are in the session (blind condition).
export default function Waiting({ note }) {
  const [secs, setSecs] = useState(0);
  useEffect(() => {
    const id = setInterval(() => setSecs((s) => s + 1), 1000);
    return () => clearInterval(id);
  }, []);
  return (
    <main className="screen waiting">
      <div className="seats seats-wait" aria-hidden="true">
        {["A", "B", "C"].map((p) => (
          <span key={p} className={`seat p-${p}`}>?</span>
        ))}
      </div>
      <h2 className="title-md">{note || "Finding players"}</h2>
      <p className="lead">The game starts by itself when everyone is in. Keep this tab open.</p>
      <p className="wait-clock" aria-live="off">
        {Math.floor(secs / 60)}:{String(secs % 60).padStart(2, "0")}
      </p>
    </main>
  );
}
