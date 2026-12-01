import { Component, computed, input, output } from '@angular/core';

import { IssueList } from '../core/issue-list';
import { WritingEvaluation } from '../core/models';
import { RichText } from '../core/rich-text';
import { ScoreBanner } from '../core/score-banner';

@Component({
  selector: 'app-writing-result',
  imports: [IssueList, RichText, ScoreBanner],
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
