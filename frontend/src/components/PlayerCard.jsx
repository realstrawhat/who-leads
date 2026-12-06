// One player's card. Every player gets the same size and an equally bright
// colour, so the screen itself never favours anyone (blind, unbiased vote).
export default function PlayerCard({ label, you, status, tokens, highlight, crown, onClick, selected, disabled }) {
  const Tag = onClick ? "button" : "div";
  return (
    <Tag
      className={`pcard p-${label} ${you ? "is-you" : ""} ${selected ? "is-selected" : ""} ${highlight ? "is-lit" : ""}`}
      onClick={onClick}
      disabled={onClick ? disabled : undefined}
      aria-pressed={onClick ? !!selected : undefined}
    >
      {crown && <span className="crown" aria-hidden="true" />}
      <span className="pcard-letter" aria-hidden="true">{label}</span>
      <span className="pcard-name">{you ? "You" : `Player ${label}`}</span>
      {status && <span className="pcard-status">{status}</span>}
      {tokens != null && (
        <span className="tokens" aria-label={`${tokens} ${tokens === 1 ? "vote" : "votes"}`}>
          {Array.from({ length: tokens }, (_, i) => (
            <span key={i} className="token" style={{ animationDelay: `${0.25 + i * 0.22}s` }} />
          ))}
          {tokens === 0 && <span className="token-none">No votes</span>}
        </span>
      )}
    </Tag>
  );
}
