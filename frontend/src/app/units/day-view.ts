import { HttpErrorResponse } from '@angular/common/http';
import { Component, effect, inject, input, signal } from '@angular/core';

import { ApiService } from '../core/api.service';
import { errorMessage } from '../core/errors';
import {
  Day1Payload,
  Day2Payload,
  DayContent,
  ResourceList,
  SpeakingSession,
  WritingTask
} from '../core/models';
import { VocabularyDay } from '../day1/vocabulary-day';
import { GrammarDay } from '../day2/grammar-day';
import { ResourcesDay } from '../day3/resources-day';
import { WritingDay } from '../day5/writing-day';
import { SpeakingDay } from '../day6/speaking-day';

/** Loads one day of one unit and shows the screen of that day. */
@Component({
  selector: 'app-day-view',
  imports: [VocabularyDay, GrammarDay, ResourcesDay, WritingDay, SpeakingDay],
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

  protected day1(content: DayContent): Day1Payload {
    return content.payload as unknown as Day1Payload;
  }

  protected day2(content: DayContent): Day2Payload {
    return content.payload as unknown as Day2Payload;
  }

  protected resources(content: DayContent): ResourceList {
    return content.payload as unknown as ResourceList;
  }

  protected writing(content: DayContent): WritingTask {
    return content.payload as unknown as WritingTask;
  }

  protected speaking(content: DayContent): SpeakingSession {
    return content.payload as unknown as SpeakingSession;
  }
}
