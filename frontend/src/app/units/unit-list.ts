import { Component, inject, signal } from '@angular/core';
import { RouterLink } from '@angular/router';

import { ApiService } from '../core/api.service';
import { Unit } from '../core/models';

@Component({
  selector: 'app-unit-list',
  imports: [RouterLink],
  templateUrl: './unit-list.html',
  styleUrl: './unit-list.css'
})
export class UnitList {
  protected readonly units = signal<Unit[]>([]);
  protected readonly loading = signal(true);
  protected readonly failed = signal(false);

  constructor() {
    inject(ApiService)
      .units()
      .subscribe({
        next: (units) => {
          this.units.set(units);
          this.loading.set(false);
        },
        error: () => {
          this.failed.set(true);
          this.loading.set(false);
        }
      });
  }
}
