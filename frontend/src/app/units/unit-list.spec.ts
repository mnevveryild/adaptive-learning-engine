import { TestBed } from '@angular/core/testing';
import { provideHttpClient } from '@angular/common/http';
import { HttpTestingController, provideHttpClientTesting } from '@angular/common/http/testing';
import { provideRouter } from '@angular/router';

import { UnitList } from './unit-list';

const UNITS = [
  { id: 'travel', title: 'Travel', grammar_topic: 'will vs going to', grammar_units: [] },
  { id: 'daily', title: 'Daily Routines', grammar_topic: 'Present Simple', grammar_units: [] }
];

describe('UnitList', () => {
  let http: HttpTestingController;

  beforeEach(() => {
    TestBed.configureTestingModule({
      providers: [provideHttpClient(), provideHttpClientTesting(), provideRouter([])]
    });
    http = TestBed.inject(HttpTestingController);
  });

  it('shows a card with a link for every unit', async () => {
    const fixture = TestBed.createComponent(UnitList);
    http.expectOne('/api/v1/units').flush(UNITS);
    await fixture.whenStable();

    const element = fixture.nativeElement as HTMLElement;
    const links = Array.from(element.querySelectorAll('a.card'));
    expect(links.map((a) => a.getAttribute('href'))).toEqual(['/units/travel', '/units/daily']);
    expect(element.textContent).toContain('Daily Routines');
    expect(element.textContent).toContain('will vs going to');
  });

  it('shows a message while loading', () => {
    const fixture = TestBed.createComponent(UnitList);
    fixture.detectChanges();

    expect((fixture.nativeElement as HTMLElement).textContent).toContain('Loading');
  });

  it('shows an error when the backend fails', async () => {
    const fixture = TestBed.createComponent(UnitList);
    http.expectOne('/api/v1/units').flush('boom', { status: 500, statusText: 'Server Error' });
    await fixture.whenStable();

    expect((fixture.nativeElement as HTMLElement).textContent).toContain('could not be loaded');
  });
});
