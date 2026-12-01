// Shapes of the backend responses (see backend/app/schemas).
export interface Unit {
  id: string;
  title: string;
  grammar_topic: string;
  grammar_units: number[];
}

// GET /units/{unit_id}/days/{day}. The payload shape depends on the day.
export interface DayContent {
  unit_id: string;
  day: number;
  level: string;
  payload: Record<string, unknown>;
  created_at: string;
}

// --- Day 1: vocabulary and quiz (backend/app/schemas/vocabulary.py and quiz.py) ---
export interface VocabularyItem {
  word: string;
  part_of_speech: string;
  definition: string;
  turkish_meaning: string;
  example_sentence: string;
  usage_note: string;
  quiz_sentence: string;
}

export interface MatchingPair {
  english: string;
  turkish: string;
}

export interface MultipleChoiceQuestion {
  prompt: string;
  options: string[];
  answer: string;
}

export interface FillInBlankQuestion {
  sentence: string;
  answer: string;
}

export interface VocabularyQuiz {
  matching: MatchingPair[];
  multiple_choice: MultipleChoiceQuestion[];
  fill_in_blank: FillInBlankQuestion[];
}

export interface Day1Payload {
  vocabulary: { items: VocabularyItem[] };
  quiz: VocabularyQuiz;
}

export interface QuizAnswers {
  matching: Record<string, string>;
  multiple_choice: (string | null)[];
  fill_in_blank: (string | null)[];
}

export interface QuestionResult {
  section: 'matching' | 'multiple_choice' | 'fill_in_blank';
  question: string;
  given_answer: string | null;
  correct_answer: string;
  is_correct: boolean;
}

export interface QuizResult {
  score: number;
  total: number;
  results: QuestionResult[];
}

// --- Day 2: grammar (backend/app/schemas/grammar.py) ---
export type ExerciseType =
  | 'multiple_choice'
  | 'fill_in_blank'
  | 'sentence_transformation'
  | 'error_correction'
  | 'sentence_completion';

export interface GrammarExplanation {
  summary: string;
  rules: string[];
  examples: string[];
}

export interface GrammarExercise {
  type: ExerciseType;
  instruction: string;
  question: string;
  options: string[];
  answer: string;
  explanation: string;
}

export interface Day2Payload {
  topic: string;
  source_units: { number: number; title: string }[];
  lesson: { explanation: GrammarExplanation; exercises: GrammarExercise[] };
}

export interface ExerciseResult {
  index: number;
  type: ExerciseType;
  question: string;
  given_answer: string | null;
  correct_answer: string;
  is_correct: boolean;
  explanation: string;
  feedback: string | null;
}

export interface GrammarResult {
  score: number;
  total: number;
  results: ExerciseResult[];
}

// --- Days 3 and 4: reading and listening resources (backend/app/schemas/resources.py) ---
export interface Resource {
  url: string;
  title: string;
  reason: string;
}

export interface ResourceList {
  skill: 'reading' | 'listening';
  resources: Resource[];
  searches: string[];
}

// --- Day 6: speaking (backend/app/schemas/speaking.py) ---
export interface SpeakingSession {
  duration_minutes: number;
  topic: string;
  grammar_focus: string;
  words: string[];
  prompt: string;
}

// --- Day 5: writing (backend/app/schemas/writing.py and feedback.py) ---
export interface WordLimit {
  min_words: number;
  max_words: number;
}

export interface WritingTask {
  prompt: { title: string; task: string; guiding_questions: string[] };
  grammar_focus: string;
  word_limit: WordLimit;
}

export interface SentenceIssue {
  type: 'error' | 'suggestion';
  category: string;
  original: string;
  correction: string;
  explanation: string;
}

export interface CriterionScore {
  score: number;
  comment: string;
}

export interface WritingReview {
  scores: {
    task_achievement: CriterionScore;
    grammar: CriterionScore;
    vocabulary: CriterionScore;
    organization: CriterionScore;
  };
  grammar_focus_used: boolean;
  grammar_focus_comment: string;
  issues: SentenceIssue[];
  strengths: string[];
  next_steps: string[];
  improved_text: string;
  estimated_level: string;
}

export interface WritingEvaluation {
  word_count: number;
  word_limit: WordLimit;
  within_word_limit: boolean;
  overall_score: number;
  review: WritingReview;
}

// --- Mistake notebook and sentence check (backend/app/schemas/mistakes.py and feedback.py) ---
export type MistakeSource = 'quiz' | 'grammar' | 'sentence' | 'writing';

export interface Mistake {
  id: number;
  source: MistakeSource;
  unit_id: string | null;
  day: number | null;
  question: string;
  given_answer: string;
  correct_answer: string;
  explanation: string | null;
  created_at: string;
}

export interface SentenceFeedback {
  has_errors: boolean;
  corrected_sentence: string;
  issues: SentenceIssue[];
}
