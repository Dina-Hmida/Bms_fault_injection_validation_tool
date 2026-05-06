#!/usr/bin/env python3
"""
Phase 4 - Validator Engine Test Complet
Author: Dina Hmida - ENTECOM
Tests : D1-D5, E1-E5, F1-F4 (fault_memory), G1-G4 (boundary), I5 (pipeline)
"""
import sys, os, time
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))

from src.config_manager   import ConfigManager
from src.bms_simulator    import BMSSimulator, BMSState
from src.fault_injector   import FaultInjector
from src.validator_engine import ValidatorEngine, Verdict
from src.dbc_parser       import DBCParser

def fresh(config):
    bms = BMSSimulator(config)
    inj = FaultInjector(bms)
    val = ValidatorEngine(bms, inj)
    return bms, inj, val

def run_all_tests():
    print("=" * 65)
    print("  PHASE 4 - VALIDATOR ENGINE COMPLET")
    print("  Author: Dina Hmida - ENTECOM")
    print("=" * 65)

    config = ConfigManager()
    total  = 0
    passed = 0

    # ══════════════════════════════════════════════
    # D1-D5 — validate_scenario (OV)
    # ══════════════════════════════════════════════
    total += 1
    print("\n[D1-D5] validate_scenario — OVERVOLTAGE_001")
    bms, inj, val = fresh(config)
    r = val.validate_scenario({
        "id": "OVERVOLTAGE_001", "name": "Overvoltage Fault",
        "type": "overvoltage",
        "parameters": {"voltage": 4.5, "duration_ms": 3000},
        "expected_response": {"dtc_flag": 1}
    })
    ok = r.verdict == Verdict.PASS
    print(f"  => {'PASS ✅' if ok else 'FAIL ❌'}")
    if ok: passed += 1

    # ══════════════════════════════════════════════
    # D1-D5 — validate_scenario (OT)
    # ══════════════════════════════════════════════
    total += 1
    print("\n[D1-D5] validate_scenario — OVERTEMPERATURE_001")
    bms, inj, val = fresh(config)
    r = val.validate_scenario({
        "id": "OVERTEMP_001", "name": "Overtemperature Fault",
        "type": "overtemperature",
        "parameters": {"temperature": 75, "duration_ms": 3000},
        "expected_response": {"dtc_flag": 2}
    })
    ok = r.verdict == Verdict.PASS
    print(f"  => {'PASS ✅' if ok else 'FAIL ❌'}")
    if ok: passed += 1

    # ══════════════════════════════════════════════
    # E1 — Late Detection
    # ══════════════════════════════════════════════
    total += 1
    print("\n[E1] Edge Case — Late Detection")
    bms, inj, val = fresh(config)
    r = val.validate_late_detection("overvoltage", 4.5, -1)
    ok = r.verdict == Verdict.FAIL   # FAIL attendu = late détectée
    print(f"  => {'PASS ✅ (late détectée)' if ok else 'FAIL ❌'}")
    if ok: passed += 1

    # ══════════════════════════════════════════════
    # E2 — Missing Recovery
    # ══════════════════════════════════════════════
    total += 1
    print("\n[E2] Edge Case — Missing Recovery")
    bms, inj, val = fresh(config)
    r = val.validate_missing_recovery()
    ok = r.verdict == Verdict.PASS
    print(f"  => {'PASS ✅' if ok else 'FAIL ❌'}")
    if ok: passed += 1

    # ══════════════════════════════════════════════
    # E3 — Incorrect DTC
    # ══════════════════════════════════════════════
    total += 1
    print("\n[E3] Edge Case — Incorrect DTC")
    bms, inj, val = fresh(config)
    r = val.validate_incorrect_dtc("overvoltage", 99)
    ok = r.verdict == Verdict.FAIL   # FAIL attendu = mauvais DTC détecté
    print(f"  => {'PASS ✅ (incorrect DTC détecté)' if ok else 'FAIL ❌'}")
    if ok: passed += 1

    # ══════════════════════════════════════════════
    # E4 — State Stuck
    # ══════════════════════════════════════════════
    total += 1
    print("\n[E4] Edge Case — State Stuck")
    bms, inj, val = fresh(config)
    r = val.validate_state_stuck("overvoltage", 4.5)
    ok = r.verdict == Verdict.PASS
    print(f"  => {'PASS ✅' if ok else 'FAIL ❌'}")
    if ok: passed += 1

    # ══════════════════════════════════════════════
    # E5 — False Positive
    # ══════════════════════════════════════════════
    total += 1
    print("\n[E5] Edge Case — False Positive")
    bms, inj, val = fresh(config)
    r = val.validate_false_positive()
    ok = r.verdict == Verdict.PASS
    print(f"  => {'PASS ✅' if ok else 'FAIL ❌'}")
    if ok: passed += 1

    # ══════════════════════════════════════════════
    # F1 — OV + OT simultanés
    # ══════════════════════════════════════════════
    total += 1
    print("\n[F1] Combined — OV + OT simultanés (fault_memory)")
    bms, inj, val = fresh(config)
    r = val.validate_combined_ov_ot()
    ok = r.verdict == Verdict.PASS
    print(f"  => {'PASS ✅' if ok else 'FAIL ❌'}")
    if ok: passed += 1

    # ══════════════════════════════════════════════
    # F2 — OV puis UV séquentiels
    # ══════════════════════════════════════════════
    total += 1
    print("\n[F2] Combined — OV puis UV séquentiels (fault_memory)")
    bms, inj, val = fresh(config)
    r = val.validate_combined_ov_uv()
    ok = r.verdict == Verdict.PASS
    print(f"  => {'PASS ✅' if ok else 'FAIL ❌'}")
    if ok: passed += 1

    # ══════════════════════════════════════════════
    # F3 — OT + Sensor Stuck
    # ══════════════════════════════════════════════
    total += 1
    print("\n[F3] Combined — OT + Sensor Stuck (fault_memory)")
    bms, inj, val = fresh(config)
    r = val.validate_combined_ot_sensor()
    ok = r.verdict == Verdict.PASS
    print(f"  => {'PASS ✅' if ok else 'FAIL ❌'}")
    if ok: passed += 1

    # ══════════════════════════════════════════════
    # F4 — CommLoss + OV
    # ══════════════════════════════════════════════
    total += 1
    print("\n[F4] Combined — CommLoss + OV (fault_memory)")
    bms, inj, val = fresh(config)
    r = val.validate_combined_comm_ov()
    ok = r.verdict == Verdict.PASS
    print(f"  => {'PASS ✅' if ok else 'FAIL ❌'}")
    if ok: passed += 1

    # ══════════════════════════════════════════════
    # G1-G4 — Boundary Tests
    # ══════════════════════════════════════════════
    boundary_tests = [
        ("G1", "voltage",     4.21, "FAULT",  1),
        ("G2", "voltage",     4.19, "NORMAL", 0),
        ("G3", "temperature", 60.1, "FAULT",  2),
        ("G4", "voltage",     3.0,  "NORMAL", 0),
        ("G5", "voltage",     2.99, "FAULT",  3),
    ]
    for label, signal, value, exp_state, exp_dtc in boundary_tests:
        total += 1
        print(f"\n[{label}] Boundary : {signal}={value} → {exp_state} DTC={exp_dtc}")
        bms, inj, val = fresh(config)
        r = val.validate_boundary(label, signal, value, exp_state, exp_dtc)
        ok = r.verdict == Verdict.PASS
        print(f"  => {'PASS ✅' if ok else 'FAIL ❌'}")
        if ok: passed += 1

    # ══════════════════════════════════════════════
    # I5 — Full Pipeline
    # ══════════════════════════════════════════════
    total += 1
    print("\n[I5] Full Pipeline : JSON → Inject → BMS → CAN → DBC → Validate → Report")
    bms, inj, val = fresh(config)
    dbc = DBCParser("config/bms.dbc")
    scenarios = config.get_fault_scenarios()
    sc = next((s for s in scenarios if s["id"] == "OVERVOLTAGE_001"), None)
    r = val.validate_full_pipeline(sc, dbc_parser=dbc)
    ok = r.verdict == Verdict.PASS
    print(f"  => {'PASS ✅' if ok else 'FAIL ❌'}")
    if ok: passed += 1

    # ══════════════════════════════════════════════
    # RAPPORT FINAL
    # ══════════════════════════════════════════════
    # Fusionner tous les résultats dans val pour le rapport
    val.generate_report("reports/validation_report.txt")

    score = int((passed / total) * 100)
    print("\n" + "=" * 65)
    print(f"  RÉSULTAT : {passed}/{total} tests réussis")
    print(f"  SCORE    : {score}%")
    if passed == total:
        print("  PHASE 4 VALIDÉE COMPLÈTEMENT ! 🎉")
    else:
        print("  Voir les FAIL ci-dessus.")
    print("=" * 65)

if __name__ == "__main__":
    run_all_tests()
