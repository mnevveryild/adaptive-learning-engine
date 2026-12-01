import { TestBed } from '@angular/core/testing';
import { provideHttpClient } from '@angular/common/http';
import { provideHttpClientTesting } from '@angular/common/http/testing';

import { Day1Payload } from '../core/models';
import { VocabularyDay } from './vocabulary-day';

const PAYLOAD: Day1Payload = {
  vocabulary: {
    items: [
      {
        word: 'passport',
        part_of_speech: 'noun',
        definition: 'An official document for travel',
        turkish_meaning: 'pasaport',
        example_sentence: 'I forgot my passport.',
        usage_note: 'Used at borders',
        quiz_sentence: 'Show your passport.'
      }
    ]
  },
  quiz: { matching: [], multiple_choice: [], fill_in_blank: [] }
};

describe('VocabularyDay', () => {
  it('shows a card with the details of every word', async () => {
    TestBed.configureTestingModule({ providers: [provideHttpClient(), provideHttpClientTesting()] });
    const fixture = TestBed.createComponent(VocabularyDay);
    fixture.componentRef.setInput('unitId', 'travel');
    fixture.componentRef.setInput('payload', PAYLOAD);
    await fixture.whenStable();

    const text = (fixture.nativeElement as HTMLElement).textContent;
    for (const part of ['passport', 'pasaport', 'An official document', 'I forgot my passport.', 'Used at borders']) {
      expect(text).toContain(part);
    }
  });
});
