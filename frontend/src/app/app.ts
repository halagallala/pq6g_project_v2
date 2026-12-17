import { ChangeDetectionStrategy, Component, inject, signal } from '@angular/core';
import { RouterLink, RouterLinkActive, RouterOutlet } from '@angular/router';
import { ApiService, Health } from './core/api.service';
import { ConsoleService } from './core/console.service';
import { ConsolePanel } from './layout/console-panel';

@Component({
  selector: 'app-root',
  imports: [RouterOutlet, RouterLink, RouterLinkActive, ConsolePanel],
  changeDetection: ChangeDetectionStrategy.OnPush,
  templateUrl: './app.html',
  styleUrl: './app.scss',
})
export class App {
  private api = inject(ApiService);
  protected readonly console = inject(ConsoleService);
  protected readonly health = signal<Health | null>(null);
  protected readonly healthError = signal(false);
  protected readonly collapsed = signal(false);

  protected readonly nav = [
    { path: '/', icon: 'dashboard', label: "Vue d'ensemble", exact: true },
    { path: '/architecture', icon: 'arch', label: 'Architecture', exact: false },
    { path: '/experiences', icon: 'chart', label: 'Expériences', exact: false },
    { path: '/securite', icon: 'shield', label: 'Sécurité & traces', exact: false },
    { path: '/crypto', icon: 'key', label: 'Cryptographie', exact: false },
    { path: '/laboratoire', icon: 'flask', label: 'Laboratoire', exact: false },
  ];

  constructor() {
    this.console.connect();
    this.loadHealth();
    setInterval(() => this.loadHealth(), 30000);
  }

  loadHealth() {
    this.api.health().subscribe({
      next: (h) => { this.health.set(h); this.healthError.set(false); },
      error: () => this.healthError.set(true),
    });
  }
}
