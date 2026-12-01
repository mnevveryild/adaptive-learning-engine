import { countWords } from './words';

describe('countWords', () => {
  it('counts words, ignoring punctuation and extra spaces', () => {
    expect(countWords('  Next summer,   I am going to visit Izmir!  ')).toBe(8);
  });

  it('counts contractions and hyphenated words as one word', () => {
    expect(countWords("I'm going to a well-known place, isn’t it?")).toBe(8);
  });

  it('does not count numbers or symbols alone', () => {
    expect(countWords('2026 - !!! ...')).toBe(0);
    expect(countWords('')).toBe(0);
  });
});
