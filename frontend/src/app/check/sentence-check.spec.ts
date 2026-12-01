import { TestBed } from '@angular/core/testing';
import { provideHttpClient } from '@angular/common/http';
import { HttpTestingController, provideHttpClientTesting } from '@angular/common/http/testing';

import { SentenceCheck } from './sentence-check';

const URL = '/api/v1/feedback/sentence';
const ERROR_FEEDBACK = {
  has_errors: true,
  corrected_sentence: "She doesn't like coffee.",
  issues: [
    { type: 'error', category: 'grammar', original: "don't", correction: "doesn't", explanation: 'Use **doesn’t** with she.' }
  ]
};

describe('SentenceCheck', () => {
  let http: HttpTestingController;

  beforeEach(() => {
    TestBed.configureTestingModule({ providers: [provideHttpClient(), provideHttpClientTesting()] });
    http = TestBed.inject(HttpTestingController);
  });

  async function render() {
    const fixture = TestBed.createComponent(SentenceCheck);
    await fixture.whenStable();
    return fixture;
  }

  const root = (fixture: { nativeElement: unknown }) => fixture.nativeElement as HTMLElement;

  async function type(fixture: Awaited<ReturnType<typeof render>>, text: string) {
    const area = root(fixture).querySelector('textarea') as HTMLTextAreaElement;
    area.value = text;
    area.dispatchEvent(new Event('input'));
    await fixture.whenStable();
  }

  const submit = (fixture: { nativeElement: unknown }) =>
    root(fixture).querySelector('form')!.dispatchEvent(new Event('submit'));

  it('keeps the button disabled while the box is empty', async () => {
    const fixture = await render();
    const button = root(fixture).querySelector('button[type=submit]') as HTMLButtonElement;
    expect(button.disabled).toBe(true);

    await type(fixture, '   ');
    expect(button.disabled).toBe(true);

    await type(fixture, 'She do not like coffee.');
    expect(button.disabled).toBe(false);
  });

  it('sends the trimmed sentence and shows the correction and the issues', async () => {
    const fixture = await render();
    await type(fixture, "  She don't like coffee.  ");
    submit(fixture);

    const request = http.expectOne(URL);
    expect(request.request.body).toEqual({ sentence: "She don't like coffee." });
    request.flush(ERROR_FEEDBACK);
    await fixture.whenStable();

    const element = root(fixture);
    expect(element.textContent).toContain('Errors found');
    expect(element.querySelector('.corrected')!.textContent).toBe("She doesn't like coffee.");
    expect(element.querySelector('del')!.textContent).toBe("don't");
    expect(element.querySelector('.issues strong')!.textContent).toBe('doesn’t');
  });

  it('celebrates a sentence without errors and shows no issue list', async () => {
    const fixture = await render();
    await type(fixture, 'She likes coffee.');
    submit(fixture);
    http.expectOne(URL).flush({ has_errors: false, corrected_sentence: 'She likes coffee.', issues: [] });
    await fixture.whenStable();

    expect(root(fixture).textContent).toContain('No errors found');
    expect(root(fixture).querySelector('.issues')).toBeNull();
  });

  it('shows the backend message when checking fails', async () => {
    const fixture = await render();
    await type(fixture, 'She likes coffee.');
    submit(fixture);
    http
      .expectOne(URL)
      .flush({ detail: 'The AI service returned an invalid response. Please try again.' }, { status: 502, statusText: 'Bad Gateway' });
    await fixture.whenStable();

    expect(root(fixture).textContent).toContain('invalid response');
    expect(root(fixture).querySelector('.result')).toBeNull();
  });
});
