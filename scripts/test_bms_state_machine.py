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

    print("\n" + "=" * 55)
    print(f"  RESULTAT : {passed}/{tests} tests reussis")
    print(f"  SCORE    : {int((passed/tests)*100)}%")
    if passed == tests:
        print("  PHASE 2 VALIDEE COMPLETEMENT !")
    print("=" * 55)

if __name__ == "__main__":
    run_tests()
