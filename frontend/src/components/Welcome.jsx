export default function Welcome({ onJoin }) {
  return (
    <main className="page">
      <div className="card">
        <p className="eyebrow">Group decision study</p>
        <h1>Choose a Decision Maker</h1>
        <p className="lead">
          You will chat with two other participants and vote on who should be the Decision
          Maker for a later task.
        </p>
        <dl className="facts">
          <dt>Rounds</dt>
          <dd>2 rounds of discussion, 60 seconds each</dd>
          <dt>Voting</dt>
          <dd>After each round; the second vote decides</dd>
          <dt>Result</dt>
          <dd>Shown to everyone at the end</dd>
          <dt>Identity</dt>
          <dd>Everyone appears as Player A, B or C</dd>
        </dl>
        <button className="btn primary full" onClick={onJoin}>
          Join session
        </button>
        <p className="hint">Please don't share personal details in the chat.</p>
      </div>
    </main>
  );
}
