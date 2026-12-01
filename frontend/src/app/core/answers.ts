// Helpers for answer lists: one slot per question, null = not answered yet.

export function withValueAt<T>(list: (T | null)[], index: number, value: T | null): (T | null)[] {
  const next = fill(list, Math.max(list.length, index + 1));
  next[index] = value;
  return next;
}

/** A list of exactly `length` items: missing answers become null (unanswered). */
export function fill<T>(list: (T | null)[], length: number): (T | null)[] {
  return Array.from({ length }, (_, index) => list[index] ?? null);
}
