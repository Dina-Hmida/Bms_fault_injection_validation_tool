#!/usr/bin/env python3
"""
Configuration Manager
Author: Dina Hmida - ENTECOM
"""
import json
import os

class ConfigManager:
    def __init__(self, config_dir="config"):
        self.config_dir = config_dir
        self.bms_config = {}
        self.fault_scenarios = {}
        self.can_ids = {}
        self._load_all()

    def _load_all(self):
        self.bms_config = self._load_json("bms_config.json")
        self.fault_scenarios = self._load_json("fault_scenarios.json")
        self.can_ids = self._load_json("can_ids.json")

    def _load_json(self, filename):
        filepath = os.path.join(self.config_dir, filename)
        try:
            with open(filepath, 'r') as f:
                return json.load(f)
        except FileNotFoundError:
            print(f"Warning: {filepath} not found")
            return {}
        except json.JSONDecodeError as e:
            print(f"Error: {filename}: {e}")
            return {}

    def get_all_thresholds(self):
        return self.bms_config.get("bms_parameters", {})

    def get_can_id(self, name):
        return self.can_ids.get("CAN_IDS", {}).get(name, 0)

    def get_fault_scenarios(self):
        return self.fault_scenarios.get("scenarios", [])
