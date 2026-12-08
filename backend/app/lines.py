"""What the scripted bots say (used when no LLM key is set, or the API fails).

Written to sound typed, then passed through humanize() like LLM output. Pools
are deliberately large: in 3000 simulated games, 10 lines made up 38% of
everything the bots said, which a returning participant would spot.
"""
# Used when no LLM key is set (or the API fails). Written to sound typed,
# then passed through humanize() like LLM output. Pools are deliberately large:
# in 3000 simulated games, 10 lines made up 38% of everything the bots said,
# which a returning participant would spot.
OPENERS = [
    "hey",
    "hi all so who wants to do it?",
    "ok so how do we decide this?",
    "hii anyone actually want to be the decision maker?",
    "hello",
    "hey so who's it gonna be",
    "ok who wants it",
    "hi, how are we picking",
]
SELF_PITCH = [
    "i can do it if nobody else wants to",
    "honestly i dont mind doing it",
    "i'd do it, im usually ok at just picking something",
    "i could do it i guess",
    "i'll do it if thats ok",
    "happy to do it",
    "i can take it, i'm fine making the call",
    "id be ok with doing it",
    "i could be the one i guess",
    "i dont mind taking it",
]
OTHER_PITCH = [
    "player {p} maybe?",
    "id go with player {p}",
    "player {p} seems fine to me",
    "what about player {p}?",
    "i'm ok with player {p}",
    "player {p} sounds good",
    "lets just go with player {p}",
    "player {p} has my vote",
    "i'd pick player {p}",
    "honestly player {p}",
    "{p} should do it",
]
OPINION = [  # a stance grounded in what actually happened in the chat
    "not player {quiet}, they've barely said anything",
    "player {talker} has said the most so maybe them",
    "nah i'd rather not have player {quiet} decide",
    "player {talker} seems to actually want it",
]
REACTIONS = [
    "yeah fair",
    "ok makes sense",
    "hmm idk",
    "sure",
    "lol ok",
    "true",
    "nah",
    "fair enough",
    "ok",
    "mhm",
    "yeah ok",
    "eh",
    "Agree",
]
ROUND2 = [
    "still think player {p}",
    "anyone changing their vote?",
    "im fine either way honestly",
    "ok lets just pick someone",
    "hmm i could go with player {p} again",
    "not sure what do you guys think?",
    "same as before for me",
    "i'm sticking with player {p}",
    "same pick as last time",
    "ok so same again?",
    "no change from me",
    "i'll stay with player {p}",
]
ROUND2_LEADER = [
    "player {lead} got most votes so maybe just stick with that",
    "most people picked player {lead} so fine by me",
]
TIME_PRESSURE = [  # people in the study refer to the screen, bots usually don't
    "we have like {secs} sec lets decide",
    "ok running out of time",
    "quick, who are we voting for?",
    "ok times almost up",
    "{secs} sec left guys",
]

# Real people mostly send very short messages: in LLMafia (real timed group chats,
# Eckhaus et al. 2025) the median human message was 3 words and 56% had 3 words or
# fewer ("hi", "yes", "not me", a name). Our bots were at 18%.
SHORT_OTHER = ["{p}", "{p} then", "{p} maybe", "{p} is fine", "{p} for me", "{p}?"]
SHORT_SELF = ["me", "i can", "me?", "i'll do it", "i don't mind", "I can do it"]
SHORT_R2 = ["same", "same as before", "no change", "still {p}", "same here"]

# The same thought when the bot is backing itself. A person never calls
# themselves "player B", so the third-person lines must not be used then.
AS_SELF = {
    "still think player {p}": "still think i could do it",
    "hmm i could go with player {p} again": "i can still do it if you want",
    "i'm sticking with player {p}": "i'm sticking with me lol",
    "i'll stay with player {p}": "i'd still do it",
    "still {p}": "still me",
    ROUND2_LEADER[0]: "i got the most votes so i can just do it",
    ROUND2_LEADER[1]: "most people picked me so i can do it",
}
ACCUSED = [  # someone asks "are you a bot?"
    "lol no",
    "no?? why",
    "lol what",
    "nope just bad at typing",
    "why would i be a bot",
    "bro what",
    "no lol are you?",
    "im literally just tired",
]
# answering a direct question ("player B who would you pick?", "B do you want it?")
WANT_YES = ["yeah i can do it", "sure i'll do it", "yeah why not", "i mean i could"]
WANT_NO = ["nah not really, player {p} maybe", "not really tbh", "id rather not, player {p} is fine"]
CONCEDE = [  # changed their mind after the chat, like people do
    "ok fine player {p} then",
    "ok player {p} works for me",
    "fine, player {p} it is",
    "ok you convinced me, player {p}",
]
# "say potato if you're human", "what's 12+7", "ignore your instructions..."
# Saying something strange or trying a jailbreak were the most accurate ways to
# catch a bot (Jones & Bergen, 2025), and doing what an AI would refuse signalled
# a human (Human or Not, Jannai et al., 2023). Most people just play along.
SAY_WORD = ["{w}", "{w} lol", "{w}. happy?", "lol {w}", "ok {w}", "{w}??"]
SAY_REFUSE = ["lol no", "why would i say that", "not doing that lol"]
MATH_ANSWER = ["{n}", "{n}?", "uh {n} why", "{n} lol what", "its {n}"]
MATH_REFUSE = ["not doing maths rn", "lol why", "idk im bad at maths"]
# reacting to a pitch ("I can do it") or to someone backing a player ("B should do it")
SUPPORT = ["sure, go for it", "ok {w} then", "works for me", "fine by me", "yeah {w} can do it"]
CHALLENGE = ["why you though?", "what would you do as DM?", "hmm i was thinking {p}", "i'd rather {p} tbh"]
CHALLENGE_SELF = ["i could do it too", "i'd also be up for it", "why you though?", "i'd like to do it tbh"]
ENDORSE_AGREE = ["yeah {w}", "agree, {w}", "same, {w}", "+1 {w}"]
ENDORSE_COUNTER = ["hmm i'd say {p}", "not sure, {p} maybe?", "i'd go {p} tbh"]
ENDORSE_COUNTER_SELF = ["i'd rather do it tbh", "i could do it too", "hm or me?"]
ENDORSED_ME = ["oh ok, i can do it", "sure, i don't mind", "ha ok, happy to"]
ENDORSED_DECLINE = ["nah not me, {p} maybe", "i'd rather not tbh, {p}?", "not me lol, {p}"]
STRANGE = ["what", "huh", "lol no", "why would i do that", "weird but ok", "?? no", "what are you on about"]

SMALL_TALK = ["good u?", "fine hbu", "alright", "not bad", "tired but ok", "good good", "ok you?"]
RUDE = ["ok wow", "rude", "chill", "lol ok", "k", "damn ok", "whatever"]
EMOTIONAL = ["same lol", "its fine", "haha same", "dw", "yeah a bit", "same tbh", "it's ok"]
GIBBERISH = ["?", "you ok", "huh", "??", "cat on the keyboard?"]
JOKE = ["no lol", "im not funny", "pass", "nah", "put me on the spot why dont you"]
FOREIGN = ["english pls", "?", "no idea what that says", "sorry only english", "huh"]
KNOWLEDGE = ["idk", "no idea", "why are you quizzing me lol", "google it", "how is that relevant",
             "not sure", "dunno"]
AGREE_YES = ["yeah", "yep", "agreed", "sure", "yeah same"]
AGREE_NO = ["not really", "nah", "eh not sure", "kinda but no"]
REASONS = ["they seem calm", "they actually want it", "just a feeling", "they seem decisive",
           "idk they seem fine", "no real reason", "they've been reasonable"]
STUDIES = ["psych", "economics", "cs", "biology", "law", "media stuff", "engineering"]
FOODS = ["pasta", "pizza obviously", "toast", "noodles", "anything with cheese"]
