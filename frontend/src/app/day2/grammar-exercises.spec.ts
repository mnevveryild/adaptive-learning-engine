import { TestBed } from '@angular/core/testing';
import { provideHttpClient } from '@angular/common/http';
import { HttpTestingController, provideHttpClientTesting } from '@angular/common/http/testing';

import { GrammarExercise } from '../core/models';
import { GrammarExercises } from './grammar-exercises';

const EXERCISES: GrammarExercise[] = [
  {
    type: 'multiple_choice',
    instruction: 'Choose the correct option.',
    question: 'I _____ carry them for you.',
    options: ['am going to', 'will', 'am carrying', 'carry'],
    answer: 'will',
    explanation: 'Offer made now.'
  },
  {
    type: 'sentence_transformation',
    instruction: 'Rewrite with going to.',
    question: 'I decided to call Sara later. (going to)',
    options: [],
    answer: "I'm going to call Sara later.",
    explanation: 'Decision made before.'
  }
];
const URL = '/api/v1/units/travel/days/2/exercises/grade';

describe('GrammarExercises', () => {
  let http: HttpTestingController;

  beforeEach(() => {
    TestBed.configureTestingModule({ providers: [provideHttpClient(), provideHttpClientTesting()] });
    http = TestBed.inject(HttpTestingController);
  });

  async function render() {
    const fixture = TestBed.createComponent(GrammarExercises);
    fixture.componentRef.setInput('unitId', 'travel');
    fixture.componentRef.setInput('exercises', EXERCISES);
    await fixture.whenStable();
    return fixture;
  }

  const root = (fixture: { nativeElement: unknown }) => fixture.nativeElement as HTMLElement;

  it('shows radios for multiple choice and a text box for the other types', async () => {
    const element = root(await render());

    expect(element.querySelectorAll('input[type=radio]').length).toBe(4);
    expect(element.querySelectorAll('input[type=text]').length).toBe(1);
    expect(element.textContent).toContain('Rewrite with going to.');
  });

  it('sends one answer per exercise and null for empty ones', async () => {
    const fixture = await render();
    const element = root(fixture);
    (element.querySelectorAll('input[type=radio]')[1] as HTMLInputElement).click();
    element.querySelector('form')!.dispatchEvent(new Event('submit'));

    expect(http.expectOne(URL).request.body).toEqual({ answers: ['will', null] });
  });

  it('trims typed answers', async () => {
    const fixture = await render();
    const element = root(fixture);
    const input = element.querySelector('input[type=text]') as HTMLInputElement;
    input.value = "  I'm going to call Sara later.  ";
    input.dispatchEvent(new Event('input'));
    element.querySelector('form')!.dispatchEvent(new Event('submit'));

    expect(http.expectOne(URL).request.body).toEqual({
      answers: [null, "I'm going to call Sara later."]
    });
  });

  it('shows the score, the explanation and the teacher feedback', async () => {
    const fixture = await render();
    const element = root(fixture);
    element.querySelector('form')!.dispatchEvent(new Event('submit'));
    http.expectOne(URL).flush({
      score: 1,
      total: 2,
      results: [
        { index: 0, type: 'multiple_choice', question: 'Q1', given_answer: 'will', correct_answer: 'will', is_correct: true, explanation: 'Offer made now.', feedback: null },
        { index: 1, type: 'sentence_transformation', question: 'Q2', given_answer: 'I go', correct_answer: "I'm going to call Sara later.", is_correct: false, explanation: 'Decision made before.', feedback: 'Use going to.' }
      ]
    });
    await fixture.whenStable();

    expect(element.textContent).toContain('Score: 1 / 2');
    expect(element.textContent).toContain("Correct answer: I'm going to call Sara later.");
    expect(element.textContent).toContain('Decision made before.');
    expect(element.textContent).toContain('Use going to.');
    expect(element.querySelectorAll('li.correct').length).toBe(1);
  });

  it('shows the backend message when checking fails and keeps the typed answers', async () => {
    const fixture = await render();
    const element = root(fixture);
    const input = element.querySelector('input[type=text]') as HTMLInputElement;
    input.value = 'my answer';
    input.dispatchEvent(new Event('input'));
    element.querySelector('form')!.dispatchEvent(new Event('submit'));
    http
      .expectOne(URL)
      .flush({ detail: 'The AI service could not check your answers. Please try again.' }, { status: 502, statusText: 'Bad Gateway' });
    await fixture.whenStable();

    expect(element.textContent).toContain('could not check your answers');
    expect((element.querySelector('input[type=text]') as HTMLInputElement).value).toBe('my answer');
  });
});
