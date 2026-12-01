import { Component, computed, input } from '@angular/core';

type Style = 'plain' | 'bold' | 'italic';

interface Segment {
  text: string;
  style: Style;
}

/** Splits text into plain, **bold** and *italic* parts (the LLM writes lightweight Markdown). */
export function toSegments(text: string): Segment[] {
  // split() with a capture group keeps the marked parts, so we can tell them apart.
  return text
    .split(/(\*\*.+?\*\*|\*[^*\s][^*]*?\*)/)
    .map((part): Segment => {
      if (part.length > 4 && part.startsWith('**') && part.endsWith('**')) {
        return { text: part.slice(2, -2), style: 'bold' };
      }
      if (part.length > 2 && part.startsWith('*') && part.endsWith('*') && !part.startsWith('**')) {
        return { text: part.slice(1, -1), style: 'italic' };
      }
      return { text: part, style: 'plain' };
    })
    .filter((segment) => segment.text !== '');
}

/** Shows the LLM's bold and italic marks as real formatting, without using innerHTML. */
@Component({
  selector: 'app-rich-text',
  template: `@for (segment of segments(); track $index) {@switch (segment.style) {@case ('bold') {<strong>{{ segment.text }}</strong>}@case ('italic') {<em>{{ segment.text }}</em>}@default {{{ segment.text }}}}}`
})
export class RichText {
  readonly text = input.required<string>();
  protected readonly segments = computed(() => toSegments(this.text()));
}
