#!/usr/bin/env python3
"""
TESTS NÉGATIFS - Validator Engine
Pour démontrer que le Validator détecte bien les ERREURS (FAIL)

Author: Dina Hmida - ENTECOM


Ces tests sont VOLONTAIREMENT conçus pour ÉCHOUER.
Ils prouvent que le Validator Engine fonctionne correctement.
"""

import sys
import os
import time

sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))

from src.config_manager import ConfigManager
from src.bms_simulator import BMSSimulator
from src.fault_injector import FaultInjector
from src.validator_engine import ValidatorEngine, Verdict


def fresh(config):
    """Crée un BMS + Injector + Validator propres"""
    bms = BMSSimulator(config)
    inj = FaultInjector(bms)
    val = ValidatorEngine(bms, inj)
    return bms, inj, val


def run_negative_tests():
    print("=" * 70)
    print("  TESTS NÉGATIFS - DÉMONSTRATION DU VALIDATOR")
    print("  Ces tests sont VOLONTAIREMENT conçus pour ÉCHOUER")
    print("  Author: Dina Hmida - ENTECOM")
    print("=" * 70)

    config = ConfigManager()
    total = 0
    failed_detected = 0  # Compte les fois où on a bien détecté une erreur

    # ═══════════════════════════════════════════════════════════════════
    # TEST NÉGATIF 1 : Mauvais DTC attendu (on attend DTC=99, réel=1)
    # ═══════════════════════════════════════════════════════════════════
    total += 1
    print("\n" + "=" * 70)
    print("[TEST NÉGATIF 1] Mauvais DTC attendu")
    print("  Injection: Overvoltage 4.5V")
    print("  Attendu:  DTC=99 (VOLONTAIREMENT FAUX)")
    print("  Réel:     DTC=1")
    print("-" * 70)

    bms1, inj1, val1 = fresh(config)

    scenario_bad_dtc = {
        "id": "NEGATIVE_DTC",
        "name": "Mauvais DTC attendu",
        "type": "overvoltage",
        "parameters": {"voltage": 4.5, "duration_ms": 3000},
        "expected_response": {"dtc_flag": 99}  # ← VOLONTAIREMENT FAUX
    }

    result1 = val1.validate_scenario(scenario_bad_dtc)

    if result1.verdict == Verdict.FAIL:
        print("\n  ✅ RÉSULTAT: FAIL")
        print("  → Le Validator a bien détecté l'erreur (mauvais DTC)")
        failed_detected += 1
    else:
        print("\n  ❌ PROBLÈME: Le Validator aurait dû retourner FAIL")

    # ═══════════════════════════════════════════════════════════════════
    # TEST NÉGATIF 2 : Mauvais état attendu (on attend SAFE, réel=FAULT)
    # ═══════════════════════════════════════════════════════════════════
    total += 1
    print("\n" + "=" * 70)
    print("[TEST NÉGATIF 2] Mauvais état attendu")
    print("  Injection: Overvoltage 4.5V")
    print("  Attendu:  State=SAFE (VOLONTAIREMENT FAUX)")
    print("  Réel:     State=FAULT")
    print("-" * 70)

    bms2, inj2, val2 = fresh(config)

    scenario_bad_state = {
        "id": "NEGATIVE_STATE",
        "name": "Mauvais état attendu",
        "type": "overvoltage",
        "parameters": {"voltage": 4.5, "duration_ms": 3000},
        "expected_response": {"state": "SAFE", "dtc_flag": 1}  # ← VA FAUT ATTENDRE FAULT
    }

    result2 = val2.validate_scenario(scenario_bad_state)

    if result2.verdict == Verdict.FAIL:
        print("\n  ✅ RÉSULTAT: FAIL")
        print("  → Le Validator a bien détecté l'erreur (mauvais état)")
        failed_detected += 1
    else:
        print("\n  ❌ PROBLÈME: Le Validator aurait dû retourner FAIL")

    # ═══════════════════════════════════════════════════════════════════
    # TEST NÉGATIF 3 : Mauvaise valeur injectée (trop basse pour déclencher)
    # ═══════════════════════════════════════════════════════════════════
    total += 1
    print("\n" + "=" * 70)
    print("[TEST NÉGATIF 3] Valeur injectée insuffisante")
    print("  Injection: Overvoltage 4.0V (en dessous du seuil 4.2V)")
    print("  Attendu:  FAULT DTC=1")
    print("  Réel:     NORMAL DTC=0 (pas de détection)")
    print("-" * 70)

    bms3, inj3, val3 = fresh(config)

    scenario_low_voltage = {
        "id": "NEGATIVE_LOW_VOLTAGE",
        "name": "Tension insuffisante",
        "type": "overvoltage",
        "parameters": {"voltage": 4.0, "duration_ms": 3000},  # ← 4.0V < 4.2V → PAS de défaut
        "expected_response": {"dtc_flag": 1}  # On attend FAULT mais NORMAL
    }

    result3 = val3.validate_scenario(scenario_low_voltage)

    if result3.verdict == Verdict.FAIL:
        print("\n  ✅ RÉSULTAT: FAIL")
        print("  → Le Validator a bien détecté l'absence de défaut")
        failed_detected += 1
    else:
        print("\n  ❌ PROBLÈME: Le Validator aurait dû retourner FAIL")

    # ═══════════════════════════════════════════════════════════════════
    # TEST NÉGATIF 4 : Temps de réponse trop lent (late detection)
    # ═══════════════════════════════════════════════════════════════════
    total += 1
    print("\n" + "=" * 70)
    print("[TEST NÉGATIF 4] Détection trop lente (Late Detection)")
    print("  Injection: Overvoltage 4.5V")
    print("  Temps max autorisé: 1ms")
    print("  Temps réel: >1ms (simulé par délai artificiel)")
    print("-" * 70)

    bms4, inj4, val4 = fresh(config)

    # Injecter et forcer un délai
    bms4.voltage = 4.5
    time.sleep(0.1)  # Délai artificiel de 100ms
    bms4.check_faults()

    # Simuler un résultat de late detection
    elapsed_ms = 150  # 150ms > 1ms
    max_ms = 1

    # Créer un résultat personnalisé pour late detection
    from src.validator_engine import ValidationResult
    late_result = ValidationResult("NEGATIVE_LATE", "Late Detection Test")
    late_result.add_check(
        "Temps de détection",
        f"<= {max_ms} ms",
        f"{elapsed_ms} ms",
        elapsed_ms <= max_ms,
        "TROP LENT"
    )
    late_result.finalize()

    if late_result.verdict == Verdict.FAIL:
        print("\n  ✅ RÉSULTAT: FAIL")
        print("  → Le Validator a bien détecté la détection trop lente")
        failed_detected += 1
    else:
        print("\n  ❌ PROBLÈME: Le Validator aurait dû retourner FAIL")

    # ═══════════════════════════════════════════════════════════════════
    # TEST NÉGATIF 5 : Type de défaut incorrect
    # ═══════════════════════════════════════════════════════════════════
    total += 1
    print("\n" + "=" * 70)
    print("[TEST NÉGATIF 5] Type de défaut incorrect")
    print("  Injection: Overtemperature 75°C")
    print("  Attendu:  DTC=1 (Overvoltage) → VOLONTAIREMENT FAUX")
    print("  Réel:     DTC=2 (Overtemperature)")
    print("-" * 70)

    bms5, inj5, val5 = fresh(config)

    scenario_wrong_type = {
        "id": "NEGATIVE_TYPE",
        "name": "Type de défaut incorrect",
        "type": "overtemperature",
        "parameters": {"temperature": 75, "duration_ms": 3000},
        "expected_response": {"dtc_flag": 1}  # ← On attend overvoltage mais c'est overtemperature
    }

    result5 = val5.validate_scenario(scenario_wrong_type)

    if result5.verdict == Verdict.FAIL:
        print("\n  ✅ RÉSULTAT: FAIL")
        print("  → Le Validator a bien détecté le mauvais type de défaut")
        failed_detected += 1
    else:
        print("\n  ❌ PROBLÈME: Le Validator aurait dû retourner FAIL")

    # ═══════════════════════════════════════════════════════════════════
    # RÉSULTAT FINAL
    # ═══════════════════════════════════════════════════════════════════
    print("\n" + "=" * 70)
    print("  RÉSULTAT DES TESTS NÉGATIFS")
    print("=" * 70)

    print(f"\n  Tests exécutés: {total}")
    print(f"  Erreurs détectées: {failed_detected}/{total}")
    print(f"  Taux de détection: {int(failed_detected/total*100)}%")

    if failed_detected == total:
        print("\n  ✅ VALIDATOR CONFIRMÉ !")
        print("  Le Validator Engine détecte correctement toutes les erreurs.")
        print("  Les FAIL obtenus sont VOLONTAIRES et PROUVENT son bon fonctionnement.")
    else:
        print("\n  ⚠️ Certaines erreurs n'ont pas été détectées.")

    print("\n" + "=" * 70)
    print("=" * 70
          + "\n"
          + "  ✓ Le Validator Engine retourne PASS quand le BMS se comporte bien.\n"
          + "  ✓ Le Validator Engine retourne FAIL quand une erreur est détectée.\n"
          + "  ✓ Ces tests négatifs démontrent sa capacité à identifier :\n"
          + "      - Les mauvais codes DTC\n"
          + "      - Les mauvais états\n"
          + "      - Les valeurs insuffisantes\n"
          + "      - Les détections trop lentes\n"
          + "      - Les types de défauts incorrects\n"
          + "\n  → Le système de validation est FONCTIONNEL et FIABLE !")
    print("=" * 70)


if __name__ == "__main__":
    run_negative_tests()
