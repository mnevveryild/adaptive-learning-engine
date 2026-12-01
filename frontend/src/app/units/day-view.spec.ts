import { TestBed } from '@angular/core/testing';
import { provideHttpClient } from '@angular/common/http';
import { HttpTestingController, provideHttpClientTesting } from '@angular/common/http/testing';

import { DayView } from './day-view';

const URL = '/api/v1/units/travel/days/3';
const CONTENT = {
  unit_id: 'travel',
  day: 3,
  level: 'B1',
  payload: {
    skill: 'reading',
    resources: [{ url: 'https://example.com/a', title: 'hello lesson', reason: 'fits' }],
    searches: []
  },
  created_at: '2026-12-01T10:00:00Z'
};

describe('DayView', () => {
  let http: HttpTestingController;

  beforeEach(() => {
    TestBed.configureTestingModule({ providers: [provideHttpClient(), provideHttpClientTesting()] });
    http = TestBed.inject(HttpTestingController);
  });

  async function render(day = 3) {
    const fixture = TestBed.createComponent(DayView);
    fixture.componentRef.setInput('unitId', 'travel');
    fixture.componentRef.setInput('day', day);
    await fixture.whenStable();
    return fixture;
  }

  const text = (fixture: { nativeElement: unknown }) => (fixture.nativeElement as HTMLElement).textContent;

  it('tells the user to wait while the lesson is prepared', async () => {
    const fixture = await render();

    expect(text(fixture)).toContain('Preparing your lesson');
    http.expectOne(URL);
  });

  it('shows the content once it arrives', async () => {
    const fixture = await render();
    http.expectOne(URL).flush(CONTENT);
    await fixture.whenStable();

    expect(text(fixture)).toContain('hello lesson');
    expect(text(fixture)).not.toContain('Preparing');
  });

  it('shows the backend message when generation fails and retries on click', async () => {
    const fixture = await render();
    http
      .expectOne(URL)
      .flush(
        { detail: 'The AI service could not create this lesson. Please try again.' },
        { status: 502, statusText: 'Bad Gateway' }
      );
    await fixture.whenStable();
    expect(text(fixture)).toContain('The AI service could not create this lesson');

    (fixture.nativeElement as HTMLElement).querySelector('button')!.click();
    await fixture.whenStable();
    http.expectOne(URL).flush(CONTENT);
    await fixture.whenStable();

    expect(text(fixture)).toContain('hello lesson');
  });

  it('explains when the backend is not reachable', async () => {
    const fixture = await render();
    http.expectOne(URL).error(new ProgressEvent('error'));
    await fixture.whenStable();

    expect(text(fixture)).toContain('not reachable');
  });

  it('cancels the old request when the day changes', async () => {
    const fixture = await render(3);
    const first = http.expectOne(URL);

    fixture.componentRef.setInput('day', 4);
    await fixture.whenStable();

    expect(first.cancelled).toBe(true);
    http.expectOne('/api/v1/units/travel/days/4');
  });

  it('shows the vocabulary screen for day 1', async () => {
    const fixture = await render(1);
    http.expectOne('/api/v1/units/travel/days/1').flush({
      ...CONTENT,
      day: 1,
      payload: {
        vocabulary: { items: [] },
        quiz: { matching: [], multiple_choice: [], fill_in_blank: [] }
      }
    });
    await fixture.whenStable();

    expect(text(fixture)).toContain('Words (0)');
    expect(text(fixture)).toContain('Quiz');
  });

  it('shows the resource list for days 3 and 4', async () => {
    const fixture = await render(4);
    http.expectOne('/api/v1/units/travel/days/4').flush({
      ...CONTENT,
      day: 4,
      payload: { skill: 'listening', resources: [], searches: [] }
    });
    await fixture.whenStable();

    expect(text(fixture)).toContain('Listening practice');
  });

  it('shows the speaking prompt for day 6', async () => {
    const fixture = await render(6);
    http.expectOne('/api/v1/units/travel/days/6').flush({
      ...CONTENT,
      day: 6,
      payload: { duration_minutes: 30, topic: 'Travel', grammar_focus: 'will', words: [], prompt: 'Hi' }
    });
    await fixture.whenStable();

    expect(text(fixture)).toContain('Speaking practice (30 minutes)');
  });

  it('shows the writing task for day 5', async () => {
    const fixture = await render(5);
    http.expectOne('/api/v1/units/travel/days/5').flush({
      ...CONTENT,
      day: 5,
      payload: {
        prompt: { title: 'My holiday', task: 'Write about it.', guiding_questions: [] },
        grammar_focus: 'will',
        word_limit: { min_words: 5, max_words: 50 }
      }
    });
    await fixture.whenStable();

    expect(text(fixture)).toContain('My holiday');
  });
});
