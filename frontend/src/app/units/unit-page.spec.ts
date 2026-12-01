import { TestBed } from '@angular/core/testing';
import { provideHttpClient } from '@angular/common/http';
import { HttpTestingController, provideHttpClientTesting } from '@angular/common/http/testing';
import { provideRouter } from '@angular/router';

import { UnitPage } from './unit-page';

describe('UnitPage', () => {
  let http: HttpTestingController;

  beforeEach(() => {
    TestBed.configureTestingModule({
      providers: [provideHttpClient(), provideHttpClientTesting(), provideRouter([])]
    });
    http = TestBed.inject(HttpTestingController);
  });

  function render(id: string) {
    const fixture = TestBed.createComponent(UnitPage);
    fixture.componentRef.setInput('id', id);
    return fixture;
  }

  it('shows the unit it was opened for', async () => {
    const fixture = render('travel');
    await fixture.whenStable();
    http
      .expectOne('/api/v1/units/travel')
      .flush({ id: 'travel', title: 'Travel', grammar_topic: 'will vs going to', grammar_units: [] });
    await fixture.whenStable();

    const text = (fixture.nativeElement as HTMLElement).textContent;
    expect(text).toContain('Travel');
    expect(text).toContain('will vs going to');
  });

  it('shows a message for an unknown unit', async () => {
    const fixture = render('nope');
    await fixture.whenStable();
    http.expectOne('/api/v1/units/nope').flush('no', { status: 404, statusText: 'Not Found' });
    await fixture.whenStable();

    expect((fixture.nativeElement as HTMLElement).textContent).toContain('does not exist');
  });
});
