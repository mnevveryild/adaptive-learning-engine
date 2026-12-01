import { Component, input } from '@angular/core';

import { Day1Payload } from '../core/models';
import { VocabularyQuizForm } from './vocabulary-quiz';

@Component({
  selector: 'app-vocabulary-day',
  imports: [VocabularyQuizForm],
  templateUrl: './vocabulary-day.html',
  styleUrl: './vocabulary-day.css'
})
export class VocabularyDay {
  readonly unitId = input.required<string>();
  readonly payload = input.required<Day1Payload>();
}
