import { HttpErrorResponse } from '@angular/common/http';
import { Component, computed, inject, input, signal } from '@angular/core';

import { ApiService } from '../core/api.service';
import { errorMessage } from '../core/errors';
import { WritingEvaluation, WritingTask } from '../core/models';
import { countWords } from '../core/words';
import { WritingResult } from './writing-result';

// The backend rejects texts shorter than this or longer than MAX_CHARS.
const MIN_CHARS = 20;
const MAX_CHARS = 4000;

@Component({
  selector: 'app-writing-day',
  imports: [WritingResult],
  templateUrl: './writing-day.html',
  styleUrl: './writing-day.css'
})
export class WritingDay {
  readonly unitId = input.required<string>();
  readonly payload = input.required<WritingTask>();

  protected readonly maxChars = MAX_CHARS;
  protected readonly text = signal('');
  protected readonly evaluation = signal<WritingEvaluation | null>(null);
  protected readonly submitting = signal(false);
  protected readonly error = signal<string | null>(null);

  protected readonly wordCount = computed(() => countWords(this.text()));
  // The limit is only a guide: the student can still send a text that is too short or long.
  protected readonly limitStatus = computed(() => {
    const { min_words, max_words } = this.payload().word_limit;
    const count = this.wordCount();
    return count < min_words ? 'short' : count > max_words ? 'long' : 'ok';
  });
  protected readonly canSubmit = computed(
    () => this.text().trim().length >= MIN_CHARS && !this.submitting()
  );

  private readonly api = inject(ApiService);

  protected setText(event: Event): void {
    this.text.set((event.target as HTMLTextAreaElement).value);
  }

  protected submit(): void {
    this.submitting.set(true);
    this.error.set(null);
    this.api.evaluateWriting(this.unitId(), this.text().trim()).subscribe({
      next: (evaluation) => {
        this.evaluation.set(evaluation);
        this.submitting.set(false);
      },
      error: (error: HttpErrorResponse) => {
        this.error.set(errorMessage(error));
        this.submitting.set(false);
      }
    });
  }

  /** Back to the text box. The text stays, so the student can improve it. */
  protected edit(): void {
    this.evaluation.set(null);
  }
}
