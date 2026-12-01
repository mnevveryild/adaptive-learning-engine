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
