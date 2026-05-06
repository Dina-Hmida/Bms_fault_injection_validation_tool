#!/usr/bin/env python3
"""
Phase 1 - CAN Communication Test
Author: Dina Hmida - ENTECOM
"""

import sys
import os
import time

sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))

from src.can_interface import CANInterface


def run_tests():
    print("=" * 55)
    print("  PHASE 1 - CAN COMMUNICATION TEST")
    print("  Author: Dina Hmida - ENTECOM")
    print("=" * 55)

    can_bus = CANInterface()
    tests   = 0
    passed  = 0

    # ─────────────────────────────────────────────
    # TEST 1 — Connexion à vcan0
    # ─────────────────────────────────────────────
    tests += 1
    print(f"\n[TEST {tests}] Connexion à vcan0")
    ok = can_bus.connect()
    print(f"  Attendu : True | Obtenu : {ok}")
    print(f"  {'PASS' if ok else 'FAIL'}")
    if ok: passed += 1

    # ─────────────────────────────────────────────
    # TEST 2 — Envoi message simple (ID=0x100)
    # ─────────────────────────────────────────────
    tests += 1
    print(f"\n[TEST {tests}] Envoi message CAN ID=0x100")
    data = [0x01, 0x02, 0x03, 0x04, 0x05, 0x06, 0x07, 0x08]
    ok = can_bus.send(0x100, data)
    print(f"  Data    : {[hex(b) for b in data]}")
    print(f"  Attendu : True | Obtenu : {ok}")
    print(f"  {'PASS' if ok else 'FAIL'}")
    if ok: passed += 1

    # ─────────────────────────────────────────────
    # TEST 3 — Envoi message BMS STATUS (ID=0x180)
    # ─────────────────────────────────────────────
    tests += 1
    print(f"\n[TEST {tests}] Envoi BMS STATUS ID=0x180")
    # voltage=3.7 → int(3.7*10)=37, temp=25, dtc=0, state=0
    data = [37, 25, 0, 0, 0, 0, 0, 0]
    ok = can_bus.send(0x180, data)
    print(f"  Data    : {data}  (V=3.7V T=25C DTC=0 State=NORMAL)")
    print(f"  Attendu : True | Obtenu : {ok}")
    print(f"  {'PASS' if ok else 'FAIL'}")
    if ok: passed += 1

    # ─────────────────────────────────────────────
    # TEST 4 — Envoi message FAULT (ID=0x101)
    # ─────────────────────────────────────────────
    tests += 1
    print(f"\n[TEST {tests}] Envoi FAULT MESSAGE ID=0x101")
    # Simuler overvoltage : voltage=4.5 → 45, dtc=1, state=FAULT=1
    data = [45, 30, 1, 1, 0, 0, 0, 0]
    ok = can_bus.send(0x101, data)
    print(f"  Data    : {data}  (V=4.5V T=30C DTC=1 State=FAULT)")
    print(f"  Attendu : True | Obtenu : {ok}")
    print(f"  {'PASS' if ok else 'FAIL'}")
    if ok: passed += 1

    # ─────────────────────────────────────────────
    # TEST 5 — Envoi données tronquées (> 8 octets)
    # ─────────────────────────────────────────────
    tests += 1
    print(f"\n[TEST {tests}] Envoi données > 8 octets (troncature)")
    data_long = [0x01, 0x02, 0x03, 0x04, 0x05, 0x06, 0x07, 0x08, 0x09, 0x10]
    ok = can_bus.send(0x100, data_long)
    print(f"  Data    : {data_long} → tronqué à 8 octets")
    print(f"  Attendu : True | Obtenu : {ok}")
    print(f"  {'PASS' if ok else 'FAIL'}")
    if ok: passed += 1

    # ─────────────────────────────────────────────
    # TEST 6 — Envoi multiple (burst de 5 messages)
    # ─────────────────────────────────────────────
    tests += 1
    print(f"\n[TEST {tests}] Burst — 5 messages consécutifs")
    all_ok = True
    for i in range(5):
        data = [i, i+1, i+2, 0, 0, 0, 0, 0]
        ok_i = can_bus.send(0x200, data)
        print(f"  [{i}] Data={data[:3]}... → {'OK' if ok_i else 'FAIL'}")
        if not ok_i:
            all_ok = False
        time.sleep(0.1)
    print(f"  {'PASS' if all_ok else 'FAIL'}")
    if all_ok: passed += 1

    # ─────────────────────────────────────────────
    # TEST 7 — Déconnexion propre
    # ─────────────────────────────────────────────
    tests += 1
    print(f"\n[TEST {tests}] Déconnexion propre")
    try:
        can_bus.disconnect()
        ok = True
    except Exception as e:
        print(f"  Erreur : {e}")
        ok = False
    print(f"  Attendu : True | Obtenu : {ok}")
    print(f"  {'PASS' if ok else 'FAIL'}")
    if ok: passed += 1

    # ─────────────────────────────────────────────
    # TEST 8 — Envoi sans connexion (bus=None)
    # ─────────────────────────────────────────────
    tests += 1
    print(f"\n[TEST {tests}] Envoi sans connexion active")
    can_bus2 = CANInterface()
    # NE PAS appeler connect() → bus=None
    ok = not can_bus2.send(0x100, [0x01, 0x02])
    print(f"  Attendu : False (bus None) | Obtenu : {not ok}")
    print(f"  {'PASS' if ok else 'FAIL'}")
    if ok: passed += 1

    # ─────────────────────────────────────────────
    # RÉSULTAT FINAL
    # ─────────────────────────────────────────────
    print("\n" + "=" * 55)
    print(f"  RÉSULTAT : {passed}/{tests} tests réussis")
    print(f"  SCORE    : {int((passed/tests)*100)}%")
    if passed == tests:
        print("  PHASE 1 VALIDÉE COMPLÈTEMENT !")
    print("=" * 55)


if __name__ == "__main__":
    # S'assurer que vcan0 est actif avant de lancer
    print("⚠️  Assure-toi que vcan0 est actif :")
    print("   sudo modprobe vcan")
    print("   sudo ip link add dev vcan0 type vcan 2>/dev/null || true")
    print("   sudo ip link set up vcan0\n")
    run_tests()
