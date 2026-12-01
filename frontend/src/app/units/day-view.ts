import { HttpErrorResponse } from '@angular/common/http';
import { Component, effect, inject, input, signal } from '@angular/core';

import { ApiService } from '../core/api.service';
import { DayContent } from '../core/models';

/** Loads one day of one unit. The real day screens replace the raw JSON in later steps. */
@Component({
  selector: 'app-day-view',
  templateUrl: './day-view.html',
  styleUrl: './day-view.css'
})
export class DayView {
  readonly unitId = input.required<string>();
  readonly day = input.required<number>();

  protected readonly content = signal<DayContent | null>(null);
  protected readonly loading = signal(true);
  protected readonly error = signal<string | null>(null);

  // Bumping this number makes the effect below run again (the "Try again" button).
  private readonly attempt = signal(0);
  private readonly api = inject(ApiService);

  constructor() {
    effect((onCleanup) => {
      this.attempt();
      this.content.set(null);
      this.error.set(null);
      this.loading.set(true);

      // Leaving the tab cancels the request, so a slow answer never shows on another day.
      const subscription = this.api.day(this.unitId(), this.day()).subscribe({
        next: (content) => {
          this.content.set(content);
          this.loading.set(false);
        },
        error: (error: HttpErrorResponse) => {
          this.error.set(errorMessage(error));
          this.loading.set(false);
        }
      });
      onCleanup(() => subscription.unsubscribe());
    });
  }

  protected retry(): void {
    this.attempt.update((n) => n + 1);
  }

  protected json(content: DayContent): string {
    return JSON.stringify(content.payload, null, 2);
  }
}

/** The backend's own message (FastAPI puts it in `detail`) is already written for the user. */
function errorMessage(error: HttpErrorResponse): string {
  if (error.status === 0) {
    return 'The backend is not reachable. Is it running?';
  }
  const detail = error.error?.detail;
  return typeof detail === 'string' ? detail : 'Something went wrong. Please try again.';
}
