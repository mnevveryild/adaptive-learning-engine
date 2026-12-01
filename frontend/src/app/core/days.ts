export interface DayInfo {
  day: number;
  label: string;
  icon: string;
}

export const DAYS: DayInfo[] = [
  { day: 1, label: 'Vocabulary', icon: '📚' },
  { day: 2, label: 'Grammar', icon: '✏️' },
  { day: 3, label: 'Reading', icon: '📖' },
  { day: 4, label: 'Listening', icon: '🎧' },
  { day: 5, label: 'Writing', icon: '✍️' },
  { day: 6, label: 'Speaking', icon: '🎤' }
];
