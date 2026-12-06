import { useEffect, useRef, useState } from "react";

// Ring countdown. The server only sends "time left", so the ring's full circle
// is whatever was left when this phase's deadline first arrived.
const R = 26;
const C = 2 * Math.PI * R;

export default function Timer({ deadline }) {
  const [now, setNow] = useState(Date.now());
  const total = useRef({ deadline: null, ms: 1 });
  useEffect(() => {
    const id = setInterval(() => setNow(Date.now()), 200);
    return () => clearInterval(id);
  }, []);

  if (!deadline) return <div className="ring" />;
  if (total.current.deadline !== deadline) {
    total.current = { deadline, ms: Math.max(1, deadline - Date.now()) };
  }
  const left = Math.max(0, deadline - now);
  const secs = Math.ceil(left / 1000);
  const frac = left / total.current.ms;
  const urgent = secs <= 10;
  return (
    <div className={`ring ${urgent ? "urgent" : ""}`} role="timer" aria-label={`${secs} seconds left`}>
      <svg viewBox="0 0 64 64" aria-hidden="true">
        <circle className="ring-track" cx="32" cy="32" r={R} />
        <circle
          className="ring-fill"
          cx="32"
          cy="32"
          r={R}
          strokeDasharray={C}
          strokeDashoffset={C * (1 - frac)}
        />
      </svg>
      <span className="ring-secs">{secs}</span>
    </div>
  );
}
