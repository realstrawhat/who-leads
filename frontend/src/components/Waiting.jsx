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
    <main className="page">
      <div className="card center">
        <span className="spinner" aria-hidden="true" />
        <h2>{note || "Waiting for participants"}</h2>
        <p className="lead">The session starts automatically when everyone has joined. Keep this tab open.</p>
        <p className="mono muted">
          {String(Math.floor(secs / 60)).padStart(2, "0")}:{String(secs % 60).padStart(2, "0")} elapsed
        </p>
      </div>
    </main>
  );
}
