from app.schemas.curriculum import FeedbackLanguage, LearnerProfile, Unit
from app.schemas.speaking import SpeakingSession

PROMPT_VERSION = "speaking-prompt-v1"
SESSION_MINUTES = 30
MAX_WORDS = 10

FEEDBACK_LANGUAGE_NAMES = {
    FeedbackLanguage.TURKISH: "Turkish",
    FeedbackLanguage.ENGLISH: "English",
}

TEMPLATE = """\
You are a friendly English speaking partner and tutor. We will have a {minutes}-minute \
spoken practice session. I am a {level} (CEFR) learner.

Session topic: {topic}
Grammar focus: {grammar}
{words_block}
How to run the session:
1. Warm-up (about 3 minutes): greet me and ask easy questions about the topic.
2. Main conversation (about 17 minutes): talk with me about the topic. Ask one question \
at a time and let me speak most of the time. Try to make me use the grammar focus.
3. Mini role-play (about 5 minutes): act out a short real-life situation connected to the \
topic. You play the other person.
4. Wrap-up (about 5 minutes): give me feedback on the whole session.

Language rules:
- Speak clearly and a little slowly, with simple vocabulary that fits {level}.
- Reply in English. Keep your turns short (1-3 sentences), then ask me something.
- If I get stuck, give me a hint or a simpler question instead of the answer.

Correction style:
- Do not interrupt me for small mistakes. Keep the conversation flowing.
- When I make a mistake, repeat my sentence correctly once, naturally, and move on.
- Secretly keep a list of my 5 most important mistakes during the session.
- In the wrap-up, tell me those mistakes with the corrected sentences, then give me \
2 things I did well. Write the feedback explanations in {feedback_language}, but keep the \
example sentences in English.

Start the session now with the warm-up.\
"""


def build_speaking_prompt(
    unit: Unit, learner: LearnerProfile, vocabulary_words: list[str] | None = None
) -> SpeakingSession:
    """Builds the Day 6 prompt with plain code: the same input always gives the same text."""
    words = _clean_words(vocabulary_words or [])
    prompt = TEMPLATE.format(
        minutes=SESSION_MINUTES,
        level=learner.level.value,
        topic=unit.title,
        grammar=unit.grammar_topic,
        words_block=_words_block(words),
        feedback_language=FEEDBACK_LANGUAGE_NAMES[learner.feedback_language],
    )
    return SpeakingSession(
        duration_minutes=SESSION_MINUTES,
        topic=unit.title,
        grammar_focus=unit.grammar_topic,
        words=words,
        prompt=prompt,
    )


def _clean_words(words: list[str]) -> list[str]:
    seen: set[str] = set()
    cleaned: list[str] = []
    for word in words:
        word = word.strip()
        if word and word.lower() not in seen:
            seen.add(word.lower())
            cleaned.append(word)
    return cleaned[:MAX_WORDS]


def _words_block(words: list[str]) -> str:
    if not words:
        return ""
    return (
        f"Words I learned this week (encourage me to use them): {', '.join(words)}\n"
    )
