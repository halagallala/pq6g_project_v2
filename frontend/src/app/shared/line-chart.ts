import { ChangeDetectionStrategy, Component, computed, input, signal } from '@angular/core';
import { fmt, niceTicks } from '../core/format';
import { ChartBase, TIP_STYLES, TIP_TEMPLATE } from './chart-base';

export interface LineSeries {
  key: string;
  name: string;
  color: string;
  points: { x: number; y: number | null }[];
}

/** Courbes (axe X numérique, éventuellement logarithmique), réticule + infobulle, étiquettes en bout de courbe. */
@Component({
  selector: 'app-line-chart',
  changeDetection: ChangeDetectionStrategy.OnPush,
  template: `
    @if (showLegend() && series().length > 1) {
      <div class="legend">
        @for (s of series(); track s.key) {
          <span><i class="sc-dot" [style.background]="s.color"></i>{{ s.name }}</span>
        }
      </div>
    }
    <svg [attr.width]="width()" [attr.height]="height()" role="img" [attr.aria-label]="ariaLabel()"
         (mousemove)="onMove($event)" (mouseleave)="onLeave()">
      <g class="grid">
        @for (t of geo().yt; track t.v) {
          <line [attr.x1]="geo().pl" [attr.x2]="geo().xr" [attr.y1]="t.y" [attr.y2]="t.y"></line>
        }
      </g>
      <g class="axis">
        @for (t of geo().yt; track t.v) {
          <text [attr.x]="geo().pl - 8" [attr.y]="t.y + 4" text-anchor="end">{{ t.label }}</text>
        }
        <text class="unit" [attr.x]="geo().pl - 8" y="10" text-anchor="end">{{ unit() }}</text>
        @for (t of geo().xt; track t.v) {
          <text [attr.x]="t.x" [attr.y]="height() - 26" text-anchor="middle">{{ t.label }}</text>
        }
        <text class="unit" [attr.x]="(geo().pl + geo().xr) / 2" [attr.y]="height() - 6" text-anchor="middle">{{ xLabel() }}</text>
      </g>
      <line class="base" [attr.x1]="geo().pl" [attr.x2]="geo().xr" [attr.y1]="geo().y0" [attr.y2]="geo().y0"></line>
      @if (hx() !== null) {
        <line class="cross" [attr.x1]="geo().xs[hx()!].x" [attr.x2]="geo().xs[hx()!].x" [attr.y1]="geo().pt" [attr.y2]="geo().y0"></line>
      }
      @for (s of geo().lines; track s.key) {
        <path [attr.d]="s.d" fill="none" [attr.stroke]="s.color" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"></path>
        @for (p of s.pts; track $index) {
          <circle [attr.cx]="p.x" [attr.cy]="p.y" [attr.r]="hx() === p.i ? 5.5 : 4" [attr.fill]="s.color" stroke="var(--surface)" stroke-width="2"></circle>
        }
        @if (s.end) {
          <text class="endlab" [attr.x]="s.end.x + 8" [attr.y]="s.end.y + 4">{{ s.key }}</text>
        }
      }
    </svg>
    ${TIP_TEMPLATE}
  `,
  styles: [TIP_STYLES, `.legend { margin-bottom: 8px; } .cross { stroke: var(--ink-3); stroke-dasharray: 3 3; } svg { cursor: crosshair; }
    .endlab { font-size: 12px; font-weight: 700; fill: var(--ink); }`],
})
export class LineChart extends ChartBase {
  readonly series = input.required<LineSeries[]>();
  readonly unit = input('');
  readonly xLabel = input('');
  readonly logX = input(false);
  readonly logY = input(false);
  readonly showLegend = input(true);
  readonly height = input(280);
  readonly ariaLabel = input('graphique en courbes');
  protected readonly hx = signal<number | null>(null);

  protected readonly geo = computed(() => {
    const W = this.width(), H = this.height();
    const pl = 56, pt = 18, pb = 44, xr = W - 28;
    const y0 = H - pb;
    const ser = this.series();
    const xsRaw = [...new Set(ser.flatMap((s) => s.points.map((p) => p.x)))].sort((a, b) => a - b);
    const log = this.logX() && xsRaw.every((x) => x > 0);
    const tx = (x: number) => (log ? Math.log10(x) : x);
    const xmin = tx(xsRaw[0] ?? 0), xmax = tx(xsRaw[xsRaw.length - 1] ?? 1);
    const X = (x: number) => pl + 10 + ((tx(x) - xmin) / (xmax - xmin || 1)) * (xr - pl - 20);
    const ys = ser.flatMap((s) => s.points.map((p) => p.y)).filter((v): v is number => v !== null && isFinite(v));
    const logy = this.logY() && ys.length > 0 && ys.every((v) => v > 0);
    let yt: number[];
    let Y: (v: number) => number;
    if (logy) {
      const lo = Math.floor(Math.log10(Math.min(...ys))), hi = Math.ceil(Math.log10(Math.max(...ys)));
      yt = [];
      for (let e = lo; e <= Math.max(hi, lo + 1); e++) yt.push(Math.pow(10, e));
      const a = Math.log10(yt[0]), b = Math.log10(yt[yt.length - 1]);
      Y = (v: number) => y0 - ((Math.log10(v) - a) / (b - a)) * (y0 - pt);
    } else {
      yt = niceTicks(Math.min(0, ...ys), Math.max(...ys, 0) || 1, 5);
      const ytop = yt[yt.length - 1], ybot = yt[0];
      Y = (v: number) => y0 - ((v - ybot) / (ytop - ybot)) * (y0 - pt);
    }
    const lines = ser.map((s) => {
      const pts = s.points
        .filter((p) => p.y !== null && isFinite(p.y as number))
        .sort((a, b) => a.x - b.x)
        .map((p) => ({ x: X(p.x), y: Y(p.y as number), i: xsRaw.indexOf(p.x) }));
      return {
        key: s.key, color: s.color, pts,
        d: pts.map((p, i) => `${i ? 'L' : 'M'}${p.x},${p.y}`).join(' '),
        end: pts[pts.length - 1],
      };
    });
    return {
      pl, pt, y0, xr,
      yt: yt.map((v) => ({ v, y: Y(v), label: fmt(v) })),
      xt: xsRaw.map((v) => ({ v, x: X(v), label: fmt(v) })),
      xs: xsRaw.map((v) => ({ v, x: X(v) })),
      lines,
    };
  });

  onMove(ev: MouseEvent) {
    const svg = ev.currentTarget as SVGElement;
    const mx = ev.clientX - svg.getBoundingClientRect().left;
    const xs = this.geo().xs;
    if (!xs.length) return;
    let best = 0;
    xs.forEach((p, i) => { if (Math.abs(p.x - mx) < Math.abs(xs[best].x - mx)) best = i; });
    this.hx.set(best);
    const xv = xs[best].v;
    const u = this.unit();
    this.showTip(ev, `${this.xLabel() || 'x'} = ${fmt(xv)}`, this.series().map((s) => {
      const p = s.points.find((q) => q.x === xv);
      return { color: s.color, label: s.name, value: p?.y == null ? '—' : `${fmt(p.y)} ${u}` };
    }));
  }

  onLeave() {
    this.hx.set(null);
    this.hideTip();
  }
}
