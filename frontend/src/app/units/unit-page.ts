import { Component, effect, inject, input, signal } from '@angular/core';
import { RouterLink } from '@angular/router';

import { ApiService } from '../core/api.service';
import { Unit } from '../core/models';

@Component({
  selector: 'app-unit-page',
  imports: [RouterLink],
  template: `
    <a routerLink="/">&larr; All units</a>

    @if (notFound()) {
      <p class="error">This unit does not exist.</p>
    } @else if (unit(); as unit) {
      <h2>{{ unit.title }}</h2>
      <p>Grammar: {{ unit.grammar_topic }}</p>
    } @else {
      <p>Loading...</p>
    }
  `,
  styles: `
    .error {
      color: #b42318;
    }
  `
})
export class UnitPage {
  // Filled from the route (/units/:id) thanks to withComponentInputBinding().
  readonly id = input.required<string>();

  protected readonly unit = signal<Unit | null>(null);
  protected readonly notFound = signal(false);

  private readonly api = inject(ApiService);

  constructor() {
    effect(() => {
      this.unit.set(null);
      this.notFound.set(false);
      this.api.unit(this.id()).subscribe({
        next: (unit) => this.unit.set(unit),
        error: () => this.notFound.set(true)
      });
    });
  }
}
