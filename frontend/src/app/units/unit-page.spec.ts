import { TestBed } from '@angular/core/testing';
import { provideHttpClient } from '@angular/common/http';
import { HttpTestingController, provideHttpClientTesting } from '@angular/common/http/testing';
import { provideRouter } from '@angular/router';

import { UnitPage } from './unit-page';

const UNIT = { id: 'travel', title: 'Travel', grammar_topic: 'will vs going to', grammar_units: [] };

describe('UnitPage', () => {
  let http: HttpTestingController;

  beforeEach(() => {
    TestBed.configureTestingModule({
      providers: [provideHttpClient(), provideHttpClientTesting(), provideRouter([])]
    });
    http = TestBed.inject(HttpTestingController);
  });

  async function render(id: string, day = '1') {
    const fixture = TestBed.createComponent(UnitPage);
    fixture.componentRef.setInput('id', id);
    fixture.componentRef.setInput('day', day);
    await fixture.whenStable();
    return fixture;
  }

  it('shows the unit and one tab per study day', async () => {
    const fixture = await render('travel');
    http.expectOne('/api/v1/units/travel').flush(UNIT);
    await fixture.whenStable();

    const element = fixture.nativeElement as HTMLElement;
    expect(element.textContent).toContain('will vs going to');
    const tabs = Array.from(element.querySelectorAll('nav.tabs a'));
    expect(tabs.map((a) => a.getAttribute('href'))).toEqual([
      '/units/travel/days/1',
      '/units/travel/days/2',
      '/units/travel/days/3',
      '/units/travel/days/4',
      '/units/travel/days/5',
      '/units/travel/days/6'
    ]);
  });

  it('loads the content of the day from the route', async () => {
    const fixture = await render('travel', '3');
    http.expectOne('/api/v1/units/travel').flush(UNIT);
    await fixture.whenStable();

    expect(http.expectOne('/api/v1/units/travel/days/3').request.method).toBe('GET');
  });

  it('shows a message for an unknown unit', async () => {
    const fixture = await render('nope');
    http.expectOne('/api/v1/units/nope').flush('no', { status: 404, statusText: 'Not Found' });
    await fixture.whenStable();

    expect((fixture.nativeElement as HTMLElement).textContent).toContain('does not exist');
  });

  it('does not claim the unit is missing when the backend fails', async () => {
    const fixture = await render('travel');
    http.expectOne('/api/v1/units/travel').flush('boom', { status: 500, statusText: 'Error' });
    await fixture.whenStable();

    const text = (fixture.nativeElement as HTMLElement).textContent;
    expect(text).toContain('could not be loaded');
    expect(text).not.toContain('does not exist');
  });
});
