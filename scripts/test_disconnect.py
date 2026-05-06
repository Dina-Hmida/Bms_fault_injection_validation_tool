#!/usr/bin/env python3
"""
Phase 1 - Test B4 : Déconnexion CAN

Teste :
✔ connexion CAN
✔ déconnexion propre
✔ comportement après déconnexion
✔ robustesse (double disconnect, multi connexions)

Author: Dina Hmida - ENTECOM
"""

import sys
import os
import time

# Permet d'importer src/
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))

from src.can_interface import CANInterface


def test_disconnect():
    print("=" * 60)
    print("PHASE 1 - TEST B4 : DÉCONNEXION CAN")
    print("=" * 60)

    success = True

    # =========================================================
    # TEST 1 : Connexion CAN
    # =========================================================
    print("\n[TEST 1] Connexion CAN")

    can_bus = CANInterface()

    if can_bus.connect():
        print("  ✅ Connexion réussie")
    else:
        print("  ❌ Échec connexion")
        return False

    # =========================================================
    # TEST 2 : Déconnexion + validation fonctionnelle
    # =========================================================
    print("\n[TEST 2] Déconnexion CAN")

    can_bus.disconnect()

    # 🔥 Test réel : le bus ne doit plus permettre l'envoi
    result = can_bus.send(0x123, [1, 2, 3, 4])

    if not result:
        print("  ✅ Bus correctement désactivé")
    else:
        print("  ❌ Bus encore actif après disconnect")
        success = False

    # =========================================================
    # TEST 3 : Double déconnexion (robustesse)
    # =========================================================
    print("\n[TEST 3] Double déconnexion")

    try:
        can_bus.disconnect()
        print("  ✅ Double déconnexion OK")
    except Exception as e:
        print(f"  ❌ Erreur double déconnexion: {e}")
        success = False

    # =========================================================
    # TEST 4 : Connexions multiples (pas de fuite)
    # =========================================================
    print("\n[TEST 4] Connexions multiples")

    try:
        for i in range(3):
            temp = CANInterface()
            temp.connect()
            time.sleep(0.1)
            temp.disconnect()

        print("  ✅ Connexions multiples OK")

    except Exception as e:
        print(f"  ❌ Erreur connexions multiples: {e}")
        success = False

    # =========================================================
    # RÉSULTAT FINAL
    # =========================================================
    print("\n" + "=" * 60)

    if success:
        print("✅ TEST B4 RÉUSSI")
    else:
        print("❌ TEST B4 ÉCHOUÉ")

    print("=" * 60)

    return success


if __name__ == "__main__":
    ok = test_disconnect()
    sys.exit(0 if ok else 1)
