# AI Usage Log

## Tools and models

| Tool | Model | Used for |
|---|---|---|
| Claude app (mobile, chat + voice mode), with Claude's built-in coding workspace | **Claude Opus 5.5** (`claude-opus-5-5`) | Understanding the task, research, writing all code, tests, Docker setup and docs |
| Claude Code (CLI on my Windows laptop, partly driven from my phone via Remote Control) | **Claude Opus 5.5** (`claude-opus-5-5`) | Running and testing the app in Docker, simulating games to find bot bugs, research, fixes, README update |

Claude Code also started one web-fetch sub-agent to read two papers (Jones & Bergen 2025, Jannai et al. 2023). Data used (not an AI tool): the MIT-licensed LLMafia dataset from Hugging Face.

## How I worked with the AI

1. I first asked it to explain the task until I understood the actual goal: a chat-and-vote experiment platform, not a "most human chatbot" contest.
2. I asked it to research related work (CHM papers, experiment platforms like Empirica and Deliberate Lab, gamification studies) and to use an existing design theme instead of inventing one.
3. I gave it the hiring email so it would follow the "minimal, clean architecture, working core flow" guidance.
4. I steered the AI-agent design with my own observations of what makes bots easy to spot. This led to `humanize.py`, personas and the timing rules.
5. It tested its own work: 28 backend tests including full simulated games, and screenshots of every frontend screen. Bugs found that way are listed in the README ("Issues found while building").
6. Back on my laptop I had Claude Code run it in Docker (with resource limits so it wouldn't slow my PC) and play games against the bots. I then asked it to run 1000, then 3000 simulated games and 2000 different test questions to find patterns that give the bots away, and to fix them one by one with before/after numbers.
7. I pushed it to check real data (Hugging Face) instead of trusting assumptions. Real chats showed people capitalise about half their messages and rarely use slang, the opposite of what the bots did.
8. I corrected it where its ideas would look fake to a real participant: bots replied to everything and too systematically, so I asked for more silence and AFK moments; then it made bots say "sorry was afk", which I rejected as too obvious.
9. Finally I had it re-read the assessment and the hiring email and tidy up for them: split the bot code into clear modules, fix a demo-breaking nginx bug, update this log and the README.
10. I pushed back on the UI twice. The brief is mainly the app, so I had it research fast-paced voting games (Among Us meetings, Kahoot, Jackbox) and redesign for a one-minute round: quick replies, a ring timer, live "voted" stamps, a pick-then-lock vote and vote tokens, in calm muted colours instead of loud ones.
11. I play-tested it myself and rejected two things: the game look ("kids design") and slow, passive bots. So it became a plain, technical research-tool UI, and the bots were tuned to reply in about 3 seconds and react to what's said. After reading the job posting I also had it add a telemetry `events` log (phase changes, latencies), since behavioural logging is part of the role.

## All prompts (verbatim, in order)

Prompts marked *(voice)* were spoken in voice mode and transcribed automatically, so they are kept exactly as transcribed.

1. *(file attached: technical-assessment-multi-participant-human-ai-experiment-platform-v4.md)*
   > wtf I need to do?

2. > Right, so can I use like APIs or what? Or only local models?

3. *(voice)*
   > Wait, so can you explain it more easily? Like, what should I do here? I need to make a AI chatbot, and people will test it, and uh, the best one wins. The one that acts very human wins. Is that it?

4. *(voice)*
   > Ah, so all I'm doing is like three players talking and voting, and uh, AI bots. What will AI bots do?

5. *(voice)*
   > Ah, ah, okay, okay. You have to find the imposter, like kind of thing.

6. *(voice)*
   > I have no freaking clue what you're talking about now.

7. *(voice)*
   > So I only need to build bot app, chat and vote app. That's it, or uh, should I need to build the bots too?

8. *(voice)*
   > Uh, so okay, okay, okay, got it. So I need to build an app where like three players are there, and uh, three players pick a leader in one minute, and they do some testing and shit, and uh, the users figure out and argue, and uh, just like bot some shit.

9. *(voice)*
   > Yo, so how many?

10. *(voice)*
    > Oh, so I need to make an app.

11. *(voice)*
    > Okay, wait, wait, wait, wait. Can you do it like from here? Because I don't have my laptop right now.

12. *(voice)*
    > Yeah, I use everything that GitHub told me, the config file told you.

13. *(voice)*
    > Research bit. Research very shit, like crazy.

14. > research about everything, use the config file requirements that everything told, and make sure you research about research articles during test and the inspiration for this. I think there are like other things which I have done before this. Also research on that, research on gamification, research on how to make it pretty and not very AI Claude thing. Pick a good theme from online. Don't make your own decisions on design. And also I'll attach an email so you can do your thing. The email that is sent by the Max Planck.

15. *(file attached: the CHM invitation email as a PDF, no text)*

16. > So I think the easy identification of the AI bots are like they use punctuation, grammar, and they talk too much, They know everything. They don't act dumb. They don't make any mistakes. They don't have any tone. Like there is a repetition of pattern. There's no like clear speech, direct, and sometimes humor. Not too much humor, Actual humor based on the situation. Repetitive humor. There's like a flow to it for a human conversation. I don't think AI does that, and I think we need to change that. Yes, sir.

17. *(voice, cut off)*
    > Not,

18. > How can I use it

19. > Can you deploy on vercel?

20. > OK, make sure there's no like punctuation for the AI box but there's like a slight punctuation like cause nobody uses commas. They use it very rarely when they typing in one minute and for sometimes? I needed but not very yeah? I already needed. I think I think every player uses? And! Maybe but there shouldn't be a pattern because once the people figure out AI chat, what is that then they're like yeah yeah from the last result they did so we should eliminate that and also show me the architecture, flow and all that shit so I can understand the model better so I can explain to the max blank guys and yep.

21. > Yeah, but I need to understand like how it works like, can you generate a video or some shit and also I feel like when I chat with an AI they're like they seem to like ask too many questions does get out of topic easily and also like what do you call it? I don't know how to say it but yeah, they reply too quick or too slow and that's like there isn't like correct thing and they reply for everything maybe sometimes just like everything same order like after player one and it doesn't think like act like a human no human behave you know maybe we can research a bit more on that and maybe make some changes yeah but also like I need to understand how this works so I can get get an interview like quick tomorrow

22. > Yeah, only research on like group chats or AI identifiers or some shit. Maybe Discord, like reviews, and like people who found out it was a bot, and the people who didn't find out it was a bot, what worked for them. Just keep in mind and make changes accordingly.

### Claude Code on my laptop (continued, in order)

Prompts 23-25 were about my laptop, not the project; they are kept so the log is complete.

23. > Hi can you kill all apps running rn and keep only current cmd open thank you

24. > Close explorer tooo

25. > Low brightness to minimum u can

26. *(file attached: hai-experiment.zip, the project from the Claude app)*
    > Create a new folder and test this pls

27. > I don't have any llm api
    > U can run docker but nothing that can throttle my pc

28. > Run 1000 test and see log and see wt is happening

29. > Fix the bug and run 3000 test with actually convos and thing and recognize and patterns and more bugs or how to improve the model

30. > Research and fix

31. > Check hugging face too

32. > Do 2000 questions of diff and see changes and like ai identifiers and stuff

33. > Also, I feel like order can be a bit different, because I think sometimes the bot or like replies everything, even like when you send a message, they reply everything. There's nothing like no output situation, and the order can be a bit systematic. I think there should be enough chaos and sometimes inactive AFK kind of things, maybe. Because the AI bots are like more chatty.

34. *(files attached: the hiring email as a PDF and the assessment brief `technical-assessment-multi-participant-human-ai-experiment-platform-v4.md`)*
    > Yeah, I don't think sorry was AFK would be a part of the test. You know it's too obvious you wouldn't say if you're AFK like

35. > Can u deploy so I can test it

36. > Pls read doc I sent u and make changes accordingly

37. > I'm outside and using Claude remote control
    > Deploy it to vercel pls

38. *(files attached again: the assessment brief and the hiring email PDF)*
    > Ew I hate the thing doesn't look good effort read all this and make changes wth
    > Wait, I think the task is supposed to make an app, that's it, or we should make a bot too.

39. *(my answers to Claude Code's two multiple-choice questions)*
    > Bots: Keep bots, focus on app
    > Look: Bold game style

40. > I think the UI is pretty shit, and like it's not very gamification kind of thing. It's not very quick and fast as fuck, because you only have 1 minute, and like voting system kind of sucks. UI is pretty bad, and also like yeah, everything can be a bit better. Research more maybe.
    > https://github.com/realstrawhat/daypass also push it to get up in this format and also make a video with audio explanation so I can just get the reference yeah with all your speech by the way with good animation and stuff high-end everything high-end
    > GitHub push
    > Oh, the colors are too poppy and looks shit.

41. *(link to the job posting on the TU Berlin job portal)*
    > read this btw just incase
    > Yo, I want like a very technical and straight to point design, not like very gaming design. I just want good design, not shit design. That's very professional and shit. This is like kids design.
    > I think the bot's logic is like too much. They're like very slow at replying. I don't know why. Not sure. Because they're like super dumb. It's not even like a good conversation.
    > make a detailed video explaining everything so I can be prepared for the interview, like A to Z, you know. Even if they ask me everything, I should know. So make a video explaining everything, detailed video with voiceover and everything stuff, and give it to me.
    > Yo, I think the remote control is running on mobile data, so don't use much mobile data, please. I mean Wi-Fi hotspot.

42. > Contours after limit reset lol

43. > where is video location

44. > where is dir of this project btw

45. > wait is there any  virus runnig on my pc? why my camera turned on real quick ?????

46. > dw im on wifi rn dw about data

47. > is everything can i submit it today??/

48. > GitHub and make a slide so I can use it for interview.

49. > do it fast pls

50. > continue

<!-- Keep adding every new prompt below, including ones from other tools. -->
