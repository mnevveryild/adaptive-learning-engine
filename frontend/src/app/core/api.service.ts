import { Injectable, inject } from '@angular/core';
import { HttpClient } from '@angular/common/http';
import { Observable } from 'rxjs';

import { DayContent, Unit } from './models';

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
}
