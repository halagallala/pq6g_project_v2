import { ChangeDetectionStrategy, Component, computed, signal } from '@angular/core';

type Zone = 'sensor' | 'edge' | 'ledger' | 'hs' | null;

interface Step { n: number; actor: 'Capteur' | 'Edge' | 'Registre'; zone: Zone; title: string; text: string; onlyAC?: boolean; }

@Component({
  selector: 'app-architecture',
  changeDetection: ChangeDetectionStrategy.OnPush,
  templateUrl: './architecture.html',
  styleUrl: './architecture.scss',
})
export class Architecture {
  protected readonly sc = signal<'A' | 'B' | 'C'>('C');
  protected readonly focus = signal<Zone>(null);
  protected readonly playing = signal(true);

  protected readonly pq = computed(() => this.sc() !== 'A');
  protected readonly relay = computed(() => this.sc() === 'B');
  protected readonly sigAlg = computed(() => (this.pq() ? 'ML-DSA-44' : 'ECDSA-P256'));
  protected readonly kemAlg = computed(() => (this.pq() ? 'ML-KEM-768' : 'ECDH-P256'));
  protected readonly sigSize = computed(() => (this.pq() ? '2 420 o' : '64 o'));
  protected readonly pkSize = computed(() => (this.pq() ? '1 312 o' : '65 o'));

  protected readonly edgeSteps = computed(() => {
    const r = this.relay();
    return [
      { t: '① Déchiffre la trame', s: 'AES-256-GCM, étiquette vérifiée', on: true },
      { t: '② Pré-vérifie', s: `session · compteur n · signature ${this.sigAlg()}`, on: !r },
      { t: '③ Cache des clés publiques', s: 'pas de requête au registre', on: !r },
      { t: '④ Regroupe en lot', s: '10 tx ou 20 ms', on: !r },
      { t: '⑤ Priorité aux alertes', s: 'une alerte vide le lot aussitôt', on: !r },
    ];
  });

  protected readonly steps: Step[] = [
    { n: 1, actor: 'Capteur', zone: 'sensor', title: 'Mesure', text: 'Le capteur mesure la température T et l\'humidité H de la zone de stockage (toutes les 2 s).' },
    { n: 2, actor: 'Capteur', zone: 'sensor', title: 'Construit la transaction', text: '{"d": capteur, "k": type, "n": compteur+1, "p": {T, H, al}, "t": heure}. Si T > 35 °C, c\'est une alerte.' },
    { n: 3, actor: 'Capteur', zone: 'sensor', title: 'Signe', text: 'Signature avec sa clé privée (jamais transmise). Différente à chaque fois, liée au contenu.' },
    { n: 4, actor: 'Capteur', zone: 'hs', title: 'Chiffre', text: 'AES-256-GCM avec la clé de session issue du handshake ML-KEM (secret partagé capteur ↔ edge).' },
    { n: 5, actor: 'Edge', zone: 'edge', title: 'Déchiffre', text: 'L\'étiquette GCM garantit qu\'aucun octet n\'a été modifié en transit.' },
    { n: 6, actor: 'Edge', zone: 'edge', title: 'Pré-vérifie', text: 'Capteur = session ? compteur n > dernier ? signature valide ? Sinon rejet précoce.', onlyAC: true },
    { n: 7, actor: 'Edge', zone: 'edge', title: 'Met en lot', text: 'Lot de 10 transactions ou 20 ms. Une alerte vide le lot immédiatement.', onlyAC: true },
    { n: 8, actor: 'Registre', zone: 'ledger', title: 'Revérifie seul', text: 'Le registre ne fait pas confiance à l\'edge : capteur enregistré, compteur, signature.' },
    { n: 9, actor: 'Registre', zone: 'ledger', title: 'Scelle le bloc', text: '≤ 50 tx ou 250 ms, aussitôt si alerte. Hachage précédent, racine de Merkle, signature admin.' },
    { n: 10, actor: 'Registre', zone: 'ledger', title: 'Audit', text: 'Toute la chaîne peut être réauditée : une falsification d\'historique est détectée.' },
  ];

  protected readonly sensors = [
    { id: 'dev-0001', T: '22,3', H: '48', alert: false },
    { id: 'dev-0002', T: '33,8', H: '45', alert: false, near: true },
    { id: 'dev-0003', T: '36,4', H: '41', alert: true },
    { id: 'dev-0004', T: '21,8', H: '50', alert: false },
  ];

  protected readonly attacks = [
    { k: 'mask_alert', cible: 'alerte', what: 'remplace T par 27 °C pour masquer le dépassement', why: 'bad_signature' },
    { k: 'replay_normal', cible: 'alerte / normal', what: 'rejoue une ancienne transaction (vraie signature)', why: 'replay_nonce' },
    { k: 'forge_alarm', cible: 'proche du seuil', what: 'remplace T par 39 °C : fausse alarme', why: 'bad_signature' },
    { k: 'bad_sig', cible: 'tout', what: 'inverse un bit de la signature', why: 'bad_signature' },
    { k: 'tampered', cible: 'mesure normale', what: 'modifie un octet du message', why: 'bad_signature' },
  ];

  sensorPath(i: number) {
    const y = 155 + i * 110;
    return `M282,${y} C360,${y} 360,310 432,310`;
  }

  toggleAnim(svg: SVGSVGElement) {
    if (this.playing()) svg.pauseAnimations();
    else svg.unpauseAnimations();
    this.playing.set(!this.playing());
  }

  setFocus(z: Zone) {
    this.focus.set(this.focus() === z ? null : z);
  }

  dim(z: Exclude<Zone, null>) {
    const f = this.focus();
    return f !== null && f !== z;
  }
}
