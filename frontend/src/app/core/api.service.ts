import { Injectable, inject } from '@angular/core';
import { HttpClient, HttpParams } from '@angular/common/http';
import { Observable } from 'rxjs';

import {
  DayContent,
  GrammarResult,
  Mistake,
  MistakeSource,
  QuizAnswers,
  QuizResult,
  SentenceFeedback,
  Unit,
  WritingEvaluation
} from './models';

const API = '/api/v1';

/** The only place that knows the backend URLs. */
@Injectable({ providedIn: 'root' })
export class ApiService {
  private readonly http = inject(HttpClient);

  units(): Observable<Unit[]> {
    return this.http.get<Unit[]>(`${API}/units`);
  }

  unit(id: string): Observable<Unit> {
    return this.http.get<Unit>(`${API}/units/${encodeURIComponent(id)}`);
  }

  day(unitId: string, day: number): Observable<DayContent> {
    return this.http.get<DayContent>(`${API}/units/${encodeURIComponent(unitId)}/days/${day}`);
  }

  gradeQuiz(unitId: string, answers: QuizAnswers): Observable<QuizResult> {
    return this.http.post<QuizResult>(
      `${API}/units/${encodeURIComponent(unitId)}/days/1/quiz/grade`,
      answers
    );
  }

  gradeGrammar(unitId: string, answers: (string | null)[]): Observable<GrammarResult> {
    return this.http.post<GrammarResult>(
      `${API}/units/${encodeURIComponent(unitId)}/days/2/exercises/grade`,
      { answers }
    );
  }

  evaluateWriting(unitId: string, text: string): Observable<WritingEvaluation> {
    return this.http.post<WritingEvaluation>(
      `${API}/units/${encodeURIComponent(unitId)}/days/5/evaluate`,
      { text }
    );
  }

  mistakes(filters: { unitId?: string; source?: MistakeSource }): Observable<Mistake[]> {
    // Only filters that are set go into the address.
    let params = new HttpParams();
    if (filters.unitId) {
      params = params.set('unit_id', filters.unitId);
    }
    if (filters.source) {
      params = params.set('source', filters.source);
    }
    return this.http.get<Mistake[]>(`${API}/mistakes`, { params });
  }

  checkSentence(sentence: string): Observable<SentenceFeedback> {
    return this.http.post<SentenceFeedback>(`${API}/feedback/sentence`, { sentence });
  }
}
