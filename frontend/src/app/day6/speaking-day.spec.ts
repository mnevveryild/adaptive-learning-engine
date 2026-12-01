import { TestBed } from '@angular/core/testing';

import { SpeakingSession } from '../core/models';
import { SpeakingDay } from './speaking-day';

const PAYLOAD: SpeakingSession = {
  duration_minutes: 30,
  topic: 'Travel and Holidays',
  grammar_focus: 'will vs. going to',
  words: ['passport', 'luggage'],
  prompt: 'You are a friendly English speaking partner.'
};

function mockClipboard(writeText: (text: string) => Promise<void>) {
  Object.defineProperty(navigator, 'clipboard', { value: { writeText }, configurable: true });
}

describe('SpeakingDay', () => {
  async function render(payload: SpeakingSession) {
    const fixture = TestBed.createComponent(SpeakingDay);
    fixture.componentRef.setInput('payload', payload);
    await fixture.whenStable();
    return fixture;
  }

  const root = (fixture: { nativeElement: unknown }) => fixture.nativeElement as HTMLElement;

  it('shows the prompt, the topic and the words', async () => {
    const element = root(await render(PAYLOAD));

    expect(element.querySelector('pre')!.textContent).toBe(PAYLOAD.prompt);
    expect(element.textContent).toContain('Travel and Holidays');
    expect(element.textContent).toContain('passport, luggage');
  });

  it('copies the prompt to the clipboard', async () => {
    const copied: string[] = [];
    mockClipboard(async (text) => void copied.push(text));
    const fixture = await render(PAYLOAD);

    (root(fixture).querySelector('button') as HTMLButtonElement).click();
    await fixture.whenStable();

    expect(copied).toEqual([PAYLOAD.prompt]);
    expect(root(fixture).textContent).toContain('Copied!');
  });

  it('tells the user to copy by hand when the browser blocks the clipboard', async () => {
    mockClipboard(() => Promise.reject(new Error('blocked')));
    const fixture = await render(PAYLOAD);

    (root(fixture).querySelector('button') as HTMLButtonElement).click();
    await fixture.whenStable();

    expect(root(fixture).textContent).toContain('Could not copy');
  });

  it('explains when no Day 1 words are in the prompt', async () => {
    const element = root(await render({ ...PAYLOAD, words: [] }));

    expect(element.textContent).toContain('No Day 1 words');
  });
});
