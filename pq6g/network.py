"""Modèle de liaison : fragmentation en paquets, pertes, retransmissions, délai. Déterministe via un RNG fourni."""
from __future__ import annotations

import random
from dataclasses import dataclass

from .config import LinkProfile


@dataclass
class TxResult:
    time_s: float        # durée écoulée jusqu'à la livraison complète
    packets: int         # paquets utiles
    retx: int            # paquets retransmis
    wire_bytes: int      # octets réellement émis sur le lien (en-têtes + retransmissions compris)


def transmit(link: LinkProfile, nbytes: int, rng: random.Random) -> TxResult:
    payload = link.mtu - link.header
    npk = max(1, -(-nbytes // payload))
    wire = nbytes + npk * link.header
    retx, max_rounds = 0, 0
    if link.loss > 0:
        for _ in range(npk):
            rounds = 0
            while rng.random() < link.loss:     # chaque perte = une retransmission supplémentaire
                rounds += 1
            retx += rounds
            max_rounds = max(max_rounds, rounds)
    avg_pkt = wire / npk
    wire_total = wire + int(retx * avg_pkt)
    rto = max(2 * link.latency_s + avg_pkt * 8 / link.bw_bps, 0.005)   # temporisation de retransmission
    t = link.latency_s + wire_total * 8 / link.bw_bps + max_rounds * rto
    return TxResult(t, npk, retx, wire_total)
