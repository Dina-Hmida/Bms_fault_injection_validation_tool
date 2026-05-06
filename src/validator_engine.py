#!/usr/bin/env python3
"""
Validator Engine - Phase 4
Author: Dina Hmida - ENTECOM
"""

import time
import logging
from datetime import datetime
from enum import Enum

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


# ==============================
# ENUM RESULT
# ==============================
class Verdict(Enum):
    PASS = "PASS"
    FAIL = "FAIL"


# ==============================
# RESULT OBJECT
# ==============================
class ValidationResult:
    def __init__(self, scenario_id, scenario_name):
        self.scenario_id = scenario_id
        self.scenario_name = scenario_name
        self.verdict = Verdict.FAIL
        self.checks = []
        self.fail_reasons = []
        self.start_time = datetime.now().strftime("%H:%M:%S")
        self.duration_ms = 0

    def add_check(self, name, expected, observed, passed, note=""):
        self.checks.append({
            "check": name,
            "expected": expected,
            "observed": observed,
            "passed": passed,
            "note": note
        })

        if not passed:
            self.fail_reasons.append(
                f"{name}: attendu={expected}, observé={observed}"
                + (f" ({note})" if note else "")
            )

    def finalize(self):
        self.verdict = Verdict.PASS if all(c["passed"] for c in self.checks) else Verdict.FAIL

    def summary(self):
        lines = [
            f"\n===== {self.scenario_name} =====",
            f"Verdict : {self.verdict.value}",
            f"Durée   : {self.duration_ms} ms"
        ]

        for c in self.checks:
            icon = "✔" if c["passed"] else "✘"
            lines.append(
                f"{icon} {c['check']} → attendu={c['expected']} / observé={c['observed']}"
                + (f" [{c['note']}]" if c["note"] else "")
            )

        if self.fail_reasons:
            lines.append("\nRaisons FAIL :")
            for r in self.fail_reasons:
                lines.append(f" - {r}")

        return "\n".join(lines)


# ==============================
# VALIDATOR ENGINE
# ==============================
class ValidatorEngine:
    def __init__(self, bms, injector):
        self.bms = bms
        self.injector = injector
        self.results = []
        self.poll_interval = 0.05  # 50 ms

    # ==============================
    # MAIN VALIDATION FUNCTION
    # ==============================
    def validate_scenario(self, scenario):
        sid = scenario["id"]
        name = scenario["name"]
        stype = scenario["type"]
        params = scenario["parameters"]
        expected = scenario["expected_response"]

        result = ValidationResult(sid, name)
        t_start = time.time()

        logger.info(f"\n===== VALIDATION: {name} =====")

        # ── 1. Vérifier état initial
        result.add_check(
            "Etat initial",
            "NORMAL",
            self.bms.state.name,
            self.bms.state.name == "NORMAL"
        )

        # ── 2. Injecter défaut
        duration_ms = params.get("duration_ms", 3000)

        if stype == "overvoltage":
            self.injector.inject_overvoltage(
                params.get("voltage", 4.5),
                duration_ms
            )

        elif stype == "overtemperature":
            self.injector.inject_overtemperature(
                params.get("temperature", 75),
                duration_ms
            )

        # ── 3. Attendre FAULT
        max_ms = expected.get("max_response_time_ms", 300)

        state, delay = self._wait_for_state("FAULT", max_ms * 3)

        result.add_check(
            "Détection FAULT",
            "FAULT",
            state,
            state == "FAULT"
        )

        if state == "FAULT":
            result.add_check(
                "Temps de détection",
                f"<= {max_ms} ms",
                f"{delay} ms",
                delay <= max_ms,
                "LATE" if delay > max_ms else ""
            )

        # ── 4. Vérifier DTC
        self.bms._apply_injected_faults()
        self.bms.check_faults()

        observed_dtc = self.bms.dtc_flag
        expected_dtc = expected.get("dtc_flag", -1)

        result.add_check(
            "DTC",
            expected_dtc,
            observed_dtc,
            observed_dtc == expected_dtc
        )

        # ── 5. SAFE
        self.bms.update_state_machine()
        safe_state = self.bms.state.name

        result.add_check(
            "SAFE",
            "SAFE",
            safe_state,
            safe_state == "SAFE"
        )

        # ── 6. Recovery
        self.bms.inject_fault("clear", 0)

        # Reset valeurs
        self.bms.voltage = 3.7
        self.bms.temperature = 25.0

        self.bms.update_state_machine()
        rec_state = self.bms.state.name

        result.add_check(
            "RECOVERY",
            "RECOVERY",
            rec_state,
            rec_state == "RECOVERY"
        )

        # ── 7. Retour NORMAL
        self.bms.update_state_machine()
        final_state = self.bms.state.name

        result.add_check(
            "Retour NORMAL",
            "NORMAL",
            final_state,
            final_state == "NORMAL"
        )

        # DTC cleared
        result.add_check(
            "DTC cleared",
            0,
            self.bms.dtc_flag,
            self.bms.dtc_flag == 0
        )

        # ── 8. Finalisation
        result.duration_ms = int((time.time() - t_start) * 1000)
        result.finalize()

        self.results.append(result)

        print(result.summary())
        return result

    # ==============================
    # WAIT FOR STATE
    # ==============================
    def _wait_for_state(self, target, timeout_ms=1000):
        t0 = time.time()

        while True:
            self.bms._apply_injected_faults()
            self.bms.check_faults()

            if self.bms.state.name == target:
                return target, int((time.time() - t0) * 1000)

            if (time.time() - t0) * 1000 > timeout_ms:
                return self.bms.state.name, int((time.time() - t0) * 1000)

            time.sleep(self.poll_interval)
        # ==============================
    # EDGE CASE 1 — LATE DETECTION
    # ==============================
    def validate_late_detection(self, fault_type, value, max_ms):
        result = ValidationResult("EDGE_LATE", "Late Detection")
        t0 = time.time()

        if fault_type == "overvoltage":
            self.bms.voltage = value
        elif fault_type == "overtemperature":
            self.bms.temperature = value

        self.bms.check_faults()

        elapsed = int((time.time() - t0) * 1000)

        result.add_check(
            "Late Detection",
            f"<= {max_ms} ms",
            f"{elapsed} ms",
            elapsed <= max_ms,
            "LATE" if elapsed > max_ms else ""
        )

        result.duration_ms = elapsed
        result.finalize()
        self.results.append(result)

        print(result.summary())
        return result


    # ==============================
    # EDGE CASE 2 — MISSING RECOVERY
    # ==============================
    def validate_missing_recovery(self):
        result = ValidationResult("EDGE_RECOVERY", "Missing Recovery")

        # Sauvegarde
        original_voltage = self.bms.voltage
        original_fault = self.bms.fault_injected

        # Simulation défaut
        self.bms.voltage = 4.5
        self.bms.check_faults()
        self.bms.update_state_machine()

        self.bms.fault_injected = True
        self.bms.update_state_machine()

        state = self.bms.state.name

        result.add_check(
            "Bloqué en SAFE",
            "SAFE",
            state,
            state == "SAFE",
            "MISSING RECOVERY"
        )

        # restauration
        self.bms.voltage = original_voltage
        self.bms.fault_injected = original_fault

        result.finalize()
        self.results.append(result)

        print(result.summary())
        return result


    # ==============================
    # EDGE CASE 3 — INCORRECT DTC
    # ==============================
    def validate_incorrect_dtc(self, fault_type, wrong_dtc_value):
        result = ValidationResult("EDGE_DTC", "Incorrect DTC")

        original_voltage = self.bms.voltage
        original_temperature = self.bms.temperature

        if fault_type == "overvoltage":
            self.bms.voltage = 4.5
        elif fault_type == "overtemperature":
            self.bms.temperature = 75

        self.bms.check_faults()

        result.add_check(
            "DTC",
            wrong_dtc_value,
            self.bms.dtc_flag,
            self.bms.dtc_flag == wrong_dtc_value,
            "INCORRECT DTC"
        )

        # restauration
        self.bms.voltage = original_voltage
        self.bms.temperature = original_temperature

        result.finalize()
        self.results.append(result)

        print(result.summary())
        return result
    # ==============================
    # EDGE CASE 4 — STATE STUCK
    # ==============================
    def validate_state_stuck(self, fault_type, value, timeout_ms=500):
        """Vérifie que le BMS ne reste pas bloqué dans un état."""
        result = ValidationResult("EDGE_STUCK", "State Stuck")

        # Injecter la faute
        if fault_type == "overvoltage":
            self.bms.voltage = value
        elif fault_type == "overtemperature":
            self.bms.temperature = value

        self.bms.check_faults()
        state_after_fault = self.bms.state.name

        # Attendre et vérifier que le BMS évolue via FSM
        self.bms.update_state_machine()   # FAULT -> SAFE
        state_after_update = self.bms.state.name

        # PASS si le BMS a bien transitionné (pas resté bloqué en FAULT)
        not_stuck = state_after_update != state_after_fault
        result.add_check(
            "FSM progresse (non bloqué)",
            "SAFE",
            state_after_update,
            not_stuck and state_after_update == "SAFE",
            "STATE STUCK" if not not_stuck else ""
        )

        # Simuler un vrai blocage : fault_injected=True empêche RECOVERY
        self.bms.fault_injected = True
        self.bms.update_state_machine()   # SAFE -> doit rester SAFE
        stuck_state = self.bms.state.name

        result.add_check(
            "Blocage SAFE détecté",
            "SAFE",
            stuck_state,
            stuck_state == "SAFE",
            "MISSING RECOVERY détectée" if stuck_state == "SAFE" else ""
        )

        result.finalize()
        self.results.append(result)
        print(result.summary())
        return result

    # ==============================
    # EDGE CASE 5 — FALSE POSITIVE
    # ==============================
    def validate_false_positive(self):
        """Vérifie qu'aucune faute n'est détectée sans injection."""
        result = ValidationResult("EDGE_FP", "False Positive")

        # BMS en état nominal — aucune injection
        initial_state = self.bms.state.name
        initial_dtc   = self.bms.dtc_flag
        self.bms.check_faults()

        result.add_check(
            "Pas de FAULT sans injection",
            "NORMAL",
            self.bms.state.name,
            self.bms.state.name == "NORMAL",
            "FALSE POSITIVE" if self.bms.state.name != "NORMAL" else ""
        )
        result.add_check(
            "DTC=0 sans injection",
            0,
            self.bms.dtc_flag,
            self.bms.dtc_flag == 0,
            "DTC levé à tort" if self.bms.dtc_flag != 0 else ""
        )
        result.add_check(
            "fault_memory vide",
            [],
            [k for k,v in self.bms.fault_memory.items() if v],
            not any(self.bms.fault_memory.values()),
            "Faute en mémoire sans injection" if any(self.bms.fault_memory.values()) else ""
        )

        result.finalize()
        self.results.append(result)
        print(result.summary())
        return result

    # ==============================
    # COMBINED F1 — OV + OT
    # ==============================
    def validate_combined_ov_ot(self):
        """F1 : OV + OT simultanés — DTC priorité + fault_memory."""
        result = ValidationResult("COMBINED_F1", "OV + OT simultanés")

        self.injector.inject_combined([
            {"type": "overvoltage",     "value": 4.5, "duration_ms": 3000},
            {"type": "overtemperature", "value": 75,  "duration_ms": 3000},
        ])
        time.sleep(0.4)
        self.bms._apply_injected_faults()
        self.bms.check_faults()

        fm = self.bms.get_fault_memory_report()

        result.add_check("State == FAULT",          "FAULT",  self.bms.state.name, self.bms.state.name == "FAULT")
        result.add_check("DTC=1 (OV prioritaire)",  1,        self.bms.dtc_flag,   self.bms.dtc_flag == 1)
        result.add_check("fault_memory OV=True",    True,     fm['detail']['OVERVOLTAGE'],     fm['detail']['OVERVOLTAGE'])
        result.add_check("fault_memory OT=True",    True,     fm['detail']['OVERTEMPERATURE'], fm['detail']['OVERTEMPERATURE'],
                         "OT masquée en DTC CAN mais enregistrée en fault_memory")

        print(f"  ┌─ fault_memory F1 ───────────────────────────")
        print(f"  │  dtc_flag CAN    = {fm['dtc_primary']} (OV prioritaire)")
        print(f"  │  OVERVOLTAGE     = {fm['detail']['OVERVOLTAGE']}")
        print(f"  │  OVERTEMPERATURE = {fm['detail']['OVERTEMPERATURE']}")
        print(f"  │  Fautes actives  = {fm['active_faults']}")
        print(f"  └─ OT non perdue grâce à fault_memory")

        result.finalize()
        self.results.append(result)
        print(result.summary())
        return result

    # ==============================
    # COMBINED F2 — OV puis UV
    # ==============================
    def validate_combined_ov_uv(self):
        """F2 : OV puis UV séquentiels — DTC reset entre cycles."""
        result = ValidationResult("COMBINED_F2", "OV puis UV séquentiels")

        # Cycle 1 : OV
        self.bms.voltage = 4.5
        self.bms.check_faults()
        dtc_ov = self.bms.dtc_flag
        fm1    = self.bms.get_fault_memory_report()

        print(f"  Cycle OV → DTC={dtc_ov}  state={self.bms.state.name}")
        print(f"  fault_memory : {fm1['active_faults']}")

        # Reset via FSM complet
        self.bms.inject_fault("clear", 0)
        self.bms.voltage = 3.7
        self.bms.update_state_machine()   # FAULT -> SAFE
        self.bms.update_state_machine()   # SAFE  -> RECOVERY
        self.bms.update_state_machine()   # RECOVERY -> NORMAL (reset fault_memory)
        fm_reset = self.bms.get_fault_memory_report()

        print(f"  Après reset → state={self.bms.state.name}  DTC={self.bms.dtc_flag}")
        print(f"  fault_memory reset : {fm_reset['active_faults']} (attendu: vide)")

        # Cycle 2 : UV
        self.bms.voltage = 2.5
        self.bms.check_faults()
        dtc_uv = self.bms.dtc_flag
        fm2    = self.bms.get_fault_memory_report()

        print(f"  Cycle UV → DTC={dtc_uv}  state={self.bms.state.name}")
        print(f"  fault_memory : {fm2['active_faults']}")

        result.add_check("DTC=1 pendant OV",         1,       dtc_ov,                         dtc_ov == 1)
        result.add_check("fault_memory OV=True",     True,    fm1['detail']['OVERVOLTAGE'],    fm1['detail']['OVERVOLTAGE'])
        result.add_check("fault_memory reset OK",    0,       fm_reset['count'],               fm_reset['count'] == 0)
        result.add_check("DTC=3 pendant UV",         3,       dtc_uv,                         dtc_uv == 3)
        result.add_check("fault_memory UV=True",     True,    fm2['detail']['UNDERVOLTAGE'],   fm2['detail']['UNDERVOLTAGE'])
        result.add_check("state==FAULT après UV",    "FAULT", self.bms.state.name,            self.bms.state.name == "FAULT")

        result.finalize()
        self.results.append(result)
        print(result.summary())
        return result

    # ==============================
    # COMBINED F3 — OT + SENSOR
    # ==============================
    def validate_combined_ot_sensor(self):
        """F3 : OT + Sensor Stuck — vraie faute vs capteur mort."""
        result = ValidationResult("COMBINED_F3", "OT + Sensor Stuck")

        self.injector.inject_combined([
            {"type": "overtemperature",   "value": 75,  "duration_ms": 3000},
            {"type": "sensor_corruption", "signal": "temperature",
             "corruption_type": "stuck",  "duration_ms": 3000},
        ])
        time.sleep(0.4)
        self.bms._apply_injected_faults()
        self.bms.check_faults()
        fm = self.bms.get_fault_memory_report()

        print(f"  ┌─ fault_memory F3 ───────────────────────────")
        print(f"  │  dtc_flag CAN    = {fm['dtc_primary']} (2=OT)")
        print(f"  │  OVERTEMPERATURE = {fm['detail']['OVERTEMPERATURE']}")
        print(f"  │  SENSOR_FAULT    = {fm['detail']['SENSOR_FAULT']}")
        print(f"  │  Fautes actives  = {fm['active_faults']}")
        print(f"  └─ Sans fault_memory : impossible distinguer OT réelle vs capteur mort")

        result.add_check("State == FAULT",           "FAULT", self.bms.state.name,                  self.bms.state.name == "FAULT")
        result.add_check("DTC=2 (OT ou Sensor)",     2,       self.bms.dtc_flag,                    self.bms.dtc_flag == 2)
        result.add_check("fault_memory OT=True",     True,    fm['detail']['OVERTEMPERATURE'],       fm['detail']['OVERTEMPERATURE'])
        result.add_check("fault_memory SENSOR=True", True,    fm['detail']['SENSOR_FAULT'],          fm['detail']['SENSOR_FAULT'],
                         "Distinguable uniquement via fault_memory")

        result.finalize()
        self.results.append(result)
        print(result.summary())
        return result

    # ==============================
    # COMBINED F4 — COMMLOSS + OV
    # ==============================
    def validate_combined_comm_ov(self):
        """F4 : CommLoss + OV — faute non transmissible sur CAN mort."""
        result = ValidationResult("COMBINED_F4", "CommLoss + OV")

        records = self.injector.inject_combined([
            {"type": "communication_loss", "duration_ms": 3000},
            {"type": "overvoltage",        "value": 4.5, "duration_ms": 3000},
        ])
        time.sleep(0.4)
        self.bms._apply_injected_faults()
        self.bms.check_faults()

        cl_active = any(r["type"] == "COMMUNICATION_LOSS" and
                        r["status"] == "ACTIVE" for r in records)
        fm = self.bms.get_fault_memory_report()

        print(f"  ┌─ fault_memory F4 ───────────────────────────")
        print(f"  │  dtc_flag CAN    = {fm['dtc_primary']} (1=OV, non transmis)")
        print(f"  │  OVERVOLTAGE     = {fm['detail']['OVERVOLTAGE']}")
        print(f"  │  COMM_LOSS       = {fm['detail']['COMM_LOSS']}")
        print(f"  │  Fautes actives  = {fm['active_faults']}")
        print(f"  └─ DTC=1 local mais CAN mort → ECU non alerté")

        result.add_check("CommLoss ACTIVE",       True,    cl_active,                 cl_active)
        result.add_check("OV détecté DTC=1",      1,       self.bms.dtc_flag,        self.bms.dtc_flag == 1)
        result.add_check("State == FAULT",        "FAULT", self.bms.state.name,      self.bms.state.name == "FAULT")
        result.add_check("fault_memory OV=True",  True,    fm['detail']['OVERVOLTAGE'], fm['detail']['OVERVOLTAGE'])
        result.add_check("fault_memory CL=True",  True,    fm['detail']['COMM_LOSS'],   fm['detail']['COMM_LOSS'],
                         "DTC non transmis car CAN mort")

        result.finalize()
        self.results.append(result)
        print(result.summary())
        return result

    # ==============================
    # BOUNDARY TESTS
    # ==============================
    def validate_boundary(self, label, signal, value, expected_state, expected_dtc):
        """Test de frontière générique."""
        result = ValidationResult(f"BOUNDARY_{label}", f"Boundary {label}")

        setattr(self.bms, signal, value)
        self.bms.check_faults()

        result.add_check(
            f"{signal}={value} → state",
            expected_state,
            self.bms.state.name,
            self.bms.state.name == expected_state
        )
        result.add_check(
            f"DTC attendu={expected_dtc}",
            expected_dtc,
            self.bms.dtc_flag,
            self.bms.dtc_flag == expected_dtc
        )

        result.finalize()
        self.results.append(result)
        print(result.summary())
        return result

    # ==============================
    # FULL PIPELINE I5
    # ==============================
    def validate_full_pipeline(self, scenario, dbc_parser=None):
        """I5 : JSON → Inject → BMS → CAN → DBC → Validate → Report."""
        result = ValidationResult("PIPELINE_I5", "Full Pipeline")

        # 1. Charger depuis JSON
        result.add_check("Scénario JSON chargé", True, scenario is not None, scenario is not None)

        # 2. Injection via inject_from_scenario
        record = self.injector.inject_from_scenario(scenario)
        result.add_check("Injection depuis JSON", True, record is not None, record is not None)

        # 3. BMS réagit
        time.sleep(0.3)
        self.bms._apply_injected_faults()
        self.bms.check_faults()
        result.add_check("BMS en FAULT", "FAULT", self.bms.state.name, self.bms.state.name == "FAULT")

        # 4. CAN data générée
        can_data    = self.bms.get_can_data(0x100)
        can_data_fm = self.bms.get_can_data(0x101)
        can_ok      = len(can_data) == 8 and len(can_data_fm) == 8
        result.add_check("CAN data 8 octets (0x100)", True, can_ok, can_ok)
        print(f"  CAN 0x100 : {can_data}")
        print(f"  CAN 0x101 : {can_data_fm}  (fault_memory)")

        # 5. DBC decode (si parser fourni)
        if dbc_parser:
            decoded = dbc_parser.decode(0x100, can_data)
            dbc_ok  = len(decoded) > 0
            result.add_check("DBC décodage OK", True, dbc_ok, dbc_ok)
            if dbc_ok:
                print(f"  DBC décodé : {decoded}")
        else:
            result.add_check("DBC décodage", "skipped", "no parser", True)

        # 6. Validation PASS/FAIL
        expected_dtc = scenario["expected_response"].get("dtc_flag", -1)
        result.add_check("DTC correct", expected_dtc, self.bms.dtc_flag, self.bms.dtc_flag == expected_dtc)

        # 7. Rapport
        fm = self.bms.get_fault_memory_report()
        result.add_check("fault_memory mise à jour", True, fm['count'] > 0, fm['count'] > 0)

        result.finalize()
        self.results.append(result)
        print(result.summary())
        return result

    # ==============================
    # GENERATE REPORT
    # ==============================
    def generate_report(self, output_file="reports/validation_report.txt"):
        import os
        os.makedirs("reports", exist_ok=True)

        total  = len(self.results)
        passed = sum(1 for r in self.results if r.verdict == Verdict.PASS)
        score  = int((passed / total) * 100) if total > 0 else 0

        lines = [
            "=" * 60,
            "  RAPPORT DE VALIDATION — PHASE 4",
            f"  Date  : {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}",
            f"  Total : {total}  |  PASS : {passed}  |  FAIL : {total-passed}",
            f"  Score : {score}%",
            "=" * 60,
        ]
        for r in self.results:
            lines.append(f"\n[{r.verdict.value}] {r.scenario_name}")
            for c in r.checks:
                icon = "✔" if c["passed"] else "✘"
                lines.append(f"  {icon} {c['check']} → {c['observed']}")

        report = "\n".join(lines)
        with open(output_file, "w") as f:
            f.write(report)
        logger.info(f"Rapport sauvegardé : {output_file}")
        return report
