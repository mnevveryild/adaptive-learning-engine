import { Component, computed, input } from '@angular/core';

/** The big result at the top of every result screen: the score, a bar and an encouraging line. */
@Component({
  selector: 'app-score-banner',
  templateUrl: './score-banner.html',
  styleUrl: './score-banner.css'
})
export class ScoreBanner {
  readonly score = input.required<number>();
  readonly total = input.required<number>();
  readonly title = input('Score');

  protected readonly percent = computed(() =>
    this.total() > 0 ? Math.round((this.score() / this.total()) * 100) : 0
  );
  protected readonly tone = computed(() =>
    this.percent() >= 80 ? 'great' : this.percent() >= 50 ? 'ok' : 'low'
  );
  protected readonly message = computed(() => {
    const percent = this.percent();
    if (percent >= 90) return 'Excellent! 🎉';
    if (percent >= 70) return 'Great job! 💪';
    if (percent >= 50) return 'Good effort, keep going! 🌱';
    return 'Keep practising, you will get there! 🚀';
  });
}
