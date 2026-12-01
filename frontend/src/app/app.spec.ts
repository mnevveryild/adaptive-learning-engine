import { TestBed } from '@angular/core/testing';
import { provideHttpClient } from '@angular/common/http';
import { HttpTestingController, provideHttpClientTesting } from '@angular/common/http/testing';
import { provideRouter } from '@angular/router';
import { App } from './app';

describe('App', () => {
  let http: HttpTestingController;

  beforeEach(async () => {
    await TestBed.configureTestingModule({
      imports: [App],
      providers: [provideHttpClient(), provideHttpClientTesting(), provideRouter([])]
    }).compileComponents();
    http = TestBed.inject(HttpTestingController);
  });

  async function render(): Promise<string> {
    const fixture = TestBed.createComponent(App);
    await fixture.whenStable();
    return (fixture.nativeElement as HTMLElement).textContent ?? '';
  }

  it('shows the title', async () => {
    const text = await render();
    http.expectOne('/health').flush({ status: 'ok' });

    expect(text).toContain('English Learning Assistant');
  });

  it('shows that the backend is running', async () => {
    const fixture = TestBed.createComponent(App);
    http.expectOne('/health').flush({ status: 'ok' });
    await fixture.whenStable();

    expect((fixture.nativeElement as HTMLElement).textContent).toContain('Backend is running');
  });

  it('shows a clear message when the backend is down', async () => {
    const fixture = TestBed.createComponent(App);
    http.expectOne('/health').error(new ProgressEvent('error'));
    await fixture.whenStable();

    expect((fixture.nativeElement as HTMLElement).textContent).toContain('not reachable');
  });
});
