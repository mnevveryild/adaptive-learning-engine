import { Component, computed, input, output } from '@angular/core';

import { WritingEvaluation } from '../core/models';
import { RichText } from '../core/rich-text';

@Component({
  selector: 'app-writing-result',
  imports: [RichText],
  templateUrl: './writing-result.html',
  styleUrl: './writing-result.css'
})
export class WritingResult {
  readonly evaluation = input.required<WritingEvaluation>();
  readonly edit = output<void>();

  protected readonly criteria = computed(() => {
    const scores = this.evaluation().review.scores;
    return [
      { name: 'Task achievement', ...scores.task_achievement },
      { name: 'Grammar', ...scores.grammar },
      { name: 'Vocabulary', ...scores.vocabulary },
      { name: 'Organization', ...scores.organization }
    ];
  });
}
