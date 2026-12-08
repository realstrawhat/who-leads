import { useEffect, useRef, useState } from "react";

// mm:ss countdown + a thin progress line. The server only sends "time left",
// so the line's full length is whatever was left when this deadline arrived.
export default function Timer({ deadline }) {
  const [now, setNow] = useState(Date.now());
  const total = useRef({ deadline: null, ms: 1 });
  useEffect(() => {
    const id = setInterval(() => setNow(Date.now()), 200);
    return () => clearInterval(id);
  }, []);

  if (!deadline) return null;
  if (total.current.deadline !== deadline) {
    total.current = { deadline, ms: Math.max(1, deadline - Date.now()) };
  }
  const left = Math.max(0, deadline - now);
  const secs = Math.ceil(left / 1000);
  const low = secs <= 10;
  return (
    <>
      <span className={`timer ${low ? "low" : ""}`} role="timer" aria-label={`${secs} seconds left`}>
        {String(Math.floor(secs / 60)).padStart(2, "0")}:{String(secs % 60).padStart(2, "0")}
      </span>
      <span className={`timeline ${low ? "low" : ""}`} aria-hidden="true">
        <span style={{ transform: `scaleX(${left / total.current.ms})` }} />
      </span>
    </>
  );
}
