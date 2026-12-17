import { Routes } from '@angular/router';

export const routes: Routes = [
  { path: '', loadComponent: () => import('./pages/overview').then((m) => m.Overview), title: "PQ-6G · Vue d'ensemble" },
  { path: 'architecture', loadComponent: () => import('./pages/architecture').then((m) => m.Architecture), title: 'PQ-6G · Architecture' },
  { path: 'experiences', redirectTo: 'experiences/alert', pathMatch: 'full' },
  { path: 'experiences/:name', loadComponent: () => import('./pages/experiments').then((m) => m.Experiments), title: 'PQ-6G · Expériences' },
  { path: 'securite', loadComponent: () => import('./pages/security').then((m) => m.Security), title: 'PQ-6G · Sécurité & traces' },
  { path: 'crypto', loadComponent: () => import('./pages/crypto').then((m) => m.Crypto), title: 'PQ-6G · Cryptographie' },
  { path: 'laboratoire', loadComponent: () => import('./pages/lab').then((m) => m.Lab), title: 'PQ-6G · Laboratoire' },
  { path: '**', redirectTo: '' },
];
