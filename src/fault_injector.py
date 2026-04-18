
#!/usr/bin/env python3
"""
Fault Injector Module - Phase 3
"""
 
import time
import threading
import logging
import random
from datetime import datetime
 
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)
 
class FaultInjector:
    """Professional fault injection engine"""
    def __init__(self, bms):
        self.bms = bms
        self.active_faults = []
        self.fault_history = []
    def inject_overvoltage(self, target_voltage: float, duration_ms: int = 3000):
        """Inject overvoltage fault"""
        logger.info(f"⚡ INJECTING: Overvoltage to {target_voltage}V for {duration_ms}ms")
        fault_record = {
            "type": "OVERVOLTAGE",
            "value": target_voltage,
            "start_time": datetime.now(),
            "duration_ms": duration_ms,
            "status": "ACTIVE"
        }
        self.bms.inject_fault("overvoltage", target_voltage)
        self.active_faults.append(fault_record)
        def remove_fault():
            time.sleep(duration_ms / 1000.0)
            self.bms.inject_fault("clear", 0)
            fault_record["status"] = "REMOVED"
            fault_record["end_time"] = datetime.now()
            logger.info(f"✓ Overvoltage fault removed after {duration_ms}ms")
        threading.Thread(target=remove_fault, daemon=True).start()
        return fault_record
    def inject_overtemperature(self, target_temp: float, duration_ms: int = 3000):
        """Inject overtemperature fault"""
        logger.info(f"🌡️ INJECTING: Overtemperature to {target_temp}°C for {duration_ms}ms")
        fault_record = {
            "type": "OVERTEMPERATURE",
            "value": target_temp,
            "start_time": datetime.now(),
            "duration_ms": duration_ms,
            "status": "ACTIVE"
        }
        self.bms.inject_fault("overtemperature", target_temp)
        self.active_faults.append(fault_record)
        def remove_fault():
            time.sleep(duration_ms / 1000.0)
            self.bms.inject_fault("clear", 0)
            fault_record["status"] = "REMOVED"
            logger.info(f"✓ Overtemperature fault removed")
        threading.Thread(target=remove_fault, daemon=True).start()
        return fault_record
    def inject_sensor_corruption(self, signal: str, corruption_type: str = "random", duration_ms: int = 2000):
        """Inject sensor data corruption"""
        import random
        logger.info(f"🔧 INJECTING: Sensor corruption on {signal} ({corruption_type})")
        original_value = getattr(self.bms, signal, 25)
        fault_record = {
            "type": "SENSOR_CORRUPTION",
            "signal": signal,
            "corruption_type": corruption_type,
            "start_time": datetime.now(),
            "duration_ms": duration_ms,
            "status": "ACTIVE"
        }
        def corrupt():
            start = time.time()
            while (time.time() - start) < (duration_ms / 1000.0):
                if corruption_type == "random":
                    corrupted = random.uniform(0, 100)
                elif corruption_type == "stuck":
                    corrupted = 999
                else:
                    corrupted = original_value + random.uniform(-10, 10)
                setattr(self.bms, signal, corrupted)
                time.sleep(0.1)
            setattr(self.bms, signal, original_value)
            fault_record["status"] = "REMOVED"
            logger.info(f"✓ Sensor corruption removed, restored to {original_value}")
        threading.Thread(target=corrupt, daemon=True).start()
        self.active_faults.append(fault_record)
        return fault_record
    def get_status(self) -> dict:
        """Get current fault injection status"""
        return {
            "active_faults": len([f for f in self.active_faults if f["status"] == "ACTIVE"]),
            "total_injected": len(self.fault_history),
            "active_list": [f["type"] for f in self.active_faults if f.get("status") == "ACTIVE"]
        }
