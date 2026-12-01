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
