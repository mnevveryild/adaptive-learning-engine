from app.schemas.curriculum import LearnerProfile, Unit
from app.services.speaking_prompt import MAX_WORDS, build_speaking_prompt

UNIT = Unit(id="travel", title="Travel and Holidays", grammar_topic="will vs. going to")
LEARNER = LearnerProfile(level="B1", feedback_language="tr")


def test_prompt_contains_level_topic_and_grammar_focus() -> None:
    session = build_speaking_prompt(UNIT, LEARNER)

    assert "B1" in session.prompt
    assert "Travel and Holidays" in session.prompt
    assert "will vs. going to" in session.prompt
    assert session.duration_minutes == 30
    assert "30-minute" in session.prompt


def test_feedback_language_follows_learner_setting() -> None:
    turkish = build_speaking_prompt(UNIT, LEARNER)
    english = build_speaking_prompt(UNIT, LearnerProfile(level="B1", feedback_language="en"))

    assert "explanations in Turkish" in turkish.prompt
    assert "explanations in English" in english.prompt


def test_day_1_words_are_listed_in_the_prompt() -> None:
    session = build_speaking_prompt(UNIT, LEARNER, ["passport", "luggage"])

    assert session.words == ["passport", "luggage"]
    assert "passport, luggage" in session.prompt


def test_without_words_the_word_line_is_left_out() -> None:
    session = build_speaking_prompt(UNIT, LEARNER)

    assert session.words == []
    assert "Words I learned" not in session.prompt


def test_words_are_deduplicated_trimmed_and_limited() -> None:
    many = [f"word{i}" for i in range(20)]
    session = build_speaking_prompt(UNIT, LEARNER, [" passport ", "Passport", "", *many])

    assert session.words[0] == "passport"
    assert session.words.count("passport") == 1
    assert len(session.words) == MAX_WORDS


def test_same_input_gives_same_prompt() -> None:
    assert build_speaking_prompt(UNIT, LEARNER, ["a"]) == build_speaking_prompt(
        UNIT, LEARNER, ["a"]
    )
