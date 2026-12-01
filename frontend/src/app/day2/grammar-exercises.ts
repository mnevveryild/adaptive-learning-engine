import { HttpErrorResponse } from '@angular/common/http';
import { Component, inject, input, signal } from '@angular/core';

import { ApiService } from '../core/api.service';
import { fill, withValueAt } from '../core/answers';
import { errorMessage } from '../core/errors';
import { GrammarExercise, GrammarResult } from '../core/models';
import { RichText } from '../core/rich-text';
import { ScoreBanner } from '../core/score-banner';

@Component({
  selector: 'app-grammar-exercises',
  imports: [RichText, ScoreBanner],
  templateUrl: './grammar-exercises.html',
  styleUrl: './grammar-exercises.css'
})
export class GrammarExercises {
  readonly unitId = input.required<string>();
  readonly exercises = input.required<GrammarExercise[]>();

  protected readonly answers = signal<(string | null)[]>([]);
  protected readonly result = signal<GrammarResult | null>(null);
  protected readonly submitting = signal(false);
  protected readonly error = signal<string | null>(null);

  private readonly api = inject(ApiService);

  protected setAnswer(index: number, value: string): void {
    const trimmed = value.trim();
    this.answers.update((current) => withValueAt(current, index, trimmed === '' ? null : trimmed));
  }

  protected setText(index: number, event: Event): void {
    this.setAnswer(index, (event.target as HTMLInputElement).value);
  }

  protected submit(): void {
    this.submitting.set(true);
    this.error.set(null);
    this.api
      .gradeGrammar(this.unitId(), fill(this.answers(), this.exercises().length))
      .subscribe({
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
    this.answers.set([]);
    this.result.set(null);
  }
}
