#!/usr/bin/env python3
"""
Fault Injector Module - Phase 3
Author: Dina Hmida - ENTECOM
"""
import time
import threading
import logging
import random
from datetime import datetime

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class FaultInjector:

    def __init__(self, bms):
        self.bms          = bms
        self.active_faults = []
        self.fault_history = []

    # ─────────────────────────────────────────
    # OVERVOLTAGE
    # ─────────────────────────────────────────
    def inject_overvoltage(self, target_voltage, duration_ms=3000):
        logger.info(f"INJECTING: Overvoltage {target_voltage}V for {duration_ms}ms")
        record = self._make_record("OVERVOLTAGE", value=target_voltage,
                                   duration_ms=duration_ms)
        self.bms.inject_fault("overvoltage", target_voltage)

        def remove():
            time.sleep(duration_ms / 1000.0)
            self.bms.inject_fault("clear", 0)
            self.bms.voltage = 3.7
            record["status"] = "REMOVED"
            logger.info("Overvoltage removed")

        threading.Thread(target=remove, daemon=True).start()
        return record

    # ─────────────────────────────────────────
    # UNDERVOLTAGE  ← méthode dédiée (C3)
    # ─────────────────────────────────────────
    def inject_undervoltage(self, target_voltage, duration_ms=3000):
        logger.info(f"INJECTING: Undervoltage {target_voltage}V for {duration_ms}ms")
        record = self._make_record("UNDERVOLTAGE", value=target_voltage,
                                   duration_ms=duration_ms)
        self.bms.inject_fault("undervoltage", target_voltage)

        def remove():
            time.sleep(duration_ms / 1000.0)
            self.bms.inject_fault("clear", 0)
            self.bms.voltage = 3.7
            record["status"] = "REMOVED"
            logger.info("Undervoltage removed")

        threading.Thread(target=remove, daemon=True).start()
        return record

    # ─────────────────────────────────────────
    # OVERTEMPERATURE
    # ─────────────────────────────────────────
    def inject_overtemperature(self, target_temp, duration_ms=3000):
        logger.info(f"INJECTING: Overtemperature {target_temp}C for {duration_ms}ms")
        record = self._make_record("OVERTEMPERATURE", value=target_temp,
                                   duration_ms=duration_ms)
        self.bms.inject_fault("overtemperature", target_temp)

        def remove():
            time.sleep(duration_ms / 1000.0)
            self.bms.inject_fault("clear", 0)
            self.bms.temperature = 25.0
            record["status"] = "REMOVED"
            logger.info("Overtemperature removed")

        threading.Thread(target=remove, daemon=True).start()
        return record

    # ─────────────────────────────────────────
    # SENSOR CORRUPTION
    # ─────────────────────────────────────────
    def inject_sensor_corruption(self, signal, corruption_type="random",
                                  duration_ms=2000):
        logger.info(f"INJECTING: Sensor corruption on {signal} ({corruption_type})")
        original = getattr(self.bms, signal, 25)
        record = self._make_record("SENSOR_CORRUPTION", duration_ms=duration_ms,
                                   extra={"signal": signal,
                                          "corruption_type": corruption_type})

        def corrupt():
            t0 = time.time()
    # Marquer fault_memory dès le début
            if hasattr(self.bms, 'fault_memory'):
                self.bms.fault_memory["SENSOR_FAULT"] = True
            while (time.time() - t0) < (duration_ms / 1000.0):
                if corruption_type == "random":
                    val = random.uniform(0, 100)
                elif corruption_type == "stuck":
                    val = 999
                else:
                    val = original + random.uniform(-10, 10)
                setattr(self.bms, signal, val)
                time.sleep(0.1)
            setattr(self.bms, signal, original)
    # Effacer fault_memory à la fin
            if hasattr(self.bms, 'fault_memory'):
                self.bms.fault_memory["SENSOR_FAULT"] = False
            record["status"] = "REMOVED"
            logger.info(f"Sensor corruption removed, restored to {original}")

        threading.Thread(target=corrupt, daemon=True).start()
        return record

    # ─────────────────────────────────────────
    # COMMUNICATION LOSS
    # ─────────────────────────────────────────
    def inject_communication_loss(self, duration_ms=2000):
        logger.info(f"INJECTING: Communication loss for {duration_ms}ms")
        record = self._make_record("COMMUNICATION_LOSS", duration_ms=duration_ms)

        def comm_loss():
            # Marquer fault_memory
            if hasattr(self.bms, 'fault_memory'):
                self.bms.fault_memory["COMM_LOSS"] = True
            time.sleep(duration_ms / 1000.0)
            if hasattr(self.bms, 'fault_memory'):
                self.bms.fault_memory["COMM_LOSS"] = False
            record["status"] = "REMOVED"
            logger.info("Communication loss ended")

        threading.Thread(target=comm_loss, daemon=True).start()
        return record

    # ─────────────────────────────────────────
    # COMBINED  ← injection simultanée (F1→F6)
    # ─────────────────────────────────────────
    def inject_combined(self, fault_list):
        """
        Inject multiple faults simultaneously using threads.
        fault_list : list of dicts with keys 'type', 'value', 'duration_ms'

        Example:
            injector.inject_combined([
                {"type": "overvoltage",     "value": 4.5, "duration_ms": 3000},
                {"type": "overtemperature", "value": 75,  "duration_ms": 3000},
            ])
        """
        logger.info(f"INJECTING COMBINED: {[f['type'] for f in fault_list]}")
        records = []

        def launch(fault):
            ftype = fault["type"]
            val   = fault.get("value", 0)
            ms    = fault.get("duration_ms", 3000)

            if ftype == "overvoltage":
                records.append(self.inject_overvoltage(val, ms))
            elif ftype == "undervoltage":
                records.append(self.inject_undervoltage(val, ms))
            elif ftype == "overtemperature":
                records.append(self.inject_overtemperature(val, ms))
            elif ftype == "sensor_corruption":
                records.append(self.inject_sensor_corruption(
                    fault.get("signal", "temperature"),
                    fault.get("corruption_type", "stuck"), ms))
            elif ftype == "communication_loss":
                records.append(self.inject_communication_loss(ms))

        # Lance tous les threads en même temps
        threads = [threading.Thread(target=launch, args=(f,), daemon=True)
                   for f in fault_list]
        for t in threads:
            t.start()
        for t in threads:
            t.join(timeout=0.5)   # non-bloquant

        return records

    # ─────────────────────────────────────────
    # JSON SCENARIO EXECUTION  (C6)
    # ─────────────────────────────────────────
    def inject_from_scenario(self, scenario):
        """Inject fault based on a JSON scenario dict."""
        fault_type = scenario.get("type")
        params     = scenario.get("parameters", {})

        if fault_type == "overvoltage":
            return self.inject_overvoltage(
                params.get("voltage", 4.5),
                params.get("duration_ms", 3000))

        elif fault_type == "undervoltage":
            return self.inject_undervoltage(
                params.get("voltage", 2.5),
                params.get("duration_ms", 3000))

        elif fault_type == "overtemperature":
            return self.inject_overtemperature(
                params.get("temperature", 75),
                params.get("duration_ms", 3000))

        elif fault_type == "sensor_corruption":
            return self.inject_sensor_corruption(
                params.get("signal", "temperature"),
                params.get("corruption_type",
                           params.get("mode", "random")),
                params.get("duration_ms", 2000))

        elif fault_type == "communication_loss":
            return self.inject_communication_loss(
                params.get("duration_ms", 2000))

        else:
            logger.warning(f"Unknown fault type: {fault_type}")
            return None

    # ─────────────────────────────────────────
    # STATUS
    # ─────────────────────────────────────────
    def get_status(self):
        return {
            "active_faults" : len([f for f in self.active_faults
                                   if f["status"] == "ACTIVE"]),
            "total_injected": len(self.fault_history),
            "active_list"   : [f["type"] for f in self.active_faults
                                if f.get("status") == "ACTIVE"]
        }

    # ─────────────────────────────────────────
    # HELPER INTERNE
    # ─────────────────────────────────────────
    def _make_record(self, fault_type, value=None, duration_ms=0, extra=None):
        record = {
            "type"      : fault_type,
            "value"     : value,
            "start_time": datetime.now().strftime("%H:%M:%S"),
            "duration_ms": duration_ms,
            "status"    : "ACTIVE",
        }
        if extra:
            record.update(extra)
        self.active_faults.append(record)
        self.fault_history.append(record)
        return record
