import { Injectable, computed, inject, signal } from '@angular/core';
import { ApiService, Job } from './api.service';

export interface ConsoleLine {
  seq: number;
  ts: number;
  stream: 'stdout' | 'stderr' | 'cmd' | 'exit' | 'http' | 'system' | 'local';
  job: string | null;
  text: string;
}

/**
 * Console en direct : s'abonne au flux SSE /api/console/stream du backend.
 * Toutes les sorties des scripts Python, les requêtes HTTP et les événements système y arrivent.
 */
@Injectable({ providedIn: 'root' })
export class ConsoleService {
  private api = inject(ApiService);
  private es?: EventSource;
  private localSeq = 1e9;

  readonly lines = signal<ConsoleLine[]>([]);
  readonly connected = signal(false);
  readonly open = signal(true);
  readonly jobs = signal<Job[]>([]);
  readonly running = computed(() => this.jobs().find((j) => j.status === 'running') ?? null);
  readonly unread = signal(0);

  private readonly MAX = 4000;

  connect() {
    if (this.es) return;
    this.es = new EventSource('/api/console/stream');
    this.es.onopen = () => {
      this.connected.set(true);
      this.lines.set([]);
      this.refreshJobs();
    };
    this.es.onerror = () => this.connected.set(false);
    this.es.onmessage = (m) => {
      const evt = JSON.parse(m.data) as ConsoleLine;
      this.push(evt);
      if (evt.stream === 'cmd' || evt.stream === 'exit') this.refreshJobs(evt.stream === 'exit' ? evt.job : null);
    };
  }

  private push(evt: ConsoleLine) {
    this.lines.update((l) => {
      const next = l.length >= this.MAX ? l.slice(l.length - this.MAX + 1) : l.slice();
      next.push(evt);
      return next;
    });
    if (!this.open()) this.unread.update((n) => n + 1);
  }

  local(text: string, stream: ConsoleLine['stream'] = 'local') {
    this.push({ seq: this.localSeq++, ts: Date.now() / 1000, stream, job: null, text });
  }

  refreshJobs(finishedJob: string | null = null) {
    this.api.jobs().subscribe((jobs) => {
      this.jobs.set(jobs);
      if (finishedJob) {
        const j = jobs.find((x) => x.id === finishedJob);
        if (j?.refresh && j.status === 'done') this.api.bumpData();
      }
    });
  }

  run(command: string, args: Record<string, unknown>) {
    this.open.set(true);
    this.api.startJob(command, args).subscribe({
      next: () => this.refreshJobs(),
      error: (e) => this.local(`✖ ${e?.error?.detail ?? e.message}`, 'stderr'),
    });
  }

  stop() {
    const j = this.running();
    if (j) this.api.stopJob(j.id).subscribe(() => this.refreshJobs());
  }

  clear() {
    this.api.clearConsole().subscribe();
    this.lines.set([]);
  }

  toggle() {
    this.open.update((o) => !o);
    if (this.open()) this.unread.set(0);
  }
}
