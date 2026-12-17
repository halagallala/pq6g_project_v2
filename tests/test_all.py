"""Tests de correction : crypto, session, blockchain, edge, simulation. Lancer :  pytest -q"""
import copy
import os
import sys

import pytest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from pq6g import session
from pq6g.blockchain import Ledger, TX_LABEL, encode_tx, parse_tx
from pq6g.config import RunConfig, SCENARIOS, WorkloadConfig
from pq6g.device import Device
from pq6g.edge import Edge
from pq6g.simulator import run_once
from pq6g.suites import get_suite


@pytest.fixture(scope="module", params=["classic", "pq"])
def suite(request):
    return get_suite(request.param)


def make_world(suite, preverify=True, cache=True, block_size=4):
    ledger = Ledger(suite, block_size=block_size)
    edge = Edge(suite, "edge-0", preverify, cache, ledger.get_pk)
    dev = Device("dev-1", "temp_humidity", suite, edge.id, edge.pk)
    ledger.register_device(dev.id, dev.pk)
    return ledger, edge, dev


def open_session(edge, dev):
    pk, _ = edge.lookup_pk(dev.id)
    dev.finish_handshake(edge.handshake(dev.start_handshake(), pk))


# ---------------------------------------------------------------------------------------------- primitives
def test_sign_verify_and_tamper(suite):
    pk, sk = suite.sig_keygen()
    sig = suite.sign(sk, b"message")
    assert suite.verify(pk, b"message", sig)
    assert not suite.verify(pk, b"messagE", sig)
    bad = bytearray(sig); bad[5] ^= 1
    assert not suite.verify(pk, b"message", bytes(bad))
    pk2, _ = suite.sig_keygen()
    assert not suite.verify(pk2, b"message", sig)


def test_kem_agreement(suite):
    pk, sk = suite.kem_keygen()
    ct, ss1 = suite.kem_encaps(pk)
    assert suite.kem_decaps(sk, ct) == ss1 and len(ss1) == 32


def test_fips_sizes():
    s = get_suite("pq", "ML-KEM-768", "ML-DSA-44")
    z = s.sizes
    assert (z["kem_pk"], z["kem_ct"], z["kem_ss"]) == (1184, 1088, 32)       # FIPS 203, ML-KEM-768
    assert (z["sig_pk"], z["sig"]) == (1312, 2420)                           # FIPS 204, ML-DSA-44


# ---------------------------------------------------------------------------------------------- session
def test_handshake_and_aead(suite):
    ledger, edge, dev = make_world(suite)
    open_session(edge, dev)
    tx = dev.build_tx("telemetry", {"T": 20.0}, 1)
    frame = dev.seal_tx(tx, dev.sign_tx(tx))
    r = edge.handle_frame(frame, dev.pk)
    assert r.ok and r.tx == tx


def test_aead_tamper_and_replay_frame(suite):
    ledger, edge, dev = make_world(suite)
    open_session(edge, dev)
    tx = dev.build_tx("telemetry", {"T": 20.0}, 1)
    frame = dev.seal_tx(tx, dev.sign_tx(tx))
    bad = bytearray(frame); bad[-3] ^= 1
    assert edge.handle_frame(bytes(bad), dev.pk).reason == "channel_error"
    assert edge.handle_frame(frame, dev.pk).ok
    assert edge.handle_frame(frame, dev.pk).reason == "channel_error"        # même trame rejouée


def test_handshake_rejects_unregistered_and_forged_hello(suite):
    ledger, edge, dev = make_world(suite)
    ghost = Device("ghost", "alarm", suite, edge.id, edge.pk)
    with pytest.raises(session.HandshakeError):
        edge.handshake(ghost.start_handshake(), None)
    with pytest.raises(session.HandshakeError):                               # clé d'un autre appareil
        edge.handshake(ghost.start_handshake(), dev.pk)


def test_device_rejects_fake_edge(suite):
    """Un faux edge (autre clé de signature) ne peut pas établir de session : le KEM seul n'authentifie pas."""
    ledger, edge, dev = make_world(suite)
    fake = Edge(suite, "edge-0", True, True, ledger.get_pk)                   # même identité, autre clé
    w2 = fake.handshake(dev.start_handshake(), dev.pk)
    with pytest.raises(session.HandshakeError):
        dev.finish_handshake(w2)


# ---------------------------------------------------------------------------------------------- blockchain
def test_ledger_accepts_and_rejects(suite):
    ledger, edge, dev = make_world(suite)
    tx = dev.build_tx("telemetry", {"T": 21}, 1); sig = dev.sign_tx(tx)
    assert ledger.admit(tx, sig) == (True, "")
    assert ledger.admit(tx, sig) == (False, "replay_nonce")
    tx2 = dev.build_tx("telemetry", {"T": 22}, 2)
    bad = bytearray(dev.sign_tx(tx2)); bad[3] ^= 1
    assert ledger.admit(tx2, bytes(bad)) == (False, "bad_signature")
    ghost = Device("ghost", "alarm", suite, edge.id, edge.pk)
    tx3 = ghost.build_tx("alert", {}, 3)
    assert ledger.admit(tx3, ghost.sign_tx(tx3)) == (False, "unknown_device")
    assert ledger.admit(b"not json", b"x") == (False, "malformed")
    assert ledger.rejected == {"replay_nonce": 1, "bad_signature": 1, "unknown_device": 1, "malformed": 1}


def test_edge_cannot_sign_for_device(suite):
    ledger, edge, dev = make_world(suite)
    tx = encode_tx(dev.id, "telemetry", 7, {"T": 99}, 1)
    forged = suite.sign(edge._sk, TX_LABEL + tx)
    assert ledger.admit(tx, forged) == (False, "bad_signature")


def test_chain_validation_and_tamper_detection(suite):
    ledger, edge, dev = make_world(suite)
    for i in range(6):
        tx = dev.build_tx("telemetry", {"T": 20 + i}, i)
        assert ledger.admit(tx, dev.sign_tx(tx))[0]
    while ledger.mempool:
        ledger.seal(1)
    assert ledger.validate_chain(True)[0]
    saved = copy.deepcopy(ledger.chain)
    # 1) altérer une transaction
    blk = next(b for b in ledger.chain if any(parse_tx(t)["k"] == "telemetry" for t, _ in b.txs))
    i = next(i for i, (t, _) in enumerate(blk.txs) if parse_tx(t)["k"] == "telemetry")
    blk.txs[i] = (blk.txs[i][0].replace(b'"T":2', b'"T":9', 1), blk.txs[i][1])
    assert not ledger.validate_chain(True)[0]
    ledger.chain = copy.deepcopy(saved)
    # 2) casser le chaînage
    ledger.chain[2].prev_hash = b"\x01" * 32
    assert not ledger.validate_chain(True)[0]
    ledger.chain = copy.deepcopy(saved)
    # 3) falsifier la signature d'un bloc
    ledger.chain[1].sig = bytes(len(ledger.chain[1].sig))
    assert not ledger.validate_chain(True)[0]
    ledger.chain = copy.deepcopy(saved)
    assert ledger.validate_chain(True)[0]


def test_revalidate_block(suite):
    ledger, edge, dev = make_world(suite)
    tx = dev.build_tx("telemetry", {"T": 1}, 1)
    ledger.admit(tx, dev.sign_tx(tx))
    blk, _ = ledger.seal(1)
    assert ledger.revalidate_block(blk)


# ---------------------------------------------------------------------------------------------- simulation A/B/C
@pytest.mark.parametrize("key", ["A", "B", "C"])
def test_simulation_security_invariants(key):
    wl = WorkloadConfig(n_devices=8, duration_s=40.0, invalid_rate=0.2, excursion_mean_interval_s=6.0,
                        attack_p_alert=1.0, attack_p_near=1.0)
    r = run_once(RunConfig(SCENARIOS[key], wl, seed=3))
    assert r["alerts"] > 0 and r["alert_delivery"] == 1.0          # toute alerte légitime atteint la blockchain
    assert r["att_critical"] > 0 and r["att_critical_rejected"] == r["att_critical"]   # toute attaque ciblée est rejetée
    assert r["tx_committed"] > 0
    assert r["invalid_accept"] == 0            # aucune transaction frauduleuse acceptée
    assert r["valid_reject_rate"] == 0         # aucune transaction légitime rejetée
    assert r["chain_valid"] == 1
    assert r["tx_invalid"] > 0
    if key == "B":
        assert r["early_reject_share"] == 0 and r["invalid_rej_ledger"] == r["tx_invalid"]
    else:
        assert r["early_reject_share"] == 1.0  # tout est rejeté dès l'edge, le registre ne voit rien d'invalide


def test_factory_events_and_risk_levels():
    import random
    from pq6g.iot_scenarios import device_events
    wl = WorkloadConfig(duration_s=300.0, excursion_mean_interval_s=30.0)
    ev = device_events(wl, random.Random(1))
    assert ev and all(e.risk in ("alert", "near", "normal") for e in ev)
    alerts = [e for e in ev if e.kind == "alert"]
    assert alerts and all(e.payload["T"] > wl.t_limit and e.payload["al"] == 1 and e.priority for e in alerts)
    assert all(e.payload["T"] <= wl.t_limit for e in ev if e.kind == "telemetry")
    assert any(e.first_alert for e in alerts) and any(e.risk == "near" for e in ev)


def test_alert_is_not_slower_with_edge_than_without():
    """Dans le même réseau, l'alerte en C (session réutilisée) ne doit pas être plus lente qu'en B (session par transaction)."""
    wl = WorkloadConfig(n_devices=10, duration_s=60.0, excursion_mean_interval_s=15.0)
    b = run_once(RunConfig(SCENARIOS["B"], wl, network="5g_iot", seed=2))
    c = run_once(RunConfig(SCENARIOS["C"], wl, network="5g_iot", seed=2))
    assert c["alert_first_accept_p50_ms"] <= b["alert_first_accept_p50_ms"]


def test_same_workload_in_all_scenarios():
    wl = WorkloadConfig(n_devices=6, duration_s=15.0)
    n = {k: run_once(RunConfig(SCENARIOS[k], wl, seed=5))["tx_total"] for k in "ABC"}
    assert len(set(n.values())) == 1
