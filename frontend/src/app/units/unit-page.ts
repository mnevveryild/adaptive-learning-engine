import { HttpErrorResponse } from '@angular/common/http';
import { Component, effect, inject, input, numberAttribute, signal } from '@angular/core';
import { RouterLink, RouterLinkActive } from '@angular/router';

import { ApiService } from '../core/api.service';
import { DAYS } from '../core/days';
import { Unit } from '../core/models';
import { DayView } from './day-view';

@Component({
  selector: 'app-unit-page',
  imports: [RouterLink, RouterLinkActive, DayView],
  templateUrl: './unit-page.html',
  styleUrl: './unit-page.css'
})
export class UnitPage {
  // Both come from the route (/units/:id/days/:day) thanks to withComponentInputBinding().
  readonly id = input.required<string>();
  readonly day = input.required({ transform: numberAttribute });

  protected readonly days = DAYS;
  protected readonly unit = signal<Unit | null>(null);
  protected readonly notFound = signal(false);
  protected readonly failed = signal(false);

  private readonly api = inject(ApiService);

  constructor() {
    effect(() => {
      this.unit.set(null);
      this.notFound.set(false);
      this.failed.set(false);
      this.api.unit(this.id()).subscribe({
        next: (unit) => this.unit.set(unit),
        error: (error: HttpErrorResponse) => {
          // Only a 404 means the unit does not exist; anything else is a loading problem.
          if (error.status === 404) {
            this.notFound.set(true);
          } else {
            this.failed.set(true);
          }
        }
      });
    });
  }
}
