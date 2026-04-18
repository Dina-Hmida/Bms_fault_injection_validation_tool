
#!/usr/bin/env python3
"""
Main entry point - BMS Validation Tool
"""

 

import sys
import os
import time
import threading

 

sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'src'))

 

from config_manager import ConfigManager
from bms_simulator import BMSSimulator
from fault_injector import FaultInjector
from can_interface import CANInterface

 

import logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

 

class BMSValidationTool:
    """Main orchestrator"""

    def __init__(self):
        self.config = ConfigManager()
        self.can = CANInterface()
        self.bms = None
        self.fault_injector = None
        self.running = True

    def can_send_callback(self):
        """Callback to send BMS data on CAN"""
        data = self.bms.get_can_data(0x100)
        self.can.send(0x100, data)
        data = self.bms.get_can_data(0x102)
        self.can.send(0x102, data)

    def setup(self):
        """Initialize all components"""
        logger.info("="*50)
        logger.info("BMS Validation Tool - Phase 1-3")
        logger.info("="*50)

        if not self.can.connect():
            return False

        self.bms = BMSSimulator(self.config)
        self.fault_injector = FaultInjector(self.bms)

        return True

    def _print_status(self):
        """Print current BMS status"""
        logger.info(f"   Voltage: {self.bms.voltage:.2f}V | Temp: {self.bms.temperature:.1f}°C | State: {self.bms.state.name} | DTC: {self.bms.dtc_flag}")

    def run_demo(self):
        """Run demonstration with fault injection"""
        logger.info("\n📋 DEMO MODE - Injecting controlled faults\n")

        logger.info("Step 1: BMS running normally...")
        time.sleep(2)
        self._print_status()

        logger.info("\nStep 2: Injecting OVERVOLTAGE fault")
        self.fault_injector.inject_overvoltage(4.5, 3000)
        time.sleep(1)
        self._print_status()
        time.sleep(3)

        logger.info("\nStep 3: Injecting OVERTEMPERATURE fault")
        self.fault_injector.inject_overtemperature(75, 3000)
        time.sleep(1)
        self._print_status()
        time.sleep(3)

        logger.info("\n✅ Demo complete")

    def run(self):
        """Main execution"""
        if not self.setup():
            logger.error("Setup failed")
            return

        bms_thread = threading.Thread(
            target=self.bms.run,
            args=(self.can_send_callback,),
            daemon=True
        )
        bms_thread.start()

        self.run_demo()

        try:
            while self.running:
                time.sleep(1)
        except KeyboardInterrupt:
            logger.info("\nShutting down...")
            self.bms.stop()
            self.can.disconnect()

 

if __name__ == "__main__":
    tool = BMSValidationTool()
    tool.run()

