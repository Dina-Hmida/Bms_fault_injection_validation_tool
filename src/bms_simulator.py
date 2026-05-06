#!/usr/bin/env python3
"""
BMS Simulator - State Machine
Author: Dina Hmida - ENTECOM
"""
import threading
import logging
from enum import Enum

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class BMSState(Enum):
    NORMAL   = 0
    FAULT    = 1
    SAFE     = 2
    RECOVERY = 3


class BMSSimulator:

    def __init__(self, config_manager):
        self.config      = config_manager
        thresholds       = self.config.get_all_thresholds()
        self.voltage_max     = thresholds.get("voltage_max", 4.2)
        self.voltage_min     = thresholds.get("voltage_min", 3.0)
        self.temperature_max = thresholds.get("temperature_max", 60)

        self.voltage     = 3.7
        self.temperature = 25.0
        self.state       = BMSState.NORMAL

        # Mono-DTC — compatibilité CAN + Validator
        self.dtc_flag = 0

        # Multi-DTC leger — memoire de fautes
        self.fault_memory = {
            "OVERVOLTAGE"    : False,
            "OVERTEMPERATURE": False,
            "UNDERVOLTAGE"   : False,
            "SENSOR_FAULT"   : False,
            "COMM_LOSS"      : False,
        }

        self.fault_injected       = False
        self.injected_voltage     = None
        self.injected_temperature = None
        self.lock    = threading.Lock()
        self.running = True

        logger.info(f"BMS initialized: Vmin={self.voltage_min}V "
                    f"Vmax={self.voltage_max}V Tmax={self.temperature_max}C")

    # ─────────────────────────────────────────
    def inject_fault(self, fault_type, value):
        with self.lock:
            self.fault_injected = True
            if fault_type == "overvoltage":
                self.injected_voltage = value
                logger.warning(f"FAULT INJECTED: Overvoltage = {value}V")
            elif fault_type == "undervoltage":
                self.injected_voltage = value
                logger.warning(f"FAULT INJECTED: Undervoltage = {value}V")
            elif fault_type == "overtemperature":
                self.injected_temperature = value
                logger.warning(f"FAULT INJECTED: Overtemperature = {value}C")
            elif fault_type == "clear":
                self.fault_injected       = False
                self.injected_voltage     = None
                self.injected_temperature = None
                # fault_memory resetee au retour NORMAL (update_state_machine)
                logger.info("Faults cleared")

    # ─────────────────────────────────────────
    def _apply_injected_faults(self):
        with self.lock:
            if self.injected_voltage is not None:
                self.voltage = self.injected_voltage
            if self.injected_temperature is not None:
                self.temperature = self.injected_temperature

    # ─────────────────────────────────────────
    def check_faults(self):
        fault_detected = False

        if self.voltage > self.voltage_max:
            self.state    = BMSState.FAULT
            self.dtc_flag = 1
            self.fault_memory["OVERVOLTAGE"] = True
            logger.error(f"OVERVOLTAGE: {self.voltage:.2f}V > {self.voltage_max}V")
            fault_detected = True

        if self.temperature > self.temperature_max:
            if not fault_detected:
                self.state    = BMSState.FAULT
                self.dtc_flag = 2
            self.fault_memory["OVERTEMPERATURE"] = True
            logger.error(f"OVERTEMPERATURE: {self.temperature:.1f}C > "
                         f"{self.temperature_max}C")
            fault_detected = True

        if self.voltage < self.voltage_min:
            if not fault_detected:
                self.state    = BMSState.FAULT
                self.dtc_flag = 3
            self.fault_memory["UNDERVOLTAGE"] = True
            logger.error(f"UNDERVOLTAGE: {self.voltage:.2f}V < {self.voltage_min}V")
            fault_detected = True

        if fault_detected:
            self.state = BMSState.FAULT

        return fault_detected

    # ─────────────────────────────────────────
    def update_state_machine(self):
        if self.state == BMSState.FAULT:
            self.state = BMSState.SAFE
            logger.info("FAULT -> SAFE")

        elif self.state == BMSState.SAFE:
            if (self.voltage < 4.0 and
                    self.temperature < 50 and
                    not self.fault_injected):
                self.state = BMSState.RECOVERY
                logger.info("SAFE -> RECOVERY")

        elif self.state == BMSState.RECOVERY:
            self.state        = BMSState.NORMAL
            self.dtc_flag     = 0
            # Reset fault_memory au retour NORMAL
            self.fault_memory = {k: False for k in self.fault_memory}
            logger.info("RECOVERY -> NORMAL")

    # ─────────────────────────────────────────
    def get_can_data(self, message_id):
        if message_id == 0x100:
            return [
                int(self.voltage * 10),
                int(self.temperature),
                self.dtc_flag,
                self.state.value,
                0, 0, 0, 0
            ]
        if message_id == 0x101:
            return [
                int(self.fault_memory["OVERVOLTAGE"]),
                int(self.fault_memory["OVERTEMPERATURE"]),
                int(self.fault_memory["UNDERVOLTAGE"]),
                int(self.fault_memory["SENSOR_FAULT"]),
                int(self.fault_memory["COMM_LOSS"]),
                0, 0, 0
            ]
        return [0] * 8

    # ─────────────────────────────────────────
    def get_fault_memory_report(self):
        active = [k for k, v in self.fault_memory.items() if v]
        return {
            "active_faults": active,
            "count"        : len(active),
            "dtc_primary"  : self.dtc_flag,
            "detail"       : self.fault_memory,
        }
