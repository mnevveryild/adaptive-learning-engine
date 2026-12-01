// Same rule as count_words() in backend/app/services/writing_service.py, so the live counter
// matches the word count in the evaluation. Keep the two in sync.
const WORD_PATTERN = /[A-Za-z]+(?:['’-][A-Za-z]+)*/g;

export function countWords(text: string): number {
  return text.match(WORD_PATTERN)?.length ?? 0;
}
