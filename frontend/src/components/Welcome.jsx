export default function Welcome({ onJoin }) {
  return (
    <main className="screen welcome">
      <div className="welcome-top">
        <div className="seats" aria-hidden="true">
          {["A", "B", "C"].map((p) => (
            <span key={p} className={`seat p-${p}`}>{p}</span>
          ))}
        </div>
        <h1 className="title">Who leads?</h1>
        <p className="lead">
          Three players, two quick rounds of chat. Then you vote on who becomes the Decision
          Maker for a later task.
        </p>
      </div>

      <ol className="flow">
        <li>
          <span className="flow-n">1</span>
          <b>Chat</b>
          <span>60 seconds</span>
        </li>
        <li>
          <span className="flow-n">2</span>
          <b>Vote</b>
          <span>after each round</span>
        </li>
        <li>
          <span className="flow-n">3</span>
          <b>Reveal</b>
          <span>after round 2</span>
        </li>
      </ol>

      <div className="welcome-bottom">
        <button className="btn primary big" onClick={onJoin}>
          Join a game
        </button>
        <p className="fine">You'll appear as Player A, B or C. Keep personal details to yourself.</p>
      </div>
    </main>
  );
}
