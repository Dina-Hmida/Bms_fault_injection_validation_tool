#!/usr/bin/env python3
"""
Phase 3 - Fault Injector Validation Test (Complet)
Author: Dina Hmida - ENTECOM
Tests : C1, C2, C3, C4, C5, C6, F1, F2, F3, F4
"""
import sys, os, time
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))

from src.config_manager import ConfigManager
from src.bms_simulator  import BMSSimulator, BMSState
from src.fault_injector import FaultInjector

def fresh(config):
    """Crée un BMS + Injector propres pour chaque test."""
    bms = BMSSimulator(config)
    inj = FaultInjector(bms)
    return bms, inj

def check(label, condition):
    status = "PASS ✅" if condition else "FAIL ❌"
    print(f"  {status}  {label}")
    return condition

def run_tests():
    print("=" * 65)
    print("  PHASE 3 - FAULT INJECTOR VALIDATION COMPLETE")
    print("  Author: Dina Hmida - ENTECOM")
    print("=" * 65)

    config  = ConfigManager()
    total   = 0
    passed  = 0

    # ══════════════════════════════════════════════
    # C1 — Overvoltage
    # ══════════════════════════════════════════════
    total += 1
    print(f"\n[C1] Injection Overvoltage (4.5V)")
    bms, inj = fresh(config)
    inj.inject_overvoltage(4.5, 3000)
    time.sleep(0.3)
    bms._apply_injected_faults()
    bms.check_faults()
    ok = (check("voltage == 4.5V",        bms.voltage     == 4.5)         and
          check("state  == FAULT",         bms.state       == BMSState.FAULT) and
          check("dtc_flag == 1",           bms.dtc_flag    == 1))
    if ok: passed += 1
    time.sleep(0.5)

    # ══════════════════════════════════════════════
    # C2 — Overtemperature
    # ══════════════════════════════════════════════
    total += 1
    print(f"\n[C2] Injection Overtemperature (75°C)")
    bms, inj = fresh(config)
    inj.inject_overtemperature(75, 3000)
    time.sleep(0.3)
    bms._apply_injected_faults()
    bms.check_faults()
    ok = (check("temperature == 75C",     bms.temperature == 75)          and
          check("state  == FAULT",         bms.state       == BMSState.FAULT) and
          check("dtc_flag == 2",           bms.dtc_flag    == 2))
    if ok: passed += 1
    time.sleep(0.5)

    # ══════════════════════════════════════════════
    # C3 — Undervoltage (méthode dédiée)
    # ══════════════════════════════════════════════
    total += 1
    print(f"\n[C3] Injection Undervoltage (2.5V) — méthode dédiée")
    bms, inj = fresh(config)
    inj.inject_undervoltage(2.5, 3000)
    time.sleep(0.3)
    bms._apply_injected_faults()
    bms.check_faults()
    ok = (check("voltage == 2.5V",        bms.voltage     == 2.5)         and
          check("state  == FAULT",         bms.state       == BMSState.FAULT) and
          check("dtc_flag == 3",           bms.dtc_flag    == 3))
    if ok: passed += 1
    time.sleep(0.5)

    # ══════════════════════════════════════════════
    # C4a — Sensor Corruption (stuck)
    # ══════════════════════════════════════════════
    total += 1
    print(f"\n[C4a] Injection Sensor Corruption (temperature stuck=999)")
    bms, inj = fresh(config)
    inj.inject_sensor_corruption("temperature", "stuck", 3000)
    time.sleep(0.3)
    ok = check("temperature == 999",      bms.temperature == 999)
    if ok: passed += 1
    time.sleep(0.5)
    # ══════════════════════════════════════════════
    # C4b — Sensor Corruption temperature (random)
    # ══════════════════════════════════════════════
    total += 1
    print(f"\n[C4b] Sensor Corruption : TEMPERATURE random (0-100)")
    bms, inj = fresh(config)
    inj.inject_sensor_corruption("temperature", "random", 2000)
    time.sleep(0.3)
    print(f"  T={bms.temperature:.1f}  (valeur aleatoire attendue)")
    ok = check("temperature != 25.0 (corrompue)", bms.temperature != 25.0)
    if ok: passed += 1
    time.sleep(0.5)

    # ══════════════════════════════════════════════
    # C4c — Sensor Corruption temperature (noise)
    # ══════════════════════════════════════════════
    total += 1
    print(f"\n[C4c] Sensor Corruption : TEMPERATURE noise (25 +/- 10)")
    bms, inj = fresh(config)
    inj.inject_sensor_corruption("temperature", "noise", 2000)
    time.sleep(0.3)
    print(f"  T={bms.temperature:.1f}  (attendu : entre 15 et 35)")
    ok = check("temperature dans plage bruit [15-35]",
               15.0 <= bms.temperature <= 35.0)
    if ok: passed += 1
    time.sleep(0.5)
    # ══════════════════════════════════════════════
    # C5 — Communication Loss
    # ══════════════════════════════════════════════
    total += 1
    print(f"\n[C5] Injection Communication Loss (2000ms)")
    bms, inj = fresh(config)
    record = inj.inject_communication_loss(2000)
    time.sleep(0.3)
    ok = check("status == ACTIVE",        record["status"] == "ACTIVE")
    if ok: passed += 1
    time.sleep(0.5)

    # ══════════════════════════════════════════════
    # C6 — inject_from_scenario() via JSON
    # ══════════════════════════════════════════════
    total += 1
    print(f"\n[C6] inject_from_scenario() depuis fault_scenarios.json")
    bms, inj = fresh(config)
    scenarios = config.get_fault_scenarios()
    sc_ov = next((s for s in scenarios if s["id"] == "OVERVOLTAGE_001"), None)
    if sc_ov:
        record = inj.inject_from_scenario(sc_ov)
        time.sleep(0.3)
        bms._apply_injected_faults()
        bms.check_faults()
        ok = (check("scenario chargé correctement", record is not None)    and
              check("state == FAULT après injection", bms.state == BMSState.FAULT))
        if ok: passed += 1
    else:
        print("  FAIL ❌  Scénario OVERVOLTAGE_001 non trouvé dans JSON")
    time.sleep(0.5)

    # ══════════════════════════════════════════════
    # F1 — OV + OT simultanés
    # ══════════════════════════════════════════════
    total += 1
    print(f"\n[F1] Combined : OV + OT simultanés")
    bms, inj = fresh(config)
    inj.inject_combined([
        {"type": "overvoltage",     "value": 4.5, "duration_ms": 3000},
        {"type": "overtemperature", "value": 75,  "duration_ms": 3000},
    ])
    time.sleep(0.4)
    bms._apply_injected_faults()
    bms.check_faults()
    print(f"  V={bms.voltage}V  T={bms.temperature}C  "
          f"DTC={bms.dtc_flag}  State={bms.state.name}")
    # ── fault_memory ──────────────────────────────
    fm = bms.get_fault_memory_report()
    print(f"  ┌─ fault_memory (multi-DTC) ─────────────────")
    print(f"  │  dtc_flag CAN        = {fm['dtc_primary']}  (1=OV prioritaire)")
    print(f"  │  OVERVOLTAGE         = {fm['detail']['OVERVOLTAGE']}")
    print(f"  │  OVERTEMPERATURE     = {fm['detail']['OVERTEMPERATURE']}")
    print(f"  │  Fautes actives      = {fm['active_faults']}")
    print(f"  └─ OT bien enregistrée meme si masquee dans DTC CAN")
    ok = (check("voltage == 4.5V (OV actif)",    bms.voltage  == 4.5)          and
          check("state   == FAULT",               bms.state    == BMSState.FAULT) and
          check("DTC=1 (OV prioritaire)",         bms.dtc_flag == 1)             and
          check("fault_memory OV=True",           fm['detail']['OVERVOLTAGE'])   and
          check("fault_memory OT=True (non perdu)",fm['detail']['OVERTEMPERATURE']))
    if ok: passed += 1
    time.sleep(0.5)

    # ══════════════════════════════════════════════
    # F2 — OV puis UV séquentiels
    # ══════════════════════════════════════════════
    total += 1
    print(f"\n[F2] Séquentiel : OV puis UV (vérif DTC reset + fault_memory)")
    bms, inj = fresh(config)

    # Cycle 1 : OV
    inj.inject_overvoltage(4.5, 1500)
    time.sleep(0.3)
    bms._apply_injected_faults()
    bms.check_faults()
    dtc_ov = bms.dtc_flag
    fm1    = bms.get_fault_memory_report()
    print(f"  Cycle OV  → state={bms.state.name}  DTC={dtc_ov}")
    print(f"  ┌─ fault_memory après OV ─────────────────────")
    print(f"  │  OVERVOLTAGE={fm1['detail']['OVERVOLTAGE']}  "
          f"UNDERVOLTAGE={fm1['detail']['UNDERVOLTAGE']}")
    print(f"  └─ Fautes actives : {fm1['active_faults']}")

    # Clear + reset- attendre fin du thread OV(1500ms+marge)
    time.sleep(1.8)    # attendre que le thread remove_fault finisse
    bms.inject_fault("clear", 0)
    bms.voltage = 3.7
    bms.update_state_machine()  # FAULT -> SAFE
    bms.update_state_machine()  # SAFE  -> RECOVERY
    bms.update_state_machine()  # RECOVERY -> NORMAL (fault_memory resetée ici)
    time.sleep(0.1)     # laisser le clear se propage
    fm_reset = bms.get_fault_memory_report()
    print(f"  Apres reset → state={bms.state.name}  DTC={bms.dtc_flag}")
    print(f"  fault_memory resetée : {fm_reset['active_faults']} "
          f"(attendu: vide)")

    # Cycle 2 : UV
    inj2 = FaultInjector(bms)
    inj2.inject_undervoltage(2.5, 1500)
    time.sleep(0.3)
    bms._apply_injected_faults()
    bms.check_faults()
    dtc_uv = bms.dtc_flag
    fm2    = bms.get_fault_memory_report()
    print(f"  Cycle UV  → state={bms.state.name}  DTC={dtc_uv}")
    print(f"  ┌─ fault_memory après UV ─────────────────────")
    print(f"  │  OVERVOLTAGE={fm2['detail']['OVERVOLTAGE']}  "
          f"UNDERVOLTAGE={fm2['detail']['UNDERVOLTAGE']}")
    print(f"  └─ Fautes actives : {fm2['active_faults']}")

    ok = (check("DTC=1 pendant OV",             dtc_ov == 1)                    and
          check("DTC=3 pendant UV",             dtc_uv == 3)                    and
          check("state==FAULT après UV",        bms.state == BMSState.FAULT)    and
          check("fault_memory OV=True cycle 1", fm1['detail']['OVERVOLTAGE'])   and
          check("fault_memory UV=True cycle 2", fm2['detail']['UNDERVOLTAGE'])  and
          check("fault_memory bien resetée",    fm_reset['count'] == 0))
    if ok: passed += 1
    time.sleep(0.5)
    # ══════════════════════════════════════════════
    # F3 — OT + Sensor Stuck simultanés
    # ══════════════════════════════════════════════
    total += 1
    print(f"\n[F3] Combined : OT + Sensor Stuck simultanés")
    bms, inj = fresh(config)
    inj.inject_combined([
        {"type": "overtemperature",   "value": 75,  "duration_ms": 3000},
        {"type": "sensor_corruption", "signal": "temperature",
         "corruption_type": "stuck",  "duration_ms": 3000},
    ])
    time.sleep(0.4)
    bms._apply_injected_faults()
    bms.check_faults()
    fm = bms.get_fault_memory_report()
    print(f"  T={bms.temperature}C  DTC={bms.dtc_flag}  State={bms.state.name}")
    print(f"  ┌─ fault_memory (multi-DTC) ─────────────────")
    print(f"  │  dtc_flag CAN        = {fm['dtc_primary']}  (2=OT)")
    print(f"  │  OVERTEMPERATURE     = {fm['detail']['OVERTEMPERATURE']}")
    print(f"  │  SENSOR_FAULT        = {fm['detail']['SENSOR_FAULT']}")
    print(f"  │  Fautes actives      = {fm['active_faults']}")
    print(f"  └─ OT et SENSOR_FAULT tous deux enregistrés")
    print(f"  ⚠  DTC=2 pour les deux → impossible distinguer sans fault_memory")
    ok = (check("temperature >= 75 (OT ou Sensor)",  bms.temperature >= 75)          and
          check("state == FAULT",                    bms.state == BMSState.FAULT)     and
          check("DTC == 2",                          bms.dtc_flag == 2)               and
          check("fault_memory OT=True",              fm['detail']['OVERTEMPERATURE']) and
          check("fault_memory SENSOR_FAULT=True",    fm['detail']['SENSOR_FAULT']))
    if ok: passed += 1
    time.sleep(0.5)
    # ══════════════════════════════════════════════
    # F4 — CommLoss + OV simultanés
    # ══════════════════════════════════════════════
    total += 1
    print(f"\n[F4] Combined : CommLoss + OV simultanés")
    bms, inj = fresh(config)
    records = inj.inject_combined([
        {"type": "communication_loss", "duration_ms": 3000},
        {"type": "overvoltage", "value": 4.5, "duration_ms": 3000},
    ])
    time.sleep(0.4)
    bms._apply_injected_faults()
    bms.check_faults()
    cl_active = any(r["type"] == "COMMUNICATION_LOSS" and
                    r["status"] == "ACTIVE" for r in records)
    fm = bms.get_fault_memory_report()
    print(f"  CommLoss active={cl_active}  V={bms.voltage}V  "
          f"DTC={bms.dtc_flag}  State={bms.state.name}")
    print(f"  ┌─ fault_memory (multi-DTC) ─────────────────")
    print(f"  │  dtc_flag CAN        = {fm['dtc_primary']}  (1=OV, transmis si CAN OK)")
    print(f"  │  OVERVOLTAGE         = {fm['detail']['OVERVOLTAGE']}")
    print(f"  │  COMM_LOSS           = {fm['detail']['COMM_LOSS']}")
    print(f"  │  Fautes actives      = {fm['active_faults']}")
    print(f"  └─ OV détecté localement, COMM_LOSS enregistré → DTC non transmis")
    ok = (check("CommLoss ACTIVE",                   cl_active)                    and
          check("OV détecté DTC=1",                  bms.dtc_flag == 1)            and
          check("state == FAULT",                    bms.state == BMSState.FAULT)  and
          check("fault_memory OV=True",              fm['detail']['OVERVOLTAGE'])  and
          check("fault_memory COMM_LOSS=True",       fm['detail']['COMM_LOSS']))
    if ok: passed += 1
    # ══════════════════════════════════════════════
    # RÉSULTAT FINAL
    # ══════════════════════════════════════════════
    score = int((passed / total) * 100)
    print("\n" + "=" * 65)
    print(f"  RÉSULTAT : {passed}/{total} tests réussis")
    print(f"  SCORE    : {score}%")
    if passed == total:
        print("  PHASE 3 VALIDÉE COMPLÈTEMENT ! 🎉")
    else:
        print("  Voir les FAIL ci-dessus pour corrections.")
    print("=" * 65)

if __name__ == "__main__":
    run_tests()
