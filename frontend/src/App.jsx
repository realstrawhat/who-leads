import { useExperiment } from "./useExperiment.js";
import Welcome from "./components/Welcome.jsx";
import Waiting from "./components/Waiting.jsx";
import Game from "./components/Game.jsx";
import Results from "./components/Results.jsx";

export default function App() {
  const { state, status, join, sendChat, vote, leave } = useExperiment();

  let screen;
  if (!state) {
    screen =
      status === "idle" ? <Welcome onJoin={join} /> : <Waiting note="Connecting…" />;
  } else if (state.phase === "waiting" || state.phase === "starting") {
    screen = <Waiting />;
  } else if (state.phase === "finished") {
    screen = <Results state={state} onLeave={leave} />;
  } else {
    screen = <Game state={state} onSend={sendChat} onVote={vote} />;
  }

  return (
    <div className="app">
      {status === "reconnecting" && (
        <div className="banner">Connection lost. Reconnecting…</div>
      )}
      {screen}
    </div>
  );
}
