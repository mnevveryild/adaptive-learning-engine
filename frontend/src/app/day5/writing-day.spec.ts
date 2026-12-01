import { TestBed } from '@angular/core/testing';
import { provideHttpClient } from '@angular/common/http';
import { HttpTestingController, provideHttpClientTesting } from '@angular/common/http/testing';

import { WritingEvaluation, WritingTask } from '../core/models';
import { WritingDay } from './writing-day';

const TASK: WritingTask = {
  prompt: {
    title: 'My holiday',
    task: 'Write about your next holiday.',
    guiding_questions: ['Where will you go?', 'Who will go with you?']
  },
  grammar_focus: 'will vs. going to',
  word_limit: { min_words: 5, max_words: 12 }
};
const URL = '/api/v1/units/travel/days/5/evaluate';
const TEXT = 'Next summer I am going to visit Izmir with my family.';

const EVALUATION: WritingEvaluation = {
  word_count: 11,
  word_limit: { min_words: 5, max_words: 12 },
  within_word_limit: true,
  overall_score: 80,
  review: {
    scores: {
      task_achievement: { score: 4, comment: 'Good **plan**.' },
      grammar: { score: 4, comment: 'Mostly correct.' },
      vocabulary: { score: 4, comment: 'Simple words.' },
      organization: { score: 4, comment: 'Clear.' }
    },
    grammar_focus_used: true,
    grammar_focus_comment: 'You used going to well.',
    issues: [
      { type: 'error', category: 'grammar', original: 'I am go', correction: 'I am going', explanation: 'Use -ing.' },
      { type: 'suggestion', category: 'naturalness', original: 'very nice', correction: 'lovely', explanation: 'More natural.' }
    ],
    strengths: ['Clear ideas'],
    next_steps: ['Add details'],
    improved_text: 'Next summer I am going to visit Izmir with my family.',
    estimated_level: 'B1'
  }
};

describe('WritingDay', () => {
  let http: HttpTestingController;

  beforeEach(() => {
    TestBed.configureTestingModule({ providers: [provideHttpClient(), provideHttpClientTesting()] });
    http = TestBed.inject(HttpTestingController);
  });

  async function render() {
    const fixture = TestBed.createComponent(WritingDay);
    fixture.componentRef.setInput('unitId', 'travel');
    fixture.componentRef.setInput('payload', TASK);
    await fixture.whenStable();
    return fixture;
  }

  const root = (fixture: { nativeElement: unknown }) => fixture.nativeElement as HTMLElement;
  const submitButton = (fixture: { nativeElement: unknown }) =>
    root(fixture).querySelector('button[type=submit]') as HTMLButtonElement;

  async function type(fixture: Awaited<ReturnType<typeof render>>, text: string) {
    const area = root(fixture).querySelector('textarea') as HTMLTextAreaElement;
    area.value = text;
    area.dispatchEvent(new Event('input'));
    await fixture.whenStable();
  }

  it('shows the task, the ideas, the grammar focus and the word limit', async () => {
    const text = root(await render()).textContent;

    for (const part of ['My holiday', 'Where will you go?', 'will vs. going to', '5–12']) {
      expect(text).toContain(part);
    }
  });

  it('counts the words while typing and says when the text is outside the limit', async () => {
    const fixture = await render();

    await type(fixture, 'Too short');
    expect(root(fixture).querySelector('.counter')!.textContent).toContain('2 words');
    expect(root(fixture).querySelector('.counter')!.textContent).toContain('a little short');

    await type(fixture, TEXT);
    expect(root(fixture).querySelector('.counter')!.className).toContain('ok');

    await type(fixture, TEXT + ' We will swim and eat a lot of good food there.');
    expect(root(fixture).querySelector('.counter')!.textContent).toContain('a little long');
  });

  it('keeps the button disabled until the text is long enough for the backend', async () => {
    const fixture = await render();
    expect(submitButton(fixture).disabled).toBe(true);

    await type(fixture, 'Too short.');
    expect(submitButton(fixture).disabled).toBe(true);

    await type(fixture, TEXT);
    expect(submitButton(fixture).disabled).toBe(false);
  });

  it('sends the trimmed text and shows the evaluation', async () => {
    const fixture = await render();
    await type(fixture, `  ${TEXT}  `);
    root(fixture).querySelector('form')!.dispatchEvent(new Event('submit'));

    const request = http.expectOne(URL);
    expect(request.request.body).toEqual({ text: TEXT });
    request.flush(EVALUATION);
    await fixture.whenStable();

    const element = root(fixture);
    expect(element.textContent).toContain('Overall score: 80 / 100');
    expect(element.textContent).toContain('11 words');
    expect(element.textContent).toContain('within the limit');
    expect(element.textContent).toContain('Task achievement: 4 / 5');
    expect(element.textContent).toContain('Grammar focus used');
    expect(element.querySelector('del')!.textContent).toBe('I am go');
    expect(element.querySelectorAll('.issues li.error').length).toBe(1);
    expect(element.querySelectorAll('.issues li.suggestion').length).toBe(1);
    expect(element.querySelector('.criteria li p strong')!.textContent).toBe('plan');
  });

  it('goes back to the text box with the same text when editing', async () => {
    const fixture = await render();
    await type(fixture, TEXT);
    root(fixture).querySelector('form')!.dispatchEvent(new Event('submit'));
    http.expectOne(URL).flush(EVALUATION);
    await fixture.whenStable();

    const edit = Array.from(root(fixture).querySelectorAll('button')).find((b) =>
      b.textContent!.includes('Edit my text')
    ) as HTMLButtonElement;
    edit.click();
    await fixture.whenStable();

    expect((root(fixture).querySelector('textarea') as HTMLTextAreaElement).value).toBe(TEXT);
  });

  it('shows the backend message when evaluating fails and keeps the text', async () => {
    const fixture = await render();
    await type(fixture, TEXT);
    root(fixture).querySelector('form')!.dispatchEvent(new Event('submit'));
    http
      .expectOne(URL)
      .flush({ detail: 'The AI service could not evaluate your text. Please try again.' }, { status: 502, statusText: 'Bad Gateway' });
    await fixture.whenStable();

    expect(root(fixture).textContent).toContain('could not evaluate your text');
    expect((root(fixture).querySelector('textarea') as HTMLTextAreaElement).value).toBe(TEXT);
  });
});
