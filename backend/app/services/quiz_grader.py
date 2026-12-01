from app.schemas.quiz import QuestionResult, QuizAnswers, QuizResult, VocabularyQuiz
from app.services.vocabulary_generator import normalize_word


def grade_vocabulary_quiz(quiz: VocabularyQuiz, answers: QuizAnswers) -> QuizResult:
    results: list[QuestionResult] = []

    for pair in quiz.matching:
        given = answers.matching.get(pair.english)
        results.append(
            QuestionResult(
                section="matching",
                question=pair.english,
                given_answer=given,
                correct_answer=pair.turkish,
                is_correct=given is not None and given.strip() == pair.turkish.strip(),
            )
        )

    for index, question in enumerate(quiz.multiple_choice):
        given = _answer_at(answers.multiple_choice, index)
        results.append(
            QuestionResult(
                section="multiple_choice",
                question=question.prompt,
                given_answer=given,
                correct_answer=question.answer,
                is_correct=given == question.answer,
            )
        )

    for index, question in enumerate(quiz.fill_in_blank):
        given = _answer_at(answers.fill_in_blank, index)
        results.append(
            QuestionResult(
                section="fill_in_blank",
                question=question.sentence,
                given_answer=given,
                correct_answer=question.answer,
                is_correct=given is not None
                and normalize_word(given) == normalize_word(question.answer),
            )
        )

    score = sum(result.is_correct for result in results)
    return QuizResult(score=score, total=len(results), results=results)


def _answer_at(answers: list[str | None], index: int) -> str | None:
    return answers[index] if index < len(answers) else None