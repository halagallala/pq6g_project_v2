"""
Montre, pour 2 capteurs, leur clé publique, la signature de chaque transaction (elle CHANGE à chaque fois),
et ce qui se passe quand on modifie la valeur ou un seul bit de la signature.
Usage :  python show_signatures.py            (ML-DSA, post-quantique)
         python show_signatures.py --classic  (ECDSA, classique : même code, signature de 64 octets)
"""
import argparse

from pq6g.blockchain import Ledger, TX_LABEL, encode_tx
from pq6g.device import Device
from pq6g.edge import Edge
from pq6g.suites import get_suite


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--classic", action="store_true")
    ap.add_argument("--backend", default="auto")
    ap.add_argument("--devices", type=int, default=2, help="nombre de capteurs à créer (défaut 2)")
    a = ap.parse_args()
    suite = get_suite("classic" if a.classic else "pq", backend=a.backend)
    ledger = Ledger(suite, 50)
    edge = Edge(suite, "edge-0", True, True, ledger.get_pk)
    names = ["capteur-A1", "capteur-B2"] + [f"dev-{i:04d}" for i in range(2, max(a.devices, 2))]
    devs = [Device(n, "factory_sensor", suite, edge.id, edge.pk) for n in names[:max(a.devices, 2)]]
    print(f"Suite : {suite.name}   (taille signature = {suite.sizes['sig']} o, clé publique = {suite.sizes['sig_pk']} o)\n")
    for d in devs:
        ledger.register_device(d.id, d.pk)
        print(f"{d.id}: clé publique (début) {d.pk[:12].hex()}…  | clé privée : reste dans l'appareil (jamais envoyée)")
    print()
    print("Chaque capteur signe la MÊME mesure (T=24.1, n=1) : signatures toutes différentes (clés différentes) :")
    for dv in devs:
        t0 = dv.build_tx("telemetry", {"T": 24.1, "H": 47.0, "al": 0}, 1700000000000)
        print(f"  {dv.id:12s} signature (début) {dv.sign_tx(t0)[:12].hex()}…")
        dv.nonce = 0                                   # on remet le compteur à 0 pour la suite
    print()
    d = devs[0]
    txs = []
    for T in (24.1, 24.1, 38.2):                      # même valeur 2 fois, puis une alerte
        tx = d.build_tx("alert" if T > 35 else "telemetry", {"T": T, "H": 47.0, "al": int(T > 35)}, 1700000000000)
        sig = d.sign_tx(tx)
        txs.append((tx, sig))
        print(f"{d.id} n={d.nonce} T={T}: signature (début) {sig[:12].hex()}…  ({len(sig)} o)")
    print("\n=> même température, nonce différent => message différent => signature différente.\n")
    pk = d.pk
    tx, sig = txs[2]
    print("Vérification (clé publique du capteur A1) :")
    print("  1. transaction intacte            :", suite.verify(pk, TX_LABEL + tx, sig))
    tx_mod = tx.replace(b"38.2", b"27.0")
    print("  2. valeur changée 38.2 -> 27.0    :", suite.verify(pk, TX_LABEL + tx_mod, sig))
    b = bytearray(sig); b[len(b) // 2] ^= 1
    print("  3. signature modifiée d'1 bit     :", suite.verify(pk, TX_LABEL + tx, bytes(b)))
    print("  4. vérifiée avec la clé de B2     :", suite.verify(devs[1].pk, TX_LABEL + tx, sig))
    print("\nTrajet réel (l'attaquant envoie sa version masquée AVANT l'alerte légitime, comme dans le simulateur) :")
    wire1 = d.start_handshake(); d.finish_handshake(edge.handshake(wire1, ledger.get_pk(d.id)))
    for label, (t_, s_) in (("valeur masquée", (tx_mod, sig)), ("alerte légitime", (tx, sig))):
        frame = d.seal_raw(t_, s_)
        pk_, _ = edge.lookup_pk(d.id)
        r = edge.handle_frame(frame, pk_)
        reg = ledger.admit(r.tx, r.sig) if r.ok else (None, "—")
        print(f"  {label:16s}: edge -> {'OK' if r.ok else 'REJET ('+r.reason+')'}   registre -> "
              f"{'ACCEPTÉE' if reg[0] else ('(non atteint)' if reg[0] is None else 'REJETÉE ('+reg[1]+')')}")


if __name__ == "__main__":
    main()
