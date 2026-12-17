import { ChangeDetectionStrategy, Component, computed, input, signal } from '@angular/core';
import { Row } from '../core/api.service';
import { fmt } from '../core/format';

/** Tableau de données triable, avec mise en couleur du scénario (A/B/C) et défilement. */
@Component({
  selector: 'app-data-table',
  changeDetection: ChangeDetectionStrategy.OnPush,
  template: `
    <div class="wrap" [style.max-height.px]="maxHeight()">
      <table>
        <thead>
          <tr>
            @for (c of columns(); track c) {
              <th (click)="sortBy(c)" [class.num]="isNum(c)" [title]="c">
                {{ c }}
                @if (sort().col === c) { <span class="arrow">{{ sort().dir > 0 ? '▲' : '▼' }}</span> }
              </th>
            }
          </tr>
        </thead>
        <tbody>
          @for (r of sorted(); track $index) {
            <tr>
              @for (c of columns(); track c) {
                <td [class.num]="isNum(c)">
                  @if (c === 'label' && scenarioOf(r[c]); as sc) {
                    <span class="lbl"><i class="sc-dot sc-{{ sc }}"></i>{{ r[c] }}</span>
                  } @else if (c === 'status') {
                    <span class="chip" [class.good]="r[c] === 'committed'" [class.critical]="String(r[c]).startsWith('rejected')">
                      {{ r[c] === 'committed' ? '✔' : '✖' }} {{ r[c] }}
                    </span>
                  } @else {
                    {{ fmt(r[c]) }}
                  }
                </td>
              }
            </tr>
          }
        </tbody>
      </table>
    </div>
    <div class="foot">{{ rows().length }} lignes</div>
  `,
  styles: [`
    :host { display: block; }
    .wrap { overflow: auto; border: 1px solid var(--border); border-radius: 10px; }
    table { border-collapse: collapse; width: 100%; font-size: 12.5px; }
    th { position: sticky; top: 0; background: var(--surface-2); text-align: left; font-weight: 600; color: var(--ink-2);
         padding: 8px 10px; border-bottom: 1px solid var(--border); cursor: pointer; white-space: nowrap;
         max-width: 220px; overflow: hidden; text-overflow: ellipsis; }
    th:hover { color: var(--green-700); }
    td { padding: 6px 10px; border-bottom: 1px solid var(--border); white-space: nowrap; }
    tr:hover td { background: var(--green-50); }
    .num { text-align: right; font-variant-numeric: tabular-nums; }
    .arrow { font-size: 9px; color: var(--green-600); }
    .lbl { display: inline-flex; align-items: center; gap: 6px; font-weight: 600; }
    .foot { font-size: 11.5px; color: var(--ink-3); margin-top: 6px; text-align: right; }
    .chip { font-size: 11px; padding: 0 8px; }
  `],
})
export class DataTable {
  readonly columns = input.required<string[]>();
  readonly rows = input.required<Row[]>();
  readonly maxHeight = input(420);
  protected readonly sort = signal<{ col: string | null; dir: number }>({ col: null, dir: 1 });
  protected readonly fmt = fmt;
  protected readonly String = String;

  protected readonly sorted = computed(() => {
    const { col, dir } = this.sort();
    const rows = this.rows();
    if (!col) return rows;
    return [...rows].sort((a, b) => {
      const x = a[col], y = b[col];
      if (x === y) return 0;
      if (x === null) return 1;
      if (y === null) return -1;
      return (x < y ? -1 : 1) * dir;
    });
  });

  isNum(c: string) {
    return this.rows().some((r) => typeof r[c] === 'number');
  }

  scenarioOf(v: unknown): string | null {
    const s = String(v ?? '');
    return /^[ABC]([+\-\s]|$)/.test(s) ? s[0] : null;
  }

  sortBy(c: string) {
    this.sort.update((s) => ({ col: c, dir: s.col === c ? -s.dir : 1 }));
  }
}
