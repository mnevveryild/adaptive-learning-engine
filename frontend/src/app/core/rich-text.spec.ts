import { TestBed } from '@angular/core/testing';

import { RichText, toSegments } from './rich-text';

describe('toSegments', () => {
  it('marks **bold** and *italic* parts', () => {
    expect(toSegments('Use **will** for offers. Example: *I will help.*')).toEqual([
      { text: 'Use ', style: 'plain' },
      { text: 'will', style: 'bold' },
      { text: ' for offers. Example: ', style: 'plain' },
      { text: 'I will help.', style: 'italic' }
    ]);
  });

  it('keeps plain text and stray stars as they are', () => {
    expect(toSegments('Plain text')).toEqual([{ text: 'Plain text', style: 'plain' }]);
    expect(toSegments('2 ** 3 and 4 * 5')).toEqual([{ text: '2 ** 3 and 4 * 5', style: 'plain' }]);
    expect(toSegments('')).toEqual([]);
  });
});

describe('RichText', () => {
  it('renders bold and italic as real tags and never interprets HTML', async () => {
    const fixture = TestBed.createComponent(RichText);
    fixture.componentRef.setInput('text', 'Use **will** like *this* <b>not bold</b>');
    await fixture.whenStable();

    const element = fixture.nativeElement as HTMLElement;
    expect(element.querySelector('strong')!.textContent).toBe('will');
    expect(element.querySelector('em')!.textContent).toBe('this');
    expect(element.querySelector('b')).toBeNull();
    expect(element.textContent).toBe('Use will like this <b>not bold</b>');
  });
});
