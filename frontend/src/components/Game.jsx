import { useEffect, useRef, useState } from "react";
import Timer from "./Timer.jsx";

const PHASE = { discussion: "Discussion", voting: "Voting", round_result: "Round result" };

export default function Game({ state, onSend, onVote }) {
  const { you, players, phase, round, num_rounds: numRounds } = state;
  const voted = new Set(state.voted || []);
  const tally = phase === "round_result" ? state.round_results[state.round_results.length - 1]?.tally : null;

  return (
    <main className="game">
      <header className="bar">
        <div className="bar-left">
          <span className="muted">Round {round} of {numRounds}</span>
          <span className="sep" aria-hidden="true" />
          <b>{PHASE[phase]}</b>
        </div>
        <Timer deadline={state.deadline} />
      </header>

      <ul className="roster" aria-label="Participants">
        {players.map((p) => (
          <li key={p} className={`p-${p}`}>
            <span className="tag">{p}</span>
            <span className="who">{p === you ? "You" : `Player ${p}`}</span>
            <span className="state">
              {phase === "voting" && (voted.has(p) ? <span className="ok">voted</span> : <span className="muted">deciding</span>)}
              {tally && <span className="mono">{tally[p] || 0} {tally[p] === 1 ? "vote" : "votes"}</span>}
            </span>
          </li>
        ))}
      </ul>

      <Chat messages={state.messages} you={you} />

      <footer className="dock">
        {phase === "discussion" && <Composer onSend={onSend} players={players} you={you} />}
        {phase === "voting" && <VoteForm state={state} onVote={onVote} />}
        {phase === "round_result" && (
          <p className="notice">
            {round < numRounds ? "Round 2 starts in a moment. Its vote decides." : "Counting the final votes."}
          </p>
        )}
      </footer>
    </main>
  );
}

function Chat({ messages, you }) {
  const endRef = useRef(null);
  useEffect(() => {
    // braces matter: newer Chrome returns a Promise from scrollIntoView, and React
    // treats any returned value as a cleanup function (crashed the chat).
    endRef.current?.scrollIntoView({ block: "end" });
  }, [messages.length]);

  if (messages.length === 0) {
    return (
      <section className="chat empty">
        <p className="muted">No messages yet.</p>
      </section>
    );
  }
  let lastRound = null;
  return (
    <section className="chat" aria-live="polite">
      {messages.map((m) => {
        const divider = m.round !== lastRound && lastRound !== null;
        lastRound = m.round;
        return (
          <div key={m.id}>
            {divider && <div className="divider">Round {m.round}</div>}
            <div className={`row p-${m.sender} ${m.sender === you ? "mine" : ""}`}>
              <span className="tag">{m.sender}</span>
              <div>
                <div className="meta">
                  <b>{m.sender === you ? "You" : `Player ${m.sender}`}</b>
                  <span className="mono muted">{fmt(m.t)}</span>
                </div>
                <p className="text">{m.text}</p>
              </div>
            </div>
          </div>
        );
      })}
      <div ref={endRef} />
    </section>
  );
}

const fmt = (t) => `${String(Math.floor(t / 60)).padStart(2, "0")}:${String(Math.floor(t % 60)).padStart(2, "0")}`;

// One-tap replies: 60 seconds is short. Bots use the same phrases sometimes,
// so tapping one doesn't single out the humans.
function Composer({ onSend, players, you }) {
  const [text, setText] = useState("");
  const send = (t) => {
    if (!t.trim()) return;
    onSend(t.trim());
    setText("");
  };
  const quick = ["I can do it", "Not me", "Agree", "Why?", ...players.filter((p) => p !== you).map((p) => `${p} should do it`)];
  return (
    <div className="composer">
      <div className="quick" role="group" aria-label="Quick replies">
        {quick.map((q) => (
          <button key={q} className="btn small" onClick={() => send(q)}>
            {q}
          </button>
        ))}
      </div>
      <form
        className="input-row"
        onSubmit={(e) => {
          e.preventDefault();
          send(text);
        }}
      >
        <input
          value={text}
          maxLength={280}
          onChange={(e) => setText(e.target.value)}
          placeholder="Write a message"
          aria-label="Message"
          enterKeyHint="send"
        />
        <button className="btn primary" disabled={!text.trim()}>
          Send
        </button>
      </form>
    </div>
  );
}

function VoteForm({ state, onVote }) {
  const { players, you, my_vote: myVote, allow_self_vote: allowSelf } = state;
  const [pick, setPick] = useState(null);
  const left = players.length - (state.voted || []).length;
  if (myVote) {
    return (
      <p className="notice">
        Vote recorded for <b>{myVote === you ? "yourself" : `Player ${myVote}`}</b>.{" "}
        {left > 0 ? `Waiting for ${left} more.` : "Counting."}
      </p>
    );
  }
  return (
    <form
      className="vote"
      onSubmit={(e) => {
        e.preventDefault();
        if (pick) onVote(pick);
      }}
    >
      <p className="vote-q">Who should be the Decision Maker?</p>
      <div className="options" role="radiogroup">
        {players.map((p) => {
          const disabled = p === you && !allowSelf;
          return (
            <label key={p} className={`option p-${p} ${pick === p ? "on" : ""} ${disabled ? "off" : ""}`}>
              <input type="radio" name="vote" value={p} disabled={disabled} checked={pick === p} onChange={() => setPick(p)} />
              <span className="tag">{p}</span>
              Player {p}
              {p === you && <span className="muted"> (you)</span>}
            </label>
          );
        })}
      </div>
      <button className="btn primary full" disabled={!pick}>
        Submit vote
      </button>
    </form>
  );
}
