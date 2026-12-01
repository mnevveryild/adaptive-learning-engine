import { Component, input } from '@angular/core';

import { SentenceIssue } from './models';
import { RichText } from './rich-text';

/** Shows what is wrong in a text (or only could be better): old text, new text, why. */
@Component({
  selector: 'app-issue-list',
  imports: [RichText],
  templateUrl: './issue-list.html',
  styleUrl: './issue-list.css'
})
export class IssueList {
  readonly issues = input.required<SentenceIssue[]>();
}
