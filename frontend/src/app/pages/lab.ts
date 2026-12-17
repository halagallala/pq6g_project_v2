import { ChangeDetectionStrategy, Component, inject, signal } from '@angular/core';
import { DatePipe, KeyValuePipe } from '@angular/common';
import { FormsModule } from '@angular/forms';
import { ApiService, CommandSpec } from '../core/api.service';
import { ConsoleService } from '../core/console.service';

/** Icônes SVG (tracés 24×24), pour ne pas dépendre d'une police emoji. */
const ICONS: Record<string, string> = {
  tests: 'M9 3h6M10 3v6L4 19a1.5 1.5 0 0 0 1.3 2h13.4A1.5 1.5 0 0 0 20 19l-6-10V3M8 14l2 2 4-4',
  bench: 'M12 8v5l3 2M9 2h6M12 2v2M12 22a9 9 0 1 0 0-18 9 9 0 0 0 0 18z',
  demo: 'M7 4l12 8-12 8z',
  signatures: 'M3 21c3 0 4-3 6-3s2 3 5 3M14 4l6 6-9 9H5v-6z',
  trace: 'M4 6h16M4 12h10M4 18h7M18 14l3 3-3 3',
  benchmark: 'M4 20V10M10 20V4M16 20v-7M22 20H2',
  analyze: 'M3 17l6-6 4 4 8-8M15 7h6v6',
};

@Component({
  selector: 'app-lab',
  imports: [FormsModule, KeyValuePipe, DatePipe],
  changeDetection: ChangeDetectionStrategy.OnPush,
  template: `
    <div class="page-head">
      <span class="eyebrow">Laboratoire</span>
      <h1>Relancer les scripts du projet</h1>
      <p>Chaque carte lance un script Python du backend. La sortie s'affiche en direct dans la console en bas de page ;
        les pages de résultats se rechargent automatiquement à la fin des commandes qui régénèrent des fichiers.
        Une seule commande à la fois.</p>
    </div>

    <section class="pipeline card">
      <b>Ordre conseillé pour l'article :</b>
      @for (s of ['tests', 'bench', 'benchmark', 'analyze', 'trace']; track s; let last = $last) {
        <span class="chip green"><svg class="si" viewBox="0 0 24 24"><path [attr.d]="icons[s]"/></svg>{{ cmds()[s]?.title ?? s }}</span>@if (!last) { <span class="arrow">→</span> }
      }
    </section>

    <section class="cmds">
      @for (c of cmds() | keyvalue: keep; track c.key) {
        <article class="card cmd" [class.busy]="console.running()?.command === c.key">
          <header>
            <span class="ic"><svg viewBox="0 0 24 24"><path [attr.d]="icons[c.key]"/></svg></span>
            <div><h3>{{ c.value.title }}</h3><p>{{ c.value.desc }}</p>
              @if (c.value.refresh) { <span class="refresh">↻ met à jour les résultats</span> }</div>
          </header>
          @if ((c.value.params | keyvalue).length) {
            <div class="params">
              @for (p of c.value.params | keyvalue: keep; track p.key) {
                @if (p.value.type === 'bool') {
                  <label class="chk"><input type="checkbox" [(ngModel)]="form[c.key][p.key]"> {{ p.key }}</label>
                } @else if (p.value.type === 'choice') {
                  <label class="field">{{ p.key }}
                    <select [(ngModel)]="form[c.key][p.key]">
                      @for (o of p.value.choices; track o) { <option [value]="o">{{ o }}</option> }
                    </select>
                  </label>
                } @else {
                  <label class="field">{{ p.key }}
                    <input type="number" [min]="p.value.min ?? null" [max]="p.value.max ?? null" [step]="p.value.type === 'int' ? 1 : 0.5" [(ngModel)]="form[c.key][p.key]">
                  </label>
                }
              }
            </div>
          }
          <footer>
            <code>{{ cmdline(c.key) }}</code>
            @if (console.running()?.command === c.key) {
              <button class="btn sm" (click)="console.stop()">■ Arrêter</button>
            } @else {
              <button class="btn primary sm" [disabled]="!!console.running()" (click)="run(c.key)">▶ Lancer</button>
            }
          </footer>
        </article>
      }
    </section>

    <section class="card">
      <div class="card-title"><div><h3>Historique des commandes</h3><div class="sub">depuis le démarrage de l'API</div></div></div>
      <table class="hist">
        <thead><tr><th>Début</th><th>Commande</th><th>Statut</th><th class="n">Durée</th></tr></thead>
        <tbody>
          @for (j of console.jobs(); track j.id) {
            <tr>
              <td>{{ j.started * 1000 | date: 'HH:mm:ss' }}</td>
              <td><code>{{ j.cmdline }}</code></td>
              <td>
                @switch (j.status) {
                  @case ('running') { <span class="chip orange">⟳ en cours</span> }
                  @case ('done') { <span class="chip good">✔ terminé</span> }
                  @case ('stopped') { <span class="chip warn">■ arrêté</span> }
                  @default { <span class="chip critical">✖ échec (code {{ j.returncode }})</span> }
                }
              </td>
              <td class="n">{{ j.ended ? ((j.ended - j.started).toFixed(1) + ' s') : '…' }}</td>
            </tr>
          } @empty { <tr><td colspan="4" class="muted">Aucune commande lancée.</td></tr> }
        </tbody>
      </table>
    </section>
  `,
  styles: [`:host { display: block; > * + * { margin-top: 18px; } }
    .pipeline { display: flex; flex-wrap: wrap; align-items: center; gap: 8px; padding: 14px 18px; font-size: 13px;
      .arrow { color: var(--ink-3); } }
    .cmds { display: grid; grid-template-columns: repeat(auto-fill, minmax(340px, 1fr)); gap: 18px; }
    .cmd { position: relative; display: flex; flex-direction: column; gap: 14px; transition: border-color .2s;
      &.busy { border-color: var(--orange-500); box-shadow: 0 0 0 3px var(--orange-100); }
      header { display: flex; gap: 12px; align-items: flex-start; }
      .ic { width: 40px; height: 40px; border-radius: 11px; background: var(--green-100); display: grid; place-items: center; flex: none;
        svg { width: 20px; height: 20px; fill: none; stroke: var(--green-700); stroke-width: 1.8; stroke-linecap: round; stroke-linejoin: round; } }
      h3 { font-size: 15px; } p { margin: 2px 0 0; color: var(--ink-2); font-size: 12.5px; }
      .params { display: flex; flex-wrap: wrap; gap: 10px; align-items: flex-end;
        input[type=number] { width: 96px; } }
      .chk { display: inline-flex; gap: 6px; align-items: center; font-size: 12.5px; color: var(--ink-2); padding-bottom: 6px; }
      footer { margin-top: auto; display: flex; gap: 10px; align-items: center; justify-content: space-between;
        code { font-size: 11px; color: var(--ink-2); background: var(--surface-2); border: 1px solid var(--border); border-radius: 6px; padding: 4px 8px;
          overflow: hidden; text-overflow: ellipsis; white-space: nowrap; } }
      .refresh { display: inline-block; margin-top: 4px; font-size: 11px; color: var(--green-600); font-weight: 600; }
      footer .btn { white-space: nowrap; flex: none; }
      footer code { min-width: 0; flex: 1; } }
    .si { width: 13px; height: 13px; fill: none; stroke: currentColor; stroke-width: 2; stroke-linecap: round; stroke-linejoin: round; }
    .hist { width: 100%; border-collapse: collapse; font-size: 12.5px;
      th { text-align: left; color: var(--ink-2); padding: 6px 8px; border-bottom: 1px solid var(--border); font-weight: 600; }
      td { padding: 6px 8px; border-bottom: 1px solid var(--border); } .n { text-align: right; } }`],
})
export class Lab {
  private api = inject(ApiService);
  protected readonly console = inject(ConsoleService);
  protected readonly cmds = signal<Record<string, CommandSpec>>({});
  protected readonly icons = ICONS;
  protected form: Record<string, Record<string, unknown>> = {};
  protected keep = () => 0;

  constructor() {
    this.api.meta().subscribe((m) => {
      for (const [k, c] of Object.entries(m.commands)) {
        this.form[k] = Object.fromEntries(Object.entries(c.params).map(([p, s]) => [p, s.default]));
      }
      this.cmds.set(m.commands);
    });
    this.console.refreshJobs();
  }

  cmdline(k: string) {
    const c = this.cmds()[k];
    const parts: string[] = [];
    for (const [p, s] of Object.entries(c.params)) {
      const v = this.form[k]?.[p];
      if (s.type === 'bool') { if (v) parts.push(s.flag); } else parts.push(`${s.flag} ${v}`);
    }
    const base: Record<string, string> = {
      tests: 'python -m pytest -q', bench: 'python bench_primitives.py', demo: 'python demo.py', signatures: 'python show_signatures.py',
      trace: 'python trace_run.py', benchmark: 'python run_benchmark.py', analyze: 'python analyze.py',
    };
    return [base[k] ?? k, ...parts].join(' ');
  }

  run(k: string) {
    this.console.run(k, { ...this.form[k] });
  }
}
