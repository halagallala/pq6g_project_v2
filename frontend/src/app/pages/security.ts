import { ChangeDetectionStrategy, Component, computed, effect, inject, signal } from '@angular/core';
import { KeyValuePipe } from '@angular/common';
import { FormsModule } from '@angular/forms';
import { RouterLink } from '@angular/router';
import { ApiService, Trace } from '../core/api.service';
import { SCENARIO_COLORS, SCENARIO_NAMES, fmt } from '../core/format';
import { DataTable } from '../shared/data-table';
import { TimelineChart } from '../shared/timeline-chart';

@Component({
  selector: 'app-security',
  imports: [FormsModule, KeyValuePipe, RouterLink, DataTable, TimelineChart],
  changeDetection: ChangeDetectionStrategy.OnPush,
  templateUrl: './security.html',
  styleUrl: './security.scss',
})
export class Security {
  private api = inject(ApiService);
  protected readonly sc = signal<'A' | 'B' | 'C'>('C');
  protected readonly trace = signal<Trace | null>(null);
  protected readonly error = signal<string | null>(null);
  protected readonly device = signal<string>('');
  protected readonly kind = signal<string>('');
  protected readonly status = signal<string>('');
  protected readonly search = signal<string>('');
  protected readonly fmt = fmt;
  protected readonly names = SCENARIO_NAMES;
  protected readonly colors = SCENARIO_COLORS;

  protected readonly devRows = computed(() => {
    const t = this.trace();
    return t ? t.rows.filter((r) => r['dev'] === this.device()) : [];
  });

  protected readonly filtered = computed(() => {
    const t = this.trace();
    if (!t) return [];
    const k = this.kind(), s = this.status(), q = this.search().toLowerCase();
    return t.rows.filter((r) =>
      (!k || r['tkind'] === k) &&
      (!s || String(r['status']).startsWith(s)) &&
      (!q || Object.values(r).some((v) => String(v ?? '').toLowerCase().includes(q))));
  });

  protected readonly attackRows = computed(() => {
    const t = this.trace();
    if (!t) return [];
    return Object.entries(t.stats.attacks).map(([k, a]) => ({ k, ...a }));
  });

  constructor() {
    effect(() => {
      const s = this.sc();
      this.api.dataVersion();
      this.error.set(null);
      this.api.trace(s).subscribe({
        next: (t) => {
          this.trace.set(t);
          if (!t.stats.devices.includes(this.device())) {
            // capteur par défaut : celui qui a le plus d'alertes
            const counts = t.stats.devices.map((d) => [d, t.rows.filter((r) => r['dev'] === d && r['tkind'] !== 'telemetry').length] as const);
            counts.sort((a, b) => b[1] - a[1]);
            this.device.set(counts[0]?.[0] ?? '');
          }
        },
        error: (e) => { this.trace.set(null); this.error.set(e?.error?.detail ?? 'Erreur de chargement'); },
      });
    });
  }
}
