// Shapes of the backend responses (see backend/app/schemas).
export interface Unit {
  id: string;
  title: string;
  grammar_topic: string;
  grammar_units: number[];
}
