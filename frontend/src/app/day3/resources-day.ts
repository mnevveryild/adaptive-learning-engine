import { Component, computed, input } from '@angular/core';

import { ResourceList } from '../core/models';

@Component({
  selector: 'app-resources-day',
  templateUrl: './resources-day.html',
  styleUrl: './resources-day.css'
})
export class ResourcesDay {
  readonly payload = input.required<ResourceList>();

  protected readonly heading = computed(() =>
    this.payload().skill === 'reading' ? 'Reading practice' : 'Listening practice'
  );

  /** Shows the site name (not the whole address) under each title. */
  protected host(url: string): string {
    try {
      return new URL(url).hostname.replace(/^www\./, '');
    } catch {
      return url;
    }
  }
}
