import { TestBed } from '@angular/core/testing';
import { provideHttpClient } from '@angular/common/http';
import { HttpTestingController, provideHttpClientTesting } from '@angular/common/http/testing';

import { VocabularyQuiz } from '../core/models';
import { VocabularyQuizForm } from './vocabulary-quiz';

const QUIZ: VocabularyQuiz = {
  matching: [{ english: 'passport', turkish: 'pasaport' }],
  multiple_choice: [
    { prompt: 'A bag for clothes', options: ['luggage', 'ticket', 'map', 'hotel'], answer: 'luggage' }
  ],
  fill_in_blank: [{ sentence: 'Show your _____ at the gate.', answer: 'boarding pass' }]
};
const URL = '/api/v1/units/travel/days/1/quiz/grade';

describe('VocabularyQuizForm', () => {
  let http: HttpTestingController;

  beforeEach(() => {
    TestBed.configureTestingModule({ providers: [provideHttpClient(), provideHttpClientTesting()] });
    http = TestBed.inject(HttpTestingController);
  });

  async function render() {
    const fixture = TestBed.createComponent(VocabularyQuizForm);
    fixture.componentRef.setInput('unitId', 'travel');
    fixture.componentRef.setInput('quiz', QUIZ);
    await fixture.whenStable();
    return fixture;
  }

  const root = (fixture: { nativeElement: unknown }) => fixture.nativeElement as HTMLElement;

  function pick(element: HTMLElement, selector: string, value: string) {
    const control = element.querySelector(selector) as HTMLSelectElement | HTMLInputElement;
    control.value = value;
    control.dispatchEvent(new Event(control instanceof HTMLSelectElement ? 'change' : 'input'));
  }

  it('shows every question type', async () => {
    const element = root(await render());

    expect(element.querySelectorAll('select').length).toBe(1);
    expect(element.querySelectorAll('input[type=radio]').length).toBe(4);
    expect(element.querySelectorAll('input[type=text]').length).toBe(1);
    expect(element.textContent).toContain('Show your _____ at the gate.');
  });

  it('sends the answers and shows the score', async () => {
    const fixture = await render();
    const element = root(fixture);
    pick(element, 'select', 'pasaport');
    (element.querySelectorAll('input[type=radio]')[0] as HTMLInputElement).click();
    pick(element, 'input[type=text]', '  boarding pass ');
    element.querySelector('form')!.dispatchEvent(new Event('submit'));

    const request = http.expectOne(URL);
    expect(request.request.body).toEqual({
      matching: { passport: 'pasaport' },
      multiple_choice: [QUIZ.multiple_choice[0].options[0]],
      fill_in_blank: ['boarding pass']
    });
    request.flush({
      score: 1,
      total: 3,
      results: [
        { section: 'matching', question: 'passport', given_answer: 'pasaport', correct_answer: 'pasaport', is_correct: true },
        { section: 'multiple_choice', question: 'A bag for clothes', given_answer: 'ticket', correct_answer: 'luggage', is_correct: false },
        { section: 'fill_in_blank', question: 'Show your _____ at the gate.', given_answer: null, correct_answer: 'boarding pass', is_correct: false }
      ]
    });
    await fixture.whenStable();

    expect(element.textContent).toContain('Score: 1 / 3');
    expect(element.textContent).toContain('Correct answer: luggage');
    expect(element.textContent).toContain('(no answer)');
    expect(element.querySelectorAll('li.wrong').length).toBe(2);
  });

  it('sends null for questions that were left empty', async () => {
    const fixture = await render();
    root(fixture).querySelector('form')!.dispatchEvent(new Event('submit'));

    expect(http.expectOne(URL).request.body).toEqual({
      matching: {},
      multiple_choice: [null],
      fill_in_blank: [null]
    });
  });

  it('shows the backend message when grading fails and keeps the answers form', async () => {
    const fixture = await render();
    root(fixture).querySelector('form')!.dispatchEvent(new Event('submit'));
    http.expectOne(URL).flush({ detail: 'No quiz found for this unit. Open Day 1 first.' }, { status: 404, statusText: 'Not Found' });
    await fixture.whenStable();

    expect(root(fixture).textContent).toContain('No quiz found for this unit');
    expect(root(fixture).querySelector('form')).not.toBeNull();
  });

  it('goes back to an empty quiz on "Try again"', async () => {
    const fixture = await render();
    root(fixture).querySelector('form')!.dispatchEvent(new Event('submit'));
    http.expectOne(URL).flush({ score: 0, total: 0, results: [] });
    await fixture.whenStable();

    (root(fixture).querySelector('button') as HTMLButtonElement).click();
    await fixture.whenStable();

    expect(root(fixture).querySelector('form')).not.toBeNull();
  });
});
