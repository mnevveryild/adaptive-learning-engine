import { Component, input } from '@angular/core';

import { Day2Payload } from '../core/models';
import { RichText } from '../core/rich-text';
import { GrammarExercises } from './grammar-exercises';

@Component({
  selector: 'app-grammar-day',
  imports: [GrammarExercises, RichText],
  templateUrl: './grammar-day.html',
  styleUrl: './grammar-day.css'
})
export class GrammarDay {
  readonly unitId = input.required<string>();
  readonly payload = input.required<Day2Payload>();
}
