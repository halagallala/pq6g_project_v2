#!/usr/bin/env python
"""
Démonstration pas à pas (temps réel, sans simulateur) : usine stockant des matières inflammables.
Un capteur de température/humidité (ESP32 « virtuel ») envoie ses mesures ; quand la température dépasse la
limite, il envoie une ALERTE signée. Des attaques tentent de masquer le dépassement ou de déclencher une fausse alarme.

    python demo.py            # post-quantique : ML-KEM-768 + ML-DSA-44 + AES-256-GCM
    python demo.py --classic  # référence : ECDH P-256 + ECDSA P-256 + AES-256-GCM
"""
from __future__ import annotations

import argparse
import copy

from pq6g.blockchain import Ledger, TX_LABEL, encode_tx, parse_tx
from pq6g.device import Device
from pq6g.edge import Edge
from pq6g.suites import get_suite
from pq6g.utils import Timer

T_LIMIT = 35.0


def title(s):
    print("\n" + "=" * 100 + f"\n{s}\n" + "=" * 100)


def hx(b: bytes, n=16):
    return b[:n].hex() + ("…" if len(b) > n else "") + f"  ({len(b)} octets)"


def send(dev: Device, edge: Edge, ledger: Ledger, tx: bytes, sig: bytes, label: str, via_edge=True):
    """Envoie (tx, sig) de l'appareil à l'edge puis au registre ; affiche chaque décision."""
    print(f"\n--- {label}")
    if via_edge:
        frame = dev.seal_raw(tx, sig)
        print(f"  [appareil] trame AES-256-GCM : {hx(frame)}")
        pk, _ = edge.lookup_pk(dev.id)
        with Timer() as t:
            r = edge.handle_frame(frame, pk)
        print(f"  [edge]     pré-vérification : {'OK' if r.ok else 'REJET (' + r.reason + ')'}  ({t.dt * 1e3:.3f} ms)")
        if not r.ok:
            print("  [registre] (jamais atteint : rejet précoce par l'edge)")
            return False
        tx, sig = r.tx, r.sig
    with Timer() as t:
        ok, why = ledger.admit(tx, sig)
    print(f"  [registre] vérification indépendante : {'ACCEPTÉE' if ok else 'REJETÉE (' + why + ')'}  ({t.dt * 1e3:.3f} ms)")
    return ok


def measure(dev: Device, T: float, H: float, ts: int):
    over = T > T_LIMIT
    tx = dev.build_tx("alert" if over else "telemetry", {"T": T, "H": H, "al": int(over)}, ts)
    return tx, dev.sign_tx(tx)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--classic", action="store_true")
    ap.add_argument("--backend", default="auto")
    a = ap.parse_args()
    suite = get_suite("classic" if a.classic else "pq", backend=a.backend)

    title(f"0. Suite cryptographique : {suite.name}")
    for k, v in suite.sizes.items():
        print(f"   {k:8s} = {v:6d} octets")

    title(f"1. Provisionnement (permissionné) : capteurs de l'usine enregistrés dans la blockchain (limite = {T_LIMIT} °C)")
    ledger = Ledger(suite, block_size=4)
    edge = Edge(suite, "edge-0", preverify=True, pk_cache=True, registry_lookup=ledger.get_pk)
    s1 = Device("capteur-stockage-solvants-A1", "factory_sensor", suite, edge.id, edge.pk)
    s2 = Device("capteur-stockage-aerosols-B2", "factory_sensor", suite, edge.id, edge.pk)
    for d in (s1, s2):
        ledger.register_device(d.id, d.pk)
        print(f"   enregistré : {d.id:32s} clé publique {hx(d.pk, 8)}")
    while ledger.mempool:
        ledger.seal(0)

    title("2. Ouverture de session : ML-KEM (secret commun) + ML-DSA (identité) -> HKDF -> AES-256-GCM")
    d = s1
    with Timer() as t1:
        w1 = d.start_handshake()
    print(f"   Capteur -> Edge : HELLO {hx(w1)}  [clé KEM éphémère + signature du capteur]   {t1.dt * 1e3:.2f} ms")
    pk, _ = edge.lookup_pk(d.id)
    with Timer() as t2:
        w2 = edge.handshake(w1, pk)
    print(f"   Edge -> Capteur : REPLY {hx(w2)}  [chiffré KEM + signature de l'edge]     {t2.dt * 1e3:.2f} ms")
    with Timer() as t3:
        d.finish_handshake(w2)
    print(f"   Capteur : signature de l'edge vérifiée, secret décapsulé, clés dérivées      {t3.dt * 1e3:.2f} ms")
    print(f"   Session {d.channel.sid.hex()} établie des deux côtés.")
    s2.finish_handshake(edge.handshake(s2.start_handshake(), edge.lookup_pk(s2.id)[0]))

    title("3. Mesures légitimes : température normale, puis DÉPASSEMENT de la limite -> alerte prioritaire")
    ts = 1_700_000_000_000
    for T, H in ((24.1, 48.0), (31.8, 47.5), (34.6, 47.0)):
        tx, sig = measure(d, T, H, ts); ts += 2000
        d.last_normal = (tx, sig)
        send(d, edge, ledger, tx, sig, f"mesure normale T={T} °C")
    alert_tx, alert_sig = measure(d, 38.2, 46.5, ts); ts += 2000
    print(f"\n   Le capteur détecte T=38.2 °C > {T_LIMIT} °C et signe : {alert_tx.decode()}")
    print(f"   signature {hx(alert_sig, 8)}")

    title("4. Attaques ciblées : chacune doit être REJETÉE (et l'alerte légitime doit passer)")
    # 4a masquer le dépassement : valeur altérée APRÈS signature
    masked = encode_tx(d.id, "telemetry", d.nonce, {"T": 27.0, "H": 46.5, "al": 0}, parse_tx(alert_tx)["t"])
    send(d, edge, ledger, masked, alert_sig, "4a. MASQUER le dépassement : T=38.2 remplacé par 27.0 après signature")
    # 4b rejeu d'une valeur normale pendant l'alerte
    old_tx, old_sig = d.last_normal
    send(d, edge, ledger, old_tx, old_sig, "4b. REJEU d'une ancienne valeur normale pendant l'alerte")
    # 4c l'alerte légitime arrive ensuite
    ok = send(d, edge, ledger, alert_tx, alert_sig, "4c. ALERTE LÉGITIME (arrive après les attaques)")
    print(f"\n   => l'alerte légitime est {'bien inscrite dans la blockchain' if ok else 'PERDUE (problème!)'}")
    # 4d fausse alarme : valeur altérée vers le haut
    tx, sig = measure(s2, 33.9, 52.0, ts); ts += 2000
    fake = encode_tx(s2.id, "alert", s2.nonce, {"T": 39.0, "H": 52.0, "al": 1}, parse_tx(tx)["t"])
    send(s2, edge, ledger, fake, sig, "4d. FAUSSE ALARME : T=33.9 transformé en 39.0 (alerte) après signature")
    send(s2, edge, ledger, tx, sig, "4d-bis. la mesure légitime de ce capteur passe normalement")
    # 4e signature corrompue
    tx, sig = measure(d, 25.0, 48.0, ts); ts += 2000
    bad = bytearray(sig); bad[len(bad) // 2] ^= 1
    send(d, edge, ledger, tx, bytes(bad), "4e. signature corrompue (1 bit modifié)")
    # 4f edge malveillant
    forged_tx = encode_tx(d.id, "telemetry", 999, {"T": 20.0, "H": 40.0, "al": 0}, ts)
    send(d, edge, ledger, forged_tx, suite.sign(edge._sk, TX_LABEL + forged_tx),
         "4f. edge MALVEILLANT signant « tout va bien » à la place du capteur (envoi direct au registre)", via_edge=False)
    # 4g capteur inconnu
    ghost = Device("capteur-intrus-99", "factory_sensor", suite, edge.id, edge.pk)
    tx = ghost.build_tx("alert", {"T": 40.0, "H": 50.0, "al": 1}, ts)
    send(ghost, edge, ledger, tx, ghost.sign_tx(tx), "4g. capteur NON enregistré (envoi direct au registre)", via_edge=False)

    title("5. Indépendance de la blockchain : l'edge est compromis et relaie sans vérifier")
    lax = Edge(suite, "edge-compromis", preverify=False, pk_cache=False, registry_lookup=ledger.get_pk)
    d2 = Device(s1.id, "factory_sensor", suite, lax.id, lax.pk)
    d2.pk, d2._sk, d2.nonce = s1.pk, s1._sk, 50
    d2.finish_handshake(lax.handshake(d2.start_handshake(), d2.pk))
    tx, sig = measure(d2, 22.0, 45.0, ts)
    bad_sig = bytearray(sig); bad_sig[10] ^= 0xFF
    send(d2, lax, ledger, tx, bytes(bad_sig), "5. signature invalide relayée par un edge qui NE VÉRIFIE PAS")

    title("6. Scellement du bloc et contrôle de validité de la chaîne")
    while ledger.mempool:
        b, _ = ledger.seal(1_700_000_010_000)
        print(f"   bloc #{b.height} scellé : {len(b.txs)} transactions, {b.size_bytes()} octets, hash {b.hash().hex()[:16]}…")
    with Timer() as t:
        ok, msg = ledger.validate_chain(full=True)
    print(f"   audit complet de la chaîne : {msg}  ({t.dt * 1e3:.2f} ms)")
    print(f"   rejets du registre par motif : {ledger.rejected}")
    print(f"   rejets précoces de l'edge   : {edge.stats['early_rejects']}")

    title("7. Falsification de l'historique : effacer l'alerte déjà inscrite")
    victim = next(b for b in ledger.chain if any(parse_tx(t)["k"] == "alert" for t, _ in b.txs))
    i = next(i for i, (t, _) in enumerate(victim.txs) if parse_tx(t)["k"] == "alert")
    saved = copy.copy(victim.txs[i])
    victim.txs[i] = (victim.txs[i][0].replace(b'"T":38.2', b'"T":27.0', 1), victim.txs[i][1])
    ok, msg = ledger.validate_chain(full=True)
    print(f"   après modification du bloc #{victim.height} : {msg}   -> {'DÉTECTÉ' if not ok else 'NON DÉTECTÉ (problème!)'}")
    victim.txs[i] = saved
    ok, msg = ledger.validate_chain(full=True)
    print(f"   après restauration : {msg}")
    print("\nDémo terminée.")


if __name__ == "__main__":
    main()
