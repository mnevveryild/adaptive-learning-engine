import { TestBed } from '@angular/core/testing';

import { ResourceList } from '../core/models';
import { ResourcesDay } from './resources-day';

const PAYLOAD: ResourceList = {
  skill: 'reading',
  resources: [
    { url: 'https://www.linguapress.com/elementary/holiday.htm', title: 'A holiday story', reason: 'Fits B1 travel.' }
  ],
  searches: ['B1 reading travel holidays']
};

describe('ResourcesDay', () => {
  async function render(payload: ResourceList) {
    const fixture = TestBed.createComponent(ResourcesDay);
    fixture.componentRef.setInput('payload', payload);
    await fixture.whenStable();
    return fixture.nativeElement as HTMLElement;
  }

  it('shows each page as a link that opens safely in a new tab', async () => {
    const element = await render(PAYLOAD);

    const link = element.querySelector('a') as HTMLAnchorElement;
    expect(link.textContent).toBe('A holiday story');
    expect(link.getAttribute('href')).toBe('https://www.linguapress.com/elementary/holiday.htm');
    expect(link.target).toBe('_blank');
    expect(link.rel).toContain('noopener');
    expect(element.textContent).toContain('linguapress.com');
    expect(element.textContent).toContain('Fits B1 travel.');
    expect(element.textContent).toContain('Reading practice');
  });

  it('uses the listening heading for day 4', async () => {
    const element = await render({ ...PAYLOAD, skill: 'listening' });

    expect(element.textContent).toContain('Listening practice');
  });

  it('shows a clear message when nothing was found', async () => {
    const element = await render({ ...PAYLOAD, resources: [], searches: [] });

    expect(element.textContent).toContain('No suitable pages were found');
    expect(element.querySelector('details')).toBeNull();
  });
});
