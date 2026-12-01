import { Component, inject, signal } from '@angular/core';
import { HttpClient } from '@angular/common/http';
import { RouterLink, RouterLinkActive, RouterOutlet } from '@angular/router';

type BackendStatus = 'checking' | 'online' | 'offline';

@Component({
  selector: 'app-root',
  imports: [RouterLink, RouterLinkActive, RouterOutlet],
  templateUrl: './app.html',
  styleUrl: './app.css'
})
export class App {
  private readonly http = inject(HttpClient);

  // A signal holds the state; the template re-renders when it changes.
  protected readonly status = signal<BackendStatus>('checking');

  constructor() {
    this.http.get<{ status: string }>('/health').subscribe({
      next: (response) => this.status.set(response.status === 'ok' ? 'online' : 'offline'),
      error: () => this.status.set('offline')
    });
  }
}
