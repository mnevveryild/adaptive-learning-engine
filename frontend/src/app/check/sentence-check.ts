import { HttpErrorResponse } from '@angular/common/http';
import { Component, computed, inject, signal } from '@angular/core';

import { ApiService } from '../core/api.service';
import { errorMessage } from '../core/errors';
import { IssueList } from '../core/issue-list';
import { SentenceFeedback } from '../core/models';

// The backend accepts 1-300 characters.
const MAX_CHARS = 300;

@Component({
  selector: 'app-sentence-check',
  imports: [IssueList],
  templateUrl: './sentence-check.html',
  styleUrl: './sentence-check.css'
})
export class SentenceCheck {
  protected readonly maxChars = MAX_CHARS;
  protected readonly sentence = signal('');
  protected readonly feedback = signal<SentenceFeedback | null>(null);
  protected readonly submitting = signal(false);
  protected readonly error = signal<string | null>(null);

  protected readonly canSubmit = computed(
    () => this.sentence().trim().length > 0 && !this.submitting()
  );

  private readonly api = inject(ApiService);

  protected setSentence(event: Event): void {
    this.sentence.set((event.target as HTMLTextAreaElement).value);
  }

  protected submit(): void {
    this.submitting.set(true);
    this.error.set(null);
    this.feedback.set(null);
    this.api.checkSentence(this.sentence().trim()).subscribe({
      next: (feedback) => {
        this.feedback.set(feedback);
        this.submitting.set(false);
      },
      error: (error: HttpErrorResponse) => {
        this.error.set(errorMessage(error));
        this.submitting.set(false);
      }
    });
  }
}
