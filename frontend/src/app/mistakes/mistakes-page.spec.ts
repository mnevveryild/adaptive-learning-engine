import { TestBed } from '@angular/core/testing';
import { provideHttpClient } from '@angular/common/http';
import { HttpTestingController, provideHttpClientTesting } from '@angular/common/http/testing';

import { MistakesPage } from './mistakes-page';

const UNITS = [{ id: 'travel', title: 'Travel and Holidays', grammar_topic: 'will', grammar_units: [] }];
const MISTAKES = [
  {
    id: 2, source: 'sentence', unit_id: null, day: null, question: "She don't like it.",
    given_answer: "don't", correct_answer: "doesn't", explanation: 'Use **doesn’t**.',
    created_at: '2026-12-01T21:00:00.123456'
  },
  {
    id: 1, source: 'quiz', unit_id: 'travel', day: 1, question: 'reservation',
    given_answer: '', correct_answer: 'rezervasyon', explanation: null,
    created_at: '2026-12-01T20:00:00.000000'
  }
];

describe('MistakesPage', () => {
  let http: HttpTestingController;

  beforeEach(() => {
    TestBed.configureTestingModule({ providers: [provideHttpClient(), provideHttpClientTesting()] });
    http = TestBed.inject(HttpTestingController);
  });

  async function render() {
    const fixture = TestBed.createComponent(MistakesPage);
    await fixture.whenStable();
    http.expectOne('/api/v1/units').flush(UNITS);
    return fixture;
  }

  const root = (fixture: { nativeElement: unknown }) => fixture.nativeElement as HTMLElement;

  it('lists the mistakes with unit title, day, wrong and correct answer', async () => {
    const fixture = await render();
    http.expectOne('/api/v1/mistakes').flush(MISTAKES);
    await fixture.whenStable();

    const text = root(fixture).textContent!.replace(/\s+/g, ' ');
    expect(root(fixture).querySelectorAll('.mistakes li').length).toBe(2);
    expect(text).toContain('2 mistakes');
    expect(text).toContain('Vocabulary quiz · Travel and Holidays · Day 1');
    expect(text).toContain('Sentence check · No unit');
    expect(text).toContain('(no answer)');
    expect(text).toContain('rezervasyon');
    expect(root(fixture).querySelector('.explanation strong')!.textContent).toBe('doesn’t');
  });

  it('asks the backend again when a filter changes', async () => {
    const fixture = await render();
    http.expectOne('/api/v1/mistakes').flush(MISTAKES);
    await fixture.whenStable();

    const [unit, source] = Array.from(root(fixture).querySelectorAll('select'));
    unit.value = 'travel';
    unit.dispatchEvent(new Event('change'));
    await fixture.whenStable();
    http.expectOne('/api/v1/mistakes?unit_id=travel').flush([MISTAKES[1]]);
    await fixture.whenStable();
    expect(root(fixture).querySelectorAll('.mistakes li').length).toBe(1);

    source.value = 'quiz';
    source.dispatchEvent(new Event('change'));
    await fixture.whenStable();
    http.expectOne('/api/v1/mistakes?unit_id=travel&source=quiz').flush([]);
    await fixture.whenStable();
    expect(root(fixture).textContent).toContain('No mistakes here');
  });

  it('shows a message when the mistakes cannot be loaded', async () => {
    const fixture = await render();
    http.expectOne('/api/v1/mistakes').flush('boom', { status: 500, statusText: 'Error' });
    await fixture.whenStable();

    expect(root(fixture).textContent).toContain('could not be loaded');
  });

  it('still shows the mistakes when the unit list fails', async () => {
    const fixture = TestBed.createComponent(MistakesPage);
    await fixture.whenStable();
    http.expectOne('/api/v1/units').flush('boom', { status: 500, statusText: 'Error' });
    http.expectOne('/api/v1/mistakes').flush(MISTAKES);
    await fixture.whenStable();

    expect(root(fixture).textContent!.replace(/\s+/g, ' ')).toContain('travel · Day 1');
  });
});
