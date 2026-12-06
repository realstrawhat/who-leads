import PlayerCard from "./PlayerCard.jsx";

const METHOD_NOTE = {
  final_round: "Most votes in the final round.",
  cumulative: "The final round was a tie, so total votes over both rounds decided.",
  random: "Still tied after both rounds, so the winner was drawn at random.",
};

export default function Results({ state, onLeave }) {
  const { result, you, players, round_results: rounds } = state;
  const isYou = result.winner === you;

  return (
    <main className="screen results">
      <p className="results-kicker">The Decision Maker is</p>
      <div className={`winner p-${result.winner}`}>
        <span className="crown big" aria-hidden="true" />
        <span className="winner-letter" aria-hidden="true">{result.winner}</span>
        <h1 className="winner-name">{isYou ? "You" : `Player ${result.winner}`}</h1>
        <p className="winner-note">{METHOD_NOTE[result.method]}</p>
      </div>

      {rounds.map((r) => (
        <section key={r.round} className="round-recap">
          <p className="recap-title">Round {r.round} votes</p>
          <div className="strip">
            {players.map((p) => (
              <PlayerCard
                key={p}
                label={p}
                you={p === you}
                tokens={r.tally[p] || 0}
                crown={r.round === rounds.length && p === result.winner}
              />
            ))}
          </div>
        </section>
      ))}

      <button className="btn ghost" onClick={onLeave}>
        Back to start
      </button>
    </main>
  );
}
