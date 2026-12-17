import { ChangeDetectionStrategy, Component, computed, effect, inject, signal } from '@angular/core';
import { ApiService, Table } from '../core/api.service';
import { SCENARIO_COLORS } from '../core/format';
import { BarChart, BarSeries } from '../shared/bar-chart';

const OPS: Record<string, string> = {
  sig_keygen: 'génération clé signature', sign: 'signer', verify: 'vérifier',
  kem_keygen: 'génération clé KEM', kem_encaps: 'encapsuler', kem_decaps: 'décapsuler',
};

@Component({
  selector: 'app-crypto',
  imports: [BarChart],
  changeDetection: ChangeDetectionStrategy.OnPush,
  template: `
    <div class="page-head">
      <span class="eyebrow">Cryptographie · bench_primitives.py</span>
      <h1>Le coût de chaque opération cryptographique</h1>
      <p>La suite classique (A) et la suite
        post-quantique (B, C). ML-DSA vérifie plus vite qu'ECDSA mais signe 2 à 3 fois plus lentement — et ses objets sont bien plus gros.</p>
    </div>
    @if (error(); as e) { <div class="empty">⚠ {{ e }}</div> }
    @else if (table(); as t) {
      <section class="card">
        <div class="card-title">
          <div><h3>Temps par opération ({{ q() === 'p50_ms' ? 'médiane' : '95e percentile' }})</h3><div class="sub">{{ t.file }}</div></div>
          <div class="tabs inner">
            <button [class.active]="q() === 'p50_ms'" (click)="q.set('p50_ms')">p50</button>
            <button [class.active]="q() === 'p95_ms'" (click)="q.set('p95_ms')">p95</button>
          </div>
        </div>
        <app-bar-chart [categories]="chart().cats" [series]="chart().series" unit="ms" [height]="320" ariaLabel="temps des primitives" />
      </section>
      <section class="card">
          <div class="card-title"><div><h3>Tailles</h3></div></div>
          <table class="sz">
            <thead><tr><th>Objet</th><th class="n"><i class="sc-dot sc-A"></i> classique</th><th class="n"><i class="sc-dot sc-C"></i> post-quantique</th></tr></thead>
            <tbody>
              @for (r of sizes(); track r.op) {
                <tr><td>{{ r.op }}</td><td class="n">{{ r.a }}</td><td class="n">{{ r.p }}</td></tr>
              }
            </tbody>
          </table>
      </section>
    } @else { <div class="empty">Chargement…</div> }
  `,
  styles: [`:host { display: block; > * + * { margin-top: 18px; } }
    .tabs.inner { margin: 0; }
    .sz { width: 100%; border-collapse: collapse; font-size: 13px;
      th { text-align: left; color: var(--ink-2); font-weight: 600; padding: 8px; border-bottom: 1px solid var(--border); }
      td { padding: 8px; border-bottom: 1px solid var(--border); }
      .n { text-align: right; font-variant-numeric: tabular-nums; } b { color: var(--orange-700); } }`],
})
export class Crypto {
  private api = inject(ApiService);
  protected readonly table = signal<Table | null>(null);
  protected readonly error = signal<string | null>(null);
  protected readonly q = signal<'p50_ms' | 'p95_ms'>('p50_ms');

  private suites = computed(() => [...new Set((this.table()?.rows ?? []).map((r) => String(r['suite'])))]);

  protected readonly chart = computed(() => {
    const rows = this.table()?.rows ?? [];
    const ops = [...new Set(rows.map((r) => String(r['operation'])))];
    const series: BarSeries[] = this.suites().map((s) => {
      const pq = s.startsWith('ML-');
      return {
        key: s, name: pq ? `${s} (B, C)` : `${s} (A)`, color: pq ? SCENARIO_COLORS['C'] : SCENARIO_COLORS['A'],
        values: ops.map((o) => (rows.find((r) => r['suite'] === s && r['operation'] === o)?.[this.q()] as number) ?? null),
      };
    });
    return { cats: ops.map((o) => OPS[o] ?? o), series };
  });

  protected readonly sizes = computed(() => {
    const rows = this.table()?.rows ?? [];
    const [cl, pq] = [this.suites().find((s) => !s.startsWith('ML-')), this.suites().find((s) => s.startsWith('ML-'))];
    const label: Record<string, string> = { sign: 'Signature', verify: 'Clé publique de signature', kem_keygen: 'Clé publique KEM', kem_encaps: 'Chiffré KEM' };
    return Object.keys(label).map((op) => {
      const a = String(rows.find((r) => r['suite'] === cl && r['operation'] === op)?.['taille'] ?? '');
      const p = String(rows.find((r) => r['suite'] === pq && r['operation'] === op)?.['taille'] ?? '');
      return { op: label[op], a: a || '—', p: p || '—' };
    });
  });

  constructor() {
    effect(() => {
      this.api.dataVersion();
      this.api.primitives().subscribe({
        next: (t) => { this.table.set(t); this.error.set(null); },
        error: (e) => this.error.set(e?.error?.detail ?? 'Erreur'),
      });
    });
  }
}
