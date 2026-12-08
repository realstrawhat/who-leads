const METHOD_NOTE = {
  final_round: "Most votes in the final round.",
  cumulative: "The final round was a tie, so total votes over both rounds decided.",
  random: "Still tied after both rounds, so the winner was drawn at random.",
};

export default function Results({ state, onLeave }) {
  const { result, you, players, round_results: rounds } = state;
  return (
    <main className="page">
      <div className="card">
        <p className="eyebrow">Result</p>
        <h1 className={`winner p-${result.winner}`}>
          <span className="tag big">{result.winner}</span>
          {result.winner === you ? "You are the Decision Maker" : `Player ${result.winner} is the Decision Maker`}
        </h1>
        <p className="lead">{METHOD_NOTE[result.method]}</p>

        <table className="tally">
          <thead>
            <tr>
              <th>Player</th>
              {rounds.map((r) => (
                <th key={r.round} className="num">Round {r.round}</th>
              ))}
              <th className="num">Total</th>
            </tr>
          </thead>
          <tbody>
            {players.map((p) => {
              const total = rounds.reduce((n, r) => n + (r.tally[p] || 0), 0);
              return (
                <tr key={p} className={`p-${p} ${p === result.winner ? "win" : ""}`}>
                  <td>
                    <span className="tag">{p}</span> Player {p}
                    {p === you && <span className="muted"> (you)</span>}
                  </td>
                  {rounds.map((r) => (
                    <td key={r.round} className="num">{r.tally[p] || 0}</td>
                  ))}
                  <td className="num">{total}</td>
                </tr>
              );
            })}
          </tbody>
        </table>

        <p className="hint">Thank you for taking part.</p>
        <button className="btn full" onClick={onLeave}>
          Back to start
        </button>
      </div>
    </main>
  );
}
