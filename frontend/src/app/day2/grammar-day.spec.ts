import { TestBed } from '@angular/core/testing';
import { provideHttpClient } from '@angular/common/http';
import { provideHttpClientTesting } from '@angular/common/http/testing';

import { Day2Payload } from '../core/models';
import { GrammarDay } from './grammar-day';

const PAYLOAD: Day2Payload = {
  topic: 'will vs. going to',
  source_units: [{ number: 23, title: 'I will and I am going to' }],
  lesson: {
    explanation: { summary: 'Two ways to talk about the future.', rules: ['Use will for offers.'], examples: ['I will help you.'] },
    exercises: []
  }
};

describe('GrammarDay', () => {
  it('shows the topic, the book units and the explanation', async () => {
    TestBed.configureTestingModule({ providers: [provideHttpClient(), provideHttpClientTesting()] });
    const fixture = TestBed.createComponent(GrammarDay);
    fixture.componentRef.setInput('unitId', 'travel');
    fixture.componentRef.setInput('payload', PAYLOAD);
    await fixture.whenStable();

    const text = (fixture.nativeElement as HTMLElement).textContent;
    for (const part of ['will vs. going to', '23. I will and I am going to', 'Two ways to talk', 'Use will for offers.', 'I will help you.']) {
      expect(text).toContain(part);
    }
  });

  it('leaves out the book line when no book was used', async () => {
    TestBed.configureTestingModule({ providers: [provideHttpClient(), provideHttpClientTesting()] });
    const fixture = TestBed.createComponent(GrammarDay);
    fixture.componentRef.setInput('unitId', 'travel');
    fixture.componentRef.setInput('payload', { ...PAYLOAD, source_units: [] });
    await fixture.whenStable();

    expect((fixture.nativeElement as HTMLElement).textContent).not.toContain('grammar book');
  });
});
