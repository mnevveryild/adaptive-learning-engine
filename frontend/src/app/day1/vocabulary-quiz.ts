import { HttpErrorResponse } from '@angular/common/http';
import { Component, computed, inject, input, signal } from '@angular/core';

import { ApiService } from '../core/api.service';
import { errorMessage } from '../core/errors';
import { QuizAnswers, QuizResult, VocabularyQuiz } from '../core/models';

@Component({
  selector: 'app-vocabulary-quiz',
  templateUrl: './vocabulary-quiz.html',
  styleUrl: './vocabulary-quiz.css'
})
export class VocabularyQuizForm {
  readonly unitId = input.required<string>();
  readonly quiz = input.required<VocabularyQuiz>();

  // What the student has chosen or typed so far.
  protected readonly matching = signal<Record<string, string>>({});
  protected readonly choices = signal<(string | null)[]>([]);
  protected readonly blanks = signal<(string | null)[]>([]);

  protected readonly result = signal<QuizResult | null>(null);
  protected readonly submitting = signal(false);
  protected readonly error = signal<string | null>(null);

  // The Turkish meanings are shuffled once, so the pairs are not in the same order.
  protected readonly meanings = computed(() =>
    shuffle(this.quiz().matching.map((pair) => pair.turkish))
  );

  private readonly api = inject(ApiService);

  protected setMatching(english: string, event: Event): void {
    const value = (event.target as HTMLSelectElement).value;
    this.matching.update((current) => {
      const next = { ...current };
      if (value === '') {
        delete next[english]; // "Choose..." means unanswered
      } else {
        next[english] = value;
      }
      return next;
    });
  }

  protected setChoice(index: number, option: string): void {
    this.choices.update((current) => withValueAt(current, index, option));
  }

  protected setBlank(index: number, event: Event): void {
    const value = (event.target as HTMLInputElement).value.trim();
    this.blanks.update((current) => withValueAt(current, index, value === '' ? null : value));
  }

  protected submit(): void {
    const quiz = this.quiz();
    const answers: QuizAnswers = {
      matching: this.matching(),
      multiple_choice: fill(this.choices(), quiz.multiple_choice.length),
      fill_in_blank: fill(this.blanks(), quiz.fill_in_blank.length)
    };

    this.submitting.set(true);
    this.error.set(null);
    this.api.gradeQuiz(this.unitId(), answers).subscribe({
      next: (result) => {
        this.result.set(result);
        this.submitting.set(false);
      },
      error: (error: HttpErrorResponse) => {
        this.error.set(errorMessage(error));
        this.submitting.set(false);
      }
    });
  }

  protected tryAgain(): void {
    this.matching.set({});
    this.choices.set([]);
    this.blanks.set([]);
    this.result.set(null);
  }
}

function withValueAt<T>(list: (T | null)[], index: number, value: T | null): (T | null)[] {
  const next = fill(list, Math.max(list.length, index + 1));
  next[index] = value;
  return next;
}

/** A list of exactly `length` items: missing answers become null (unanswered). */
function fill<T>(list: (T | null)[], length: number): (T | null)[] {
  return Array.from({ length }, (_, index) => list[index] ?? null);
}

function shuffle<T>(items: T[]): T[] {
  const copy = [...items];
  for (let i = copy.length - 1; i > 0; i--) {
    const j = Math.floor(Math.random() * (i + 1));
    [copy[i], copy[j]] = [copy[j], copy[i]];
  }
  return copy;
}
