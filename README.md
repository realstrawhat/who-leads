<p align="center">
  <a href="https://hai-experiment.vercel.app"><img src="docs/banner.png" alt="Group Decision Study: three phone screens: the one-minute group chat, the vote form with 'Voted' stamps, and the crowned Decision Maker." width="100%"></a>
</p>

<p align="center">
  <b>A real-time, 3-participant group decision experiment. Chat for a minute, vote, repeat, choose a Decision Maker. Some players may be AI, and nobody is told which.</b>
</p>

<p align="center">
  <a href="https://hai-experiment.vercel.app"><img src="https://img.shields.io/badge/Try_it_live-ffffff?style=for-the-badge&logo=vercel&logoColor=18181b" alt="Try it live"></a>
  <a href="#run-it"><img src="https://img.shields.io/badge/Run_with_one_command-18181b?style=for-the-badge&logo=docker&logoColor=ffffff" alt="Run with one command"></a>
  <a href="ai_prompts.md"><img src="https://img.shields.io/badge/AI_usage_log-18181b?style=for-the-badge&logo=anthropic&logoColor=ffffff" alt="AI usage log"></a>
</p>

<p align="center">
  <img src="https://img.shields.io/badge/React-18181b?logo=react&logoColor=61dafb" alt="React">
  <img src="https://img.shields.io/badge/FastAPI-18181b?logo=fastapi&logoColor=009688" alt="FastAPI">
  <img src="https://img.shields.io/badge/WebSocket-18181b?logo=socketdotio&logoColor=fff" alt="WebSocket">
  <img src="https://img.shields.io/badge/MongoDB-18181b?logo=mongodb&logoColor=47a248" alt="MongoDB">
  <img src="https://img.shields.io/badge/Docker_Compose-18181b?logo=docker&logoColor=2496ed" alt="Docker Compose">
  <img src="https://img.shields.io/badge/47_automated_tests-18181b?logo=pytest&logoColor=ffffff" alt="47 automated tests">
  <img src="https://img.shields.io/badge/Built_with-Claude_Code-ffffff?labelColor=18181b" alt="Built with Claude Code">
</p>

<p align="center">
  <a href="#see-it-in-action">See it in action</a> ·
  <a href="#guide-for-the-interviewers">Interviewers' guide</a> ·
  <a href="#how-it-checks-against-the-brief">Brief checklist</a> ·
  <a href="#run-it">Run it</a> ·
  <a href="#how-it-works">How it works</a> ·
  <a href="#design-decisions">Design decisions</a> ·
  <a href="#how-i-tested-the-bots">Testing the bots</a> ·
  <a href="#how-it-was-made">How it was made</a>
</p>

---

## The idea

The Center for Humans and Machines studies how people and AI behave in groups. This is a small platform for one such experiment: **three participants** (Player A, B and C) chat in **two one-minute rounds** and vote after each round on who should be the **Decision Maker** for a later task. Each seat can be a human or an AI agent, set in `config.yml`, and participants never learn which is which.

A minute is short, so the app is built for pace: one-tap quick replies, a server-driven countdown, live "voted" status and a plain result table. The look is deliberately neutral, like a research tool, not a game.

> [!NOTE]
> The live demo runs **1 human + 2 AI players**, so you can play it alone. Its results are kept in memory only. The full setup with MongoDB and all three conditions runs locally with Docker.

## See it in action

<table>
  <tr>
    <td width="40%" align="center">
      <img src="docs/walkthrough.gif" alt="Animated walkthrough of a full session: join, chat with quick replies, vote, see who has voted, round results as vote tokens, round 2, and the crowned Decision Maker." width="300">
    </td>
    <td width="60%">

**One full session, from joining to the result.**

1. Join. You wait in a lobby until every human seat is filled (it never shows a head-count, which would reveal how many humans there are)
2. **Round 1, 60 seconds.** Chat, or tap a quick reply: *I can do it*, *Not me*, *Agree*, *Why?*, *B should do it*
3. **Vote.** Pick a player in a plain form and submit. Everyone sees who has voted, never for whom
4. **Votes in.** Round-1 vote counts are shown for 6 seconds, like a straw poll
5. **Round 2**, then the final vote decides
6. **The result.** A table of both rounds' votes, the Decision Maker and how the tie-break went

<a href="https://hai-experiment.vercel.app"><b>Try it on your phone →</b></a>

  </td>
  </tr>
</table>

## Guide for the interviewers

<sub>About 5 minutes. Docker is the only requirement.</sub>

1. **Start it:** `docker compose up --build`, then open **http://localhost:8080**.
2. **Play the default condition** (`two_humans_one_ai`): open **two browser tabs**. Each tab is one human; the AI fills the third seat. Watch the AI's timing, quick replies and votes.
3. **Switch condition:** change one line in `config.yml` (`condition: one_human_two_ai`) and run `docker compose restart backend`. Now one tab plays against two AIs.
4. **See the data:** `http://localhost:8080/api/admin/sessions?key=admin` lists every session, with seat types, transcripts and votes (in MongoDB).
5. **Run the tests:** `docker compose run --rm backend pytest -q` (47 tests).

## How it checks against the brief

| The brief asks for | Where it is |
|---|---|
| 3 participants with neutral identifiers | Player A/B/C, shuffled per session so the AI isn't always "C" ([`engine.py`](backend/app/engine.py)) |
| Blind condition | Seat types never leave the server; a test checks nothing in the browser reveals human/AI |
| Waiting room until human seats are filled | `Lobby` in [`engine.py`](backend/app/engine.py), "Finding players" screen |
| 2 rounds of ~1 minute, vote after each | `experiment:` in [`config.yml`](config.yml) |
| Final results and Decision Maker shown to all | Result screen: winner, method, votes per round |
| Intermediate feedback, tie-breaking, AI behaviour documented | [Design decisions](#design-decisions) |
| `config.yml` with all 3 conditions | [`config.yml`](config.yml): `three_humans`, `two_humans_one_ai`, `one_human_two_ai` |
| React, FastAPI, MongoDB, Docker with one command | `frontend/`, `backend/`, `docker compose up --build` |
| README with run, switch and trade-offs | This page |
| AI usage log with all prompts, models and tools | [`ai_prompts.md`](ai_prompts.md) |

## Run it

```bash
docker compose up --build        # then open http://localhost:8080
```

**Switch condition:** edit one line in `config.yml`, then `docker compose restart backend`. Or skip the edit: `CONDITION=one_human_two_ai docker compose up --build`.

| Condition | Seats | Tabs to open |
|---|---|---|
| `three_humans` | human, human, human | 3 |
| `two_humans_one_ai` | human, human, ai | 2 |
| `one_human_two_ai` | human, ai, ai | 1 |

**AI players:** without a key they use a built-in scripted agent, so the app always starts with one command. With `LLM_API_KEY` in `.env`, they use any OpenAI-compatible model (`LLM_BASE_URL`, `LLM_MODEL`), falling back to the script if the API fails.

**Researcher data:** MongoDB collections `sessions`, `messages`, `votes` and `events`. `events` is telemetry for analysis: phase changes, joins, reconnects and disconnects, and for every message and vote the time since the phase started and since the previous message. The admin endpoints reveal who is an AI, so they need `ADMIN_KEY` (the default `admin` is for local use only).

## How it works

```
Browser (React) ──WebSocket /ws──► nginx ──► FastAPI
                                            ├─ Lobby: fills the waiting room, starts the session when human seats are full
                                            ├─ GameSession: phases + timers (the server is the source of truth)
                                            ├─ AIAgent ×0-2: chat + vote (scripted or LLM) → humanize()
                                            └─ Store → MongoDB (sessions, messages, votes)
```

Phases: `waiting → starting → [discussion → voting → round_result] × 2 → finished`

```
backend/app/
  engine.py      Lobby, GameSession, phases and timers, chat rate limit, telemetry events (plain asyncio)
  agents.py      AI participant: when to speak, timing, voting, LLM prompt
  understand.py  reading messages: who is named, bot questions, tests, everyday questions
  lines.py       what the scripted bots say
  humanize.py    makes text look typed by a person
  voting.py      tally + tie-break (pure functions)
  config.py · store.py · main.py
frontend/src/
  useExperiment.js  WebSocket hook (auto-reconnect)
  components/       Welcome, Waiting, Game (chat, quick replies, vote), Results, Timer
```

The engine has no FastAPI or Mongo imports, so whole games run in about a second in tests with fake browsers.

## Design decisions

**Blind condition.** Browsers only ever get the labels A/B/C. The waiting room shows no head-count. The live "voted" status shows *that* someone voted, never for whom, and bots vote after a spread-out delay (2-12 s) so a fast vote doesn't give them away.

**Intermediate feedback.** After round 1, everyone sees round-1 vote counts for 6 seconds, so round 1 works like a straw poll.

**Winner and tie-breaking.** 1) Most votes in the **final round**. 2) If tied, most **total votes over both rounds**. 3) If still tied, a **random draw**. The method is stored and shown. Self-votes are allowed, a human who doesn't vote in time abstains, voting ends early once everyone has voted, and votes are final once locked in.

**Pace (no points).** One-tap quick replies (bots use the same phrases too, so tapping doesn't single out humans), a countdown with a progress line that turns red in the last 10 seconds, and live "voted" status. **No points or leaderboards**: in a study about *who people pick*, extra incentives would change the votes.

**Look.** Plain and technical, like a research tool: light neutral surfaces, system fonts, monospace for times and counts, one dark primary button. The three player colours are muted and of similar weight, and every participant row is the same size, so the screen itself never favours a player.

**AI agent behaviour.** Built to be hard to spot by *style and timing*, split into **when to speak** and **what to say** like the *Time to Talk* agent:
- *When:* replies within about 3 s typically (reading + thinking + typing at a quick typist's pace), answers ~85% of messages that name it, reacts to pitches ("I can do it") and to people backing a player, and rarely goes quiet. It never replies faster than a person could read and type. These settings were tuned in play-tests: slower, quieter bots felt absent in a 60-second round.
- *What:* short messages, about half capitalised, little slang. It answers what it's asked: who it backs and why, personal questions with facts that stay the same, the round and time left. It plays along with tests ("say potato"), brushes off "are you a bot?" and jailbreaks, never calls itself "Player B", and can be persuaded by a clear group consensus.

**Robustness.** Reloading keeps your seat, a disconnect mid-game doesn't stop the session, a failed DB write never kills a live session, and chat is limited to 5 messages per 5 seconds per player.

## How I tested the bots

Unit tests can't show whether bots *feel* human, so I also ran the real engine and bots on a simulated clock (3000 games, scripted human personalities), asked them 2000 different questions, and compared their style with 2,378 real human chat messages from the MIT-licensed [LLMafia](https://huggingface.co/datasets/niveck/LLMafia) dataset (Eckhaus et al., 2025). The simulation scripts are kept outside this repo to keep it minimal.

| Check | First version | Now |
|---|---|---|
| 3000 simulated games: crashes / lost data | 0 / 0 | 0 / 0 |
| Bots vote for Player A after a tied round (fair: 33%) | 70% | 34% |
| Bot calls itself "player B" / copies another line | 710 / 238 msgs | 0 / 0 |
| Replies faster than a human could read + type | 27% | 0% |
| 2000 questions: reply doesn't fit the question | 66% | 12% |
| Human message gets no bot reaction within 15 s | 28% | 14% |
| Style classifier vs real human messages (AUC, 0.5 = can't tell) | 0.89 | 0.74 |

## Trade-offs and what I'd add next

- **One server process holds live sessions in memory.** Fine for lab-scale studies; scaling out needs Redis or similar. (This is also why the Vercel demo is single-human.)
- **Scripted bots are rule-based.** They cover common messages but can't follow an unusual argument; an LLM key gives more natural content.
- **No participant auth or recruitment integration** (e.g. Prolific IDs) and **no admin dashboard UI** (the JSON endpoints are enough for now).

<details>
<summary><b>Issues found while building</b> (12)</summary>

| Problem | Cause | Fix |
|---|---|---|
| AI never spoke in fast test games | Fixed "stop 4 s before end" margin was longer than the test round | Margin scales with round length |
| Player lost their seat as the game started | Seat released on disconnect while the phase was still `waiting` | New `starting` phase locks seats |
| Chat screen crashed in Chrome | `useEffect(() => el.scrollIntoView(...))` returned a Promise | Use a block body |
| Empty env vars broke defaults | Compose passes `LLM_MODEL=""` | `getenv(x) or default` |
| Bots drifted to Player A after a tie | `max()` on a tie always picks the first label | Follow only a clear leader |
| Bot said "still think player C" while being C | Third-person lines used when backing itself | First-person versions |
| Both bots sent the same line seconds apart | Repeat check ran before the typing delay | Check again just before sending |
| 28% of replies faster than a person could type | Bot switched to the newest message without reading it | Wait until it could have been read |
| Bots ignored "B what do you think?" | Only "player B" was recognised | Bare/lowercase letters, "@B" too |
| Bot could send an empty message | "?" lost its "?" in the humanizer | Never send an empty message |
| `pytest` failed inside Docker | `app` not on the path; config not next to the code | `pytest.ini` + `CONFIG_PATH` |
| 502 after recreating the backend container | nginx resolved `backend` once at startup | Resolve through Docker DNS per request |

</details>

## How it was made

Built with AI coding agents, as the brief encourages: **Claude Opus 5.5** in the Claude app (first build) and in **Claude Code** (testing, simulations, research, fixes and the redesign). Every prompt is in [`ai_prompts.md`](ai_prompts.md), with the exact model and tool.

**Background:** Empirica (Almaatouq et al., 2021) for the server-driven game loop; Deliberate Lab (Google DeepMind, 2025) for LLM agents as participants; Ishowo-Oloko et al. (2019) and Jiang et al. (CHM, 2025) on hidden bot identity; *Time to Talk* (Eckhaus et al., 2025) for when-to-speak timing; *Human or Not?* (Jannai et al., 2023) and Jones & Bergen (2023-2025) on what gives bots away; Kalman et al. (2006) on heavy-tailed reply times.
