import { Component, input, signal } from '@angular/core';

import { SpeakingSession } from '../core/models';

type CopyState = 'idle' | 'copied' | 'failed';

@Component({
  selector: 'app-speaking-day',
  templateUrl: './speaking-day.html',
  styleUrl: './speaking-day.css'
})
export class SpeakingDay {
  readonly payload = input.required<SpeakingSession>();

  protected readonly copyState = signal<CopyState>('idle');

  protected async copy(): Promise<void> {
    try {
      await navigator.clipboard.writeText(this.payload().prompt);
      this.copyState.set('copied');
    } catch {
      // Clipboard access can be blocked by the browser; the text can still be selected by hand.
      this.copyState.set('failed');
    }
  }
}
