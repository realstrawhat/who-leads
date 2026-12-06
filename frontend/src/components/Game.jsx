import { useEffect, useRef, useState } from "react";
import PlayerCard from "./PlayerCard.jsx";
import Timer from "./Timer.jsx";

const PHASE = {
  discussion: { title: "Chat", banner: (r) => `Round ${r}`, sub: "60 seconds to talk it out" },
  voting: { title: "Vote", banner: () => "Vote!", sub: "Who should be the Decision Maker?" },
  round_result: { title: "Votes in", banner: () => "Votes in", sub: "" },
};

export default function Game({ state, onSend, onVote }) {
  const { you, players, phase, round, num_rounds: numRounds } = state;
  const banner = usePhaseBanner(phase, round);
  const lastTally = phase === "round_result" ? state.round_results[state.round_results.length - 1]?.tally : null;
  const voted = new Set(state.voted || []);

  return (
    <main className={`screen game phase-${phase}`}>
      <header className="topbar">
        <div className="topbar-text">
          <Steps round={round} numRounds={numRounds} phase={phase} />
          <h2 className="phase-title">{PHASE[phase].title}</h2>
        </div>
        <Timer deadline={state.deadline} />
      </header>

      <div className="strip">
        {players.map((p) => (
          <PlayerCard
            key={p}
            label={p}
            you={p === you}
            status={phase === "voting" ? (voted.has(p) ? "Voted ✓" : "Deciding…") : null}
            highlight={phase === "voting" && voted.has(p)}
            tokens={lastTally ? lastTally[p] || 0 : null}
          />
        ))}
      </div>

      <Chat messages={state.messages} you={you} />

      <footer className="dock">
        {phase === "discussion" && <Composer onSend={onSend} players={players} you={you} />}
        {phase === "voting" && <VoteSheet state={state} onVote={onVote} />}
        {phase === "round_result" && (
          <p className="dock-note">
            {round < numRounds ? "Round 2 is next, and its vote decides." : "Counting the final votes."}
          </p>
        )}
      </footer>

      {banner && (
        <div className="banner-overlay" key={banner.key} aria-hidden="true">
          <span className="banner-big">{banner.big}</span>
          {banner.sub && <span className="banner-sub">{banner.sub}</span>}
        </div>
      )}
    </main>
  );
}

// A short full-screen banner when the phase changes ("Round 2", "Vote!"),
// so a 60-second round has a clear start. Phones also get a tiny buzz.
function usePhaseBanner(phase, round) {
  const [banner, setBanner] = useState(null);
  const first = useRef(true);
  useEffect(() => {
    const key = `${phase}-${round}`;
    // no banner for results: the vote tokens dropping onto the cards are the moment
    if ((!first.current || phase === "discussion") && phase !== "round_result") {
      setBanner({ key, big: PHASE[phase].banner(round), sub: PHASE[phase].sub });
      navigator.vibrate?.(40);
    }
    first.current = false;
    const id = setTimeout(() => setBanner(null), 1300);
    return () => clearTimeout(id);
  }, [phase, round]);
  return banner;
}

function Steps({ round, numRounds, phase }) {
  const steps = [];
  for (let r = 1; r <= numRounds; r++) {
    for (const p of ["discussion", "voting"]) {
      const idx = (r - 1) * 2 + (p === "voting" ? 1 : 0);
      const cur = (round - 1) * 2 + (phase === "discussion" ? 0 : 1);
      steps.push(<span key={idx} className={`step ${idx < cur ? "done" : ""} ${idx === cur ? "now" : ""}`} />);
    }
  }
  return (
    <div className="steps" aria-label={`Round ${round} of ${numRounds}`}>
      <span className="steps-label">Round {round}/{numRounds}</span>
      {steps}
    </div>
  );
}

function Chat({ messages, you }) {
  const endRef = useRef(null);
  useEffect(() => {
    // braces matter: newer Chrome returns a Promise from scrollIntoView, and React
    // treats any returned value as a cleanup function (crashed the chat).
    endRef.current?.scrollIntoView({ behavior: "smooth", block: "end" });
  }, [messages.length]);

  if (messages.length === 0) {
    return (
      <section className="chat chat-empty">
        <p>Nobody has said anything yet. Go first: tap a quick reply or type.</p>
      </section>
    );
  }
  let lastRound = null;
  return (
    <section className="chat" aria-live="polite">
      {messages.map((m) => {
        const divider = m.round !== lastRound && lastRound !== null;
        lastRound = m.round;
        const mine = m.sender === you;
        return (
          <div key={m.id}>
            {divider && <div className="divider"><span>Round {m.round}</span></div>}
            <div className={`msg ${mine ? "mine" : ""} p-${m.sender}`}>
              {!mine && <span className="msg-tag" aria-hidden="true">{m.sender}</span>}
              <p className="bubble">
                <span className="sr-only">{mine ? "You" : `Player ${m.sender}`}: </span>
                {m.text}
              </p>
            </div>
          </div>
        );
      })}
      <div ref={endRef} />
    </section>
  );
}

// One-tap replies: 60 seconds is short, and typing on a phone is slow.
// Bots use the same phrases sometimes, so tapping doesn't single out humans.
function Composer({ onSend, players, you }) {
  const [text, setText] = useState("");
  const send = (t) => {
    if (!t.trim()) return;
    onSend(t.trim());
    setText("");
  };
  const quick = [
    "I can do it",
    "Not me",
    "Agree",
    "Why?",
    ...players.filter((p) => p !== you).map((p) => `${p} should do it`),
  ];
  return (
    <div className="composer-wrap">
      <div className="quick" role="group" aria-label="Quick replies">
        {quick.map((q) => {
          const who = q.match(/^([ABC]) should/)?.[1];
          return (
            <button key={q} className={`chip ${who ? `p-${who} chip-player` : ""}`} onClick={() => send(q)}>
              {who && <span className="chip-dot" aria-hidden="true" />}
              {q}
            </button>
          );
        })}
      </div>
      <form
        className="composer"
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
        <button className="btn primary send" disabled={!text.trim()} aria-label="Send">
          <svg viewBox="0 0 24 24" width="20" height="20" aria-hidden="true">
            <path d="M3 11.5 20 4l-7.5 17-2-7.5L3 11.5Z" fill="currentColor" />
          </svg>
        </button>
      </form>
    </div>
  );
}

function VoteSheet({ state, onVote }) {
  const { players, you, my_vote: myVote, allow_self_vote: allowSelf } = state;
  const [pick, setPick] = useState(null);
  if (myVote) {
    return (
      <div className="sheet locked">
        <span className={`lock-chip p-${myVote}`}>{myVote}</span>
        <p>
          Locked in for <b>{myVote === you ? "yourself" : `Player ${myVote}`}</b>. Waiting for the others.
        </p>
      </div>
    );
  }
  return (
    <div className="sheet">
      <p className="sheet-title">Who should be the Decision Maker?</p>
      <div className="vote-row">
        {players.map((p) => (
          <PlayerCard
            key={p}
            label={p}
            you={p === you}
            selected={pick === p}
            disabled={p === you && !allowSelf}
            onClick={() => setPick(p)}
          />
        ))}
      </div>
      <button className="btn primary big" disabled={!pick} onClick={() => onVote(pick)}>
        {pick ? `Lock in ${pick === you ? "yourself" : `Player ${pick}`}` : "Tap a player"}
      </button>
    </div>
  );
}
