import { Directive, ElementRef, OnDestroy, OnInit, inject, signal } from '@angular/core';

export interface Tip {
  x: number;
  y: number;
  title: string;
  lines: { color?: string; label: string; value: string }[];
}

/** Mesure la largeur du conteneur pour dessiner le SVG à la bonne taille (texte net). */
@Directive()
export abstract class ChartBase implements OnInit, OnDestroy {
  protected host = inject(ElementRef<HTMLElement>);
  protected readonly width = signal(640);
  protected readonly tip = signal<Tip | null>(null);
  private ro?: ResizeObserver;

  ngOnInit() {
    this.ro = new ResizeObserver((e) => {
      const w = Math.floor(e[0].contentRect.width);
      if (w > 0) this.width.set(w);
    });
    this.ro.observe(this.host.nativeElement);
  }

  ngOnDestroy() {
    this.ro?.disconnect();
  }

  protected showTip(ev: MouseEvent, title: string, lines: Tip['lines']) {
    const r = (this.host.nativeElement as HTMLElement).getBoundingClientRect();
    this.tip.set({ x: ev.clientX - r.left, y: ev.clientY - r.top, title, lines });
  }

  protected hideTip() {
    this.tip.set(null);
  }
}

export const TIP_STYLES = `
:host { display: block; position: relative; width: 100%; }
svg { display: block; overflow: visible; font-family: var(--font); }
.axis text { fill: var(--ink-2); font-size: 11.5px; }
.grid line { stroke: var(--border); stroke-width: 1; }
.base { stroke: var(--border-strong); stroke-width: 1; }
.unit { fill: var(--ink-3); font-size: 11px; }
.tip {
  position: absolute; pointer-events: none; z-index: 5; min-width: 150px;
  background: var(--surface); border: 1px solid var(--border-strong); border-radius: 10px;
  box-shadow: 0 6px 20px rgba(23,51,43,.14); padding: 8px 10px; font-size: 12px;
  transform: translate(12px, -50%);
}
.tip .t { font-weight: 650; margin-bottom: 4px; color: var(--ink); }
.tip .l { display: flex; align-items: center; gap: 6px; color: var(--ink-2); white-space: nowrap; }
.tip .l b { margin-left: auto; padding-left: 12px; color: var(--ink); font-weight: 600; font-variant-numeric: tabular-nums; }
.tip .sw { width: 9px; height: 9px; border-radius: 2px; flex: none; }
`;

export const TIP_TEMPLATE = `
@if (tip(); as t) {
  <div class="tip" [style.left.px]="t.x" [style.top.px]="t.y">
    <div class="t">{{ t.title }}</div>
    @for (l of t.lines; track $index) {
      <div class="l">@if (l.color) {<span class="sw" [style.background]="l.color"></span>}{{ l.label }}<b>{{ l.value }}</b></div>
    }
  </div>
}`;
