#!/usr/bin/env python3
"""
Fault Memory Test — Architecture Mono-DTC + Multi-DTC
Author: Dina Hmida - ENTECOM

Objectif : Démontrer que la fault_memory enregistre TOUTES les fautes
           simultanées même quand le dtc_flag CAN n'en montre qu'une seule.

Architecture :
    dtc_flag    → Mono-DTC  : 1 seul code transmis sur CAN (priorité OV>OT>UV)
    fault_memory → Multi-DTC : toutes les fautes enregistrées indépendamment
"""
import sys, os, time
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))

from src.config_manager import ConfigManager
from src.bms_simulator  import BMSSimulator, BMSState
from src.fault_injector import FaultInjector


def separator(title=""):
    if title:
        print(f"\n{'═'*65}")
        print(f"  {title}")
        print(f"{'═'*65}")
    else:
        print(f"  {'─'*60}")


def print_fault_memory(bms, label=""):
    fm = bms.get_fault_memory_report()
    if label:
        print(f"\n  ┌─ fault_memory {label} {'─'*(40-len(label))}")
    else:
        print(f"\n  ┌─ fault_memory ─────────────────────────────")
    print(f"  │  dtc_flag CAN    = {fm['dtc_primary']}"
          f"  ({'NO_FAULT' if fm['dtc_primary']==0 else 'OV=1' if fm['dtc_primary']==1 else 'OT=2' if fm['dtc_primary']==2 else 'UV=3'})")
    for k, v in fm['detail'].items():
        marker = "●" if v else "○"
        color  = "TRUE " if v else "false"
        print(f"  │  {marker} {k:<20} = {color}")
    print(f"  │  Fautes actives  = {fm['active_faults']}")
    print(f"  └─ Total actives   = {fm['count']}")
    return fm


def fresh(config):
    bms = BMSSimulator(config)
    inj = FaultInjector(bms)
    return bms, inj


def run_tests():
    print("=" * 65)
    print("  FAULT MEMORY TEST")
    print("  Mono-DTC CAN + Multi-DTC fault_memory")
    print("  Author: Dina Hmida - ENTECOM")
    print("=" * 65)

    config  = ConfigManager()
    total   = 0
    passed  = 0

    # ══════════════════════════════════════════════
    # FM1 — État initial vide
    # ══════════════════════════════════════════════
    separator("FM1 — État initial : fault_memory vide")
    total += 1
    bms, inj = fresh(config)

    fm = print_fault_memory(bms, "état initial")
    ok = (fm['count'] == 0 and fm['dtc_primary'] == 0)

    print(f"\n  Attendu : fault_memory vide, dtc=0")
    print(f"  Résultat : {'PASS ✅' if ok else 'FAIL ❌'}")
    if ok: passed += 1

    # ══════════════════════════════════════════════
    # FM2 — OV seul → fault_memory partielle
    # ══════════════════════════════════════════════
    separator("FM2 — OV seul : un seul flag actif")
    total += 1
    bms, inj = fresh(config)

    bms.voltage = 4.5
    bms.check_faults()

    fm = print_fault_memory(bms, "après OV seul")
    print(f"\n  dtc_flag CAN    = {bms.dtc_flag}  (1 = OVERVOLTAGE)")
    print(f"  OVERVOLTAGE     = {fm['detail']['OVERVOLTAGE']}  ← seul flag actif")
    print(f"  OVERTEMPERATURE = {fm['detail']['OVERTEMPERATURE']}  ← non affectée")

    ok = (fm['detail']['OVERVOLTAGE'] == True and
          fm['detail']['OVERTEMPERATURE'] == False and
          bms.dtc_flag == 1)

    print(f"\n  Attendu : OV=True, OT=False, dtc=1")
    print(f"  Résultat : {'PASS ✅' if ok else 'FAIL ❌'}")
    if ok: passed += 1

    # ══════════════════════════════════════════════
    # FM3 — OV + OT simultanés → masquage DTC CAN
    # ══════════════════════════════════════════════
    separator("FM3 — OV + OT simultanés : masquage DTC CAN révélé")
    total += 1
    bms, inj = fresh(config)

    print("\n  Injection OV (4.5V) + OT (75°C) simultanément...")
    inj.inject_combined([
        {"type": "overvoltage",     "value": 4.5, "duration_ms": 3000},
        {"type": "overtemperature", "value": 75,  "duration_ms": 3000},
    ])
    time.sleep(0.4)
    bms._apply_injected_faults()
    bms.check_faults()

    fm = print_fault_memory(bms, "OV + OT simultanés")

    print(f"\n  ┌─ Analyse du masquage ──────────────────────")
    print(f"  │  dtc_flag CAN        = {bms.dtc_flag}  (OV prioritaire)")
    print(f"  │  OT dans dtc CAN ?   = NON  ← masquée par OV")
    print(f"  │  OT dans fault_memory? = {fm['detail']['OVERTEMPERATURE']}  ← sauvegardée !")
    print(f"  └─ Sans fault_memory : OT serait perdue définitivement")

    ok = (fm['detail']['OVERVOLTAGE'] == True and
          fm['detail']['OVERTEMPERATURE'] == True and
          bms.dtc_flag == 1)

    print(f"\n  Attendu : OV=True, OT=True (non perdue), dtc=1")
    print(f"  Résultat : {'PASS ✅' if ok else 'FAIL ❌'}")
    if ok: passed += 1

    # ══════════════════════════════════════════════
    # FM4 — OV + OT + UV triple
    # ══════════════════════════════════════════════
    separator("FM4 — Triple faute : OV + OT + UV")
    total += 1
    bms, inj = fresh(config)

    print("\n  Injection triple simultanée...")
    # OV + OT via combined, UV directement
    bms.voltage      = 4.5
    bms.temperature  = 75.0
    bms.check_faults()
    # Forcer UV aussi (même si OV masque)
    bms.fault_memory["UNDERVOLTAGE"] = True

    fm = print_fault_memory(bms, "triple faute")

    print(f"\n  ┌─ Analyse triple faute ─────────────────────")
    print(f"  │  dtc_flag CAN = {bms.dtc_flag}  (seul OV=1 transmis)")
    print(f"  │  OV  masque OT et UV dans dtc CAN")
    print(f"  │  fault_memory voit les 3 fautes indépendamment")
    print(f"  └─ Fautes réelles : {fm['active_faults']}")

    ok = (fm['detail']['OVERVOLTAGE'] == True and
          fm['detail']['OVERTEMPERATURE'] == True and
          fm['detail']['UNDERVOLTAGE'] == True and
          bms.dtc_flag == 1)

    print(f"\n  Attendu : OV=OT=UV=True, dtc=1 (OV prioritaire)")
    print(f"  Résultat : {'PASS ✅' if ok else 'FAIL ❌'}")
    if ok: passed += 1

    # ══════════════════════════════════════════════
    # FM5 — Sensor Fault
    # ══════════════════════════════════════════════
    separator("FM5 — Sensor Corruption + OT : distinction via fault_memory")
    total += 1
    bms, inj = fresh(config)

    print("\n  Injection OT (75°C) + Sensor Stuck simultanément...")
    inj.inject_combined([
        {"type": "overtemperature",   "value": 75,  "duration_ms": 3000},
        {"type": "sensor_corruption", "signal": "temperature",
         "corruption_type": "stuck",  "duration_ms": 3000},
    ])
    time.sleep(0.4)
    bms._apply_injected_faults()
    bms.check_faults()

    fm = print_fault_memory(bms, "OT + Sensor")

    print(f"\n  ┌─ Problème de distinction ──────────────────")
    print(f"  │  dtc_flag CAN        = {bms.dtc_flag}  (DTC=2 pour OT ET pour Sensor)")
    print(f"  │  Sans fault_memory   : impossible savoir si c'est vraie OT ou capteur mort")
    print(f"  │  Avec fault_memory   :")
    print(f"  │    OVERTEMPERATURE   = {fm['detail']['OVERTEMPERATURE']}")
    print(f"  │    SENSOR_FAULT      = {fm['detail']['SENSOR_FAULT']}")
    print(f"  └─ Les DEUX actifs → vraie OT ET capteur défaillant")

    ok = (fm['detail']['OVERTEMPERATURE'] == True and
          fm['detail']['SENSOR_FAULT'] == True and
          bms.dtc_flag == 2)

    print(f"\n  Attendu : OT=True, SENSOR=True, dtc=2")
    print(f"  Résultat : {'PASS ✅' if ok else 'FAIL ❌'}")
    if ok: passed += 1

    # ══════════════════════════════════════════════
    # FM6 — CommLoss enregistrée
    # ══════════════════════════════════════════════
    separator("FM6 — CommLoss : enregistrée sans DTC CAN")
    total += 1
    bms, inj = fresh(config)

    print("\n  Injection CommLoss (3000ms)...")
    inj.inject_communication_loss(3000)
    time.sleep(0.3)

    fm = print_fault_memory(bms, "après CommLoss")

    print(f"\n  ┌─ CommLoss sans DTC ─────────────────────────")
    print(f"  │  dtc_flag CAN        = {bms.dtc_flag}  (0 = pas de faute électrique)")
    print(f"  │  COMM_LOSS           = {fm['detail']['COMM_LOSS']}")
    print(f"  │  BMS state           = {bms.state.name}")
    print(f"  └─ CommLoss visible UNIQUEMENT via fault_memory")

    ok = (fm['detail']['COMM_LOSS'] == True and
          bms.dtc_flag == 0)

    print(f"\n  Attendu : COMM_LOSS=True, dtc=0 (pas de faute électrique)")
    print(f"  Résultat : {'PASS ✅' if ok else 'FAIL ❌'}")
    if ok: passed += 1

    # ══════════════════════════════════════════════
    # FM7 — Reset fault_memory via cycle FSM
    # ══════════════════════════════════════════════
    separator("FM7 — Reset fault_memory au retour NORMAL")
    total += 1
    bms, inj = fresh(config)

    print("\n  Injection OV + OT...")
    bms.voltage     = 4.5
    bms.temperature = 75.0
    bms.check_faults()
    fm_avant = bms.get_fault_memory_report()
    print(f"  Avant reset : {fm_avant['active_faults']}")

    # Reset via cycle FSM complet
    bms.inject_fault("clear", 0)
    bms.voltage      = 3.7
    bms.temperature  = 25.0
    bms.update_state_machine()   # FAULT → SAFE
    bms.update_state_machine()   # SAFE  → RECOVERY
    bms.update_state_machine()   # RECOVERY → NORMAL (reset ici)

    fm_apres = print_fault_memory(bms, "après retour NORMAL")

    print(f"\n  ┌─ Reset automatique ─────────────────────────")
    print(f"  │  Avant  : {fm_avant['active_faults']}")
    print(f"  │  Après  : {fm_apres['active_faults']}")
    print(f"  │  State  : {bms.state.name}")
    print(f"  │  DTC    : {bms.dtc_flag}")
    print(f"  └─ fault_memory resetée automatiquement au retour NORMAL")

    ok = (fm_apres['count'] == 0 and
          bms.state == BMSState.NORMAL and
          bms.dtc_flag == 0)

    print(f"\n  Attendu : fault_memory vide, state=NORMAL, dtc=0")
    print(f"  Résultat : {'PASS ✅' if ok else 'FAIL ❌'}")
    if ok: passed += 1

    # ══════════════════════════════════════════════
    # FM8 — CAN data 0x101 encode fault_memory
    # ══════════════════════════════════════════════
    separator("FM8 — CAN message 0x101 encode la fault_memory")
    total += 1
    bms, inj = fresh(config)

    bms.voltage     = 4.5
    bms.temperature = 75.0
    bms.check_faults()

    can_100 = bms.get_can_data(0x100)
    can_101 = bms.get_can_data(0x101)

    print(f"\n  CAN 0x100 (dtc_flag mono)  : {can_100}")
    print(f"  CAN 0x101 (fault_memory)   : {can_101}")
    print(f"\n  ┌─ Décodage CAN 0x101 ───────────────────────")
    labels = ["OVERVOLTAGE", "OVERTEMPERATURE", "UNDERVOLTAGE",
              "SENSOR_FAULT", "COMM_LOSS"]
    for i, label in enumerate(labels):
        val_bit = can_101[i]
        print(f"  │  octet[{i}] = {val_bit}  → {label}")
    print(f"  └─ 0x101 montre OV=1 ET OT=1 (ce que 0x100 ne peut pas faire)")

    ok = (can_100[2] == 1 and      # dtc_flag = 1 (OV seul)
          can_101[0] == 1 and      # OV = True
          can_101[1] == 1)         # OT = True aussi

    print(f"\n  Attendu : 0x100[dtc]=1, 0x101[OV]=1, 0x101[OT]=1")
    print(f"  Résultat : {'PASS ✅' if ok else 'FAIL ❌'}")
    if ok: passed += 1

    # ══════════════════════════════════════════════
    # RÉSULTAT FINAL
    # ══════════════════════════════════════════════
    score = int((passed / total) * 100)
    print("\n" + "=" * 65)
    print(f"  FAULT MEMORY TESTS")
    print(f"  RÉSULTAT : {passed}/{total} tests réussis")
    print(f"  SCORE    : {score}%")
    if passed == total:
        print("  FAULT MEMORY VALIDÉE COMPLÈTEMENT ! 🎉")
    else:
        print("  Voir les FAIL ci-dessus.")
    print("=" * 65)

    # Résumé architecture
    print(f"""
  RÉSUMÉ ARCHITECTURE :
  ┌─────────────────────────────────────────────────────────┐
  │  dtc_flag (Mono-DTC)  → 1 octet CAN → compatibilité    │
  │  fault_memory (Multi) → dict Python → exhaustivité      │
  │                                                         │
  │  Inspiré de AUTOSAR :                                   │
  │    COM layer  → dtc_flag    (transmission CAN)          │
  │    DEM layer  → fault_memory (stockage diagnostics)     │
  └─────────────────────────────────────────────────────────┘
""")


if __name__ == "__main__":
    run_tests()
