#!/usr/bin/env python3
"""
Phase 2 - BMS State Machine Test
Author: Dina Hmida - ENTECOM
"""
import sys
import os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))

from src.config_manager import ConfigManager
from src.bms_simulator import BMSSimulator, BMSState

def run_tests():
    print("=" * 55)
    print("  PHASE 2 - BMS STATE MACHINE VALIDATION")
    print("  Author: Dina Hmida - ENTECOM")
    print("=" * 55)

    config = ConfigManager()
    bms    = BMSSimulator(config)
    tests  = 0
    passed = 0

    # Test 1 : etat initial
    tests += 1
    ok = bms.state == BMSState.NORMAL
    print(f"\n[TEST {tests}] Etat initial")
    print(f"  Attendu : NORMAL | Obtenu : {bms.state.name}")
    print(f"  {'PASS' if ok else 'FAIL'}")
    if ok: passed += 1

    # Test 2 : overvoltage
    tests += 1
    bms.voltage = 4.5
    bms.check_faults()
    ok = bms.state == BMSState.FAULT and bms.dtc_flag == 1
    print(f"\n[TEST {tests}] Overvoltage (4.5V > 4.2V)")
    print(f"  Attendu : FAULT DTC=1 | Obtenu : {bms.state.name} DTC={bms.dtc_flag}")
    print(f"  {'PASS' if ok else 'FAIL'}")
    if ok: passed += 1

    # Test 3 : FAULT -> SAFE
    tests += 1
    bms.update_state_machine()
    ok = bms.state == BMSState.SAFE
    print(f"\n[TEST {tests}] Transition FAULT -> SAFE")
    print(f"  Attendu : SAFE | Obtenu : {bms.state.name}")
    print(f"  {'PASS' if ok else 'FAIL'}")
    if ok: passed += 1

    # Test 4 : overtemperature
    tests += 1
    bms2 = BMSSimulator(config)
    bms2.temperature = 75
    bms2.check_faults()
    ok = bms2.state == BMSState.FAULT and bms2.dtc_flag == 2
    print(f"\n[TEST {tests}] Overtemperature (75C > 60C)")
    print(f"  Attendu : FAULT DTC=2 | Obtenu : {bms2.state.name} DTC={bms2.dtc_flag}")
    print(f"  {'PASS' if ok else 'FAIL'}")
    if ok: passed += 1

    # Test 5 : undervoltage
    tests += 1
    bms3 = BMSSimulator(config)
    bms3.voltage = 2.5
    bms3.check_faults()
    ok = bms3.state == BMSState.FAULT and bms3.dtc_flag == 3
    print(f"\n[TEST {tests}] Undervoltage (2.5V < 3.0V)")
    print(f"  Attendu : FAULT DTC=3 | Obtenu : {bms3.state.name} DTC={bms3.dtc_flag}")
    print(f"  {'PASS' if ok else 'FAIL'}")
    if ok: passed += 1

    # Test 6 : recovery -> normal
    tests += 1
    bms4 = BMSSimulator(config)
    bms4.voltage = 4.5
    bms4.check_faults()
    bms4.update_state_machine()
    bms4.voltage = 3.7
    bms4.update_state_machine()
    bms4.update_state_machine()
    ok = bms4.state == BMSState.NORMAL
    print(f"\n[TEST {tests}] Cycle complet -> NORMAL")
    print(f"  Attendu : NORMAL | Obtenu : {bms4.state.name}")
    print(f"  {'PASS' if ok else 'FAIL'}")
    if ok: passed += 1

   # ✅ Test 7 : DTC reset (BON ENDROIT)
    tests += 1
    ok = bms4.dtc_flag == 0
    print(f"\n[TEST {tests}] DTC reset apres recovery")
    print(f"  Attendu : DTC=0 | Obtenu : DTC={bms4.dtc_flag}")
    print(f"  {'PASS' if ok else 'FAIL'}")
    if ok: passed += 1

    print("\n" + "=" * 55)
    print(f"  RESULTAT : {passed}/{tests} tests reussis")
    print(f"  SCORE    : {int((passed/tests)*100)}%")
    if passed == tests:
        print("  PHASE 2 VALIDEE COMPLETEMENT !")
    print("=" * 55)
    # ══════════════════════════════════════════════
    # BOUNDARY TESTS — Phase 2
    # ══════════════════════════════════════════════

    # G1 — V = 4.21V (juste au-dessus → FAULT)
    tests += 1
    print(f"\n[G1] Boundary : V = 4.21V (juste au-dessus de 4.2V)")
    bms_g1 = BMSSimulator(config)
    bms_g1.voltage = 4.21
    bms_g1.check_faults()
    print(f"  V={bms_g1.voltage}V → state={bms_g1.state.name} DTC={bms_g1.dtc_flag}")
    ok = bms_g1.state == BMSState.FAULT and bms_g1.dtc_flag == 1
    print(f"  Attendu : FAULT DTC=1 → {'PASS ✅' if ok else 'FAIL ❌'}")
    if ok: passed += 1

    # G2 — V = 4.19V (juste en dessous → NORMAL)
    tests += 1
    print(f"\n[G2] Boundary : V = 4.19V (juste en dessous de 4.2V)")
    bms_g2 = BMSSimulator(config)
    bms_g2.voltage = 4.19
    bms_g2.check_faults()
    print(f"  V={bms_g2.voltage}V → state={bms_g2.state.name} DTC={bms_g2.dtc_flag}")
    ok = bms_g2.state == BMSState.NORMAL and bms_g2.dtc_flag == 0
    print(f"  Attendu : NORMAL DTC=0 → {'PASS ✅' if ok else 'FAIL ❌'}")
    if ok: passed += 1

    # G3 — T = 60.1°C (juste au-dessus → FAULT)
    tests += 1
    print(f"\n[G3] Boundary : T = 60.1°C (juste au-dessus de 60°C)")
    bms_g3 = BMSSimulator(config)
    bms_g3.temperature = 60.1
    bms_g3.check_faults()
    print(f"  T={bms_g3.temperature}°C → state={bms_g3.state.name} DTC={bms_g3.dtc_flag}")
    ok = bms_g3.state == BMSState.FAULT and bms_g3.dtc_flag == 2
    print(f"  Attendu : FAULT DTC=2 → {'PASS ✅' if ok else 'FAIL ❌'}")
    if ok: passed += 1

    # G4 — V = 3.0V exact (sur le seuil → NORMAL car 3.0 < 3.0 = False)
    tests += 1
    print(f"\n[G4] Boundary : V = 3.0V exact (sur le seuil Vmin)")
    bms_g4 = BMSSimulator(config)
    bms_g4.voltage = 3.0
    bms_g4.check_faults()
    print(f"  V={bms_g4.voltage}V → state={bms_g4.state.name} DTC={bms_g4.dtc_flag}")
    ok = bms_g4.state == BMSState.NORMAL and bms_g4.dtc_flag == 0
    print(f"  Attendu : NORMAL DTC=0 (3.0 < 3.0 → False) → {'PASS ✅' if ok else 'FAIL ❌'}")
    print(f"  ⚠ Note : 3.0V exact n'est PAS undervoltage car condition stricte V < 3.0")
    if ok: passed += 1

    # G5 — V = 2.99V (juste en dessous de Vmin → FAULT DTC=3)
    tests += 1
    print(f"\n[G5] Boundary : V = 2.99V (juste en dessous de Vmin=3.0V)")
    bms_g5 = BMSSimulator(config)
    bms_g5.voltage = 2.99
    bms_g5.check_faults()
    print(f"  V={bms_g5.voltage}V → state={bms_g5.state.name} DTC={bms_g5.dtc_flag}")
    ok = bms_g5.state == BMSState.FAULT and bms_g5.dtc_flag == 3
    print(f"  Attendu : FAULT DTC=3 → {'PASS ✅' if ok else 'FAIL ❌'}")
    if ok: passed += 1
if __name__ == "__main__":
    run_tests()

