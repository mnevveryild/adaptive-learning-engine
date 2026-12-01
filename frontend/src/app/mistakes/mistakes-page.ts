import { DatePipe } from '@angular/common';
import { Component, effect, inject, signal } from '@angular/core';

import { ApiService } from '../core/api.service';
import { Mistake, MistakeSource, Unit } from '../core/models';
import { RichText } from '../core/rich-text';

const SOURCES: { value: MistakeSource; label: string }[] = [
  { value: 'quiz', label: 'Vocabulary quiz' },
  { value: 'grammar', label: 'Grammar exercises' },
  { value: 'writing', label: 'Writing' },
  { value: 'sentence', label: 'Sentence check' }
];

@Component({
  selector: 'app-mistakes-page',
  imports: [DatePipe, RichText],
  templateUrl: './mistakes-page.html',
  styleUrl: './mistakes-page.css'
})
export class MistakesPage {
  protected readonly sources = SOURCES;
  protected readonly units = signal<Unit[]>([]);

  // '' means "all".
  protected readonly unitFilter = signal('');
  protected readonly sourceFilter = signal<MistakeSource | ''>('');

  protected readonly mistakes = signal<Mistake[]>([]);
  protected readonly loading = signal(true);
  protected readonly failed = signal(false);

  private readonly api = inject(ApiService);

  constructor() {
    // The unit list only fills the filter. If it fails, the mistakes still work.
    this.api.units().subscribe({
      next: (units) => this.units.set(units),
      error: () => this.units.set([])
    });

    // Runs again whenever a filter changes; a newer request cancels the older one.
    effect((onCleanup) => {
      this.loading.set(true);
      this.failed.set(false);
      const subscription = this.api
        .mistakes({
          unitId: this.unitFilter() || undefined,
          source: this.sourceFilter() || undefined
        })
        .subscribe({
          next: (mistakes) => {
            this.mistakes.set(mistakes);
            this.loading.set(false);
          },
          error: () => {
            this.failed.set(true);
            this.loading.set(false);
          }
        });
      onCleanup(() => subscription.unsubscribe());
    });
  }

  protected setUnit(event: Event): void {
    this.unitFilter.set((event.target as HTMLSelectElement).value);
  }

  protected setSource(event: Event): void {
    this.sourceFilter.set((event.target as HTMLSelectElement).value as MistakeSource | '');
  }

  protected unitTitle(id: string | null): string {
    if (id === null) {
      return 'No unit';
    }
    return this.units().find((unit) => unit.id === id)?.title ?? id;
  }

  protected sourceLabel(source: MistakeSource): string {
    return SOURCES.find((item) => item.value === source)?.label ?? source;
  }

  /** The backend stores times in UTC without a time zone mark, so add it before parsing. */
  protected date(iso: string): Date {
    return new Date(/[zZ]|[+-]\d\d:\d\d$/.test(iso) ? iso : `${iso}Z`);
  }
}
