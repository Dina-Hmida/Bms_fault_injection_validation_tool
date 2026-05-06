markdown
# Phase 2 — BMS Simulated Logic Documentation

**Author:** Dina Hmida - ENTECOM  
**Period:** 10 March → 5 April 2025  
**Goal:** Create the BMS Under Test

---

## 1. Architecture Overview
Voltage / Temperature (inputs)
↓
check_faults() ← Fault detection logic
↓
update_state_machine() ← FSM transitions
↓
get_can_data() ← CAN signal encoding
↓
CAN send (vcan0) ← Periodic CAN signals

text

### Project Structure
bms_project/
├── config/
│ ├── bms_config.json ← Fault thresholds
│ ├── can_ids.json ← CAN message map
│ └── fault_scenarios.json ← Reusable fault scenarios
├── src/
│ ├── config_manager.py ← JSON config loader
│ ├── can_interface.py ← SocketCAN abstraction
│ └── bms_simulator.py ← BMS state machine
└── scripts/
└── test_bms_state_machine.py ← Validation tests

text

---

## 2. State Machine (FSM)

The BMS has **4 internal states** modeled as a Finite State Machine:

| State    | Value | Description                                      |
|----------|-------|--------------------------------------------------|
| NORMAL   | 0     | Nominal operation. All parameters within limits. |
| FAULT    | 1     | Fault detected. DTC flag raised.                 |
| SAFE     | 2     | Degraded safe mode. Waiting for fault to clear.  |
| RECOVERY | 3     | Parameters back in range. Returning to NORMAL.   |

### FSM Transition Diagram
┌─────────────┐
│ NORMAL │ ← Initial state / after Recovery
└──────┬──────┘
│ Fault detected
│ (V > 4.2V OR T > 60°C OR V < 3.0V)
↓
┌─────────────┐
│ FAULT │ DTC raised (1, 2 or 3)
└──────┬──────┘
│ Automatic (update_state_machine)
↓
┌─────────────┐
│ SAFE │ Waiting for fault to clear
└──────┬──────┘
│ V < 4.0V AND T < 50°C AND fault cleared
↓
┌─────────────┐
│ RECOVERY │ DTC = 0
└──────┬──────┘
│ Automatic
↓
┌─────────────┐
│ NORMAL │ ← Back to nominal
└─────────────┘

text

### Transition Logic (code)

```python
def update_state_machine(self):
    if self.state == BMSState.FAULT:
        self.state = BMSState.SAFE              # FAULT → SAFE (auto)
    elif self.state == BMSState.SAFE:
        if self.voltage < 4.0 and self.temperature < 50 and not self.fault_injected:
            self.state = BMSState.RECOVERY      # SAFE → RECOVERY
    elif self.state == BMSState.RECOVERY:
        self.state = BMSState.NORMAL            # RECOVERY → NORMAL (auto)
        self.dtc_flag = 0                       # DTC cleared
3. Fault Detection Logic
3.1 Fault Thresholds
Parameter	Min Threshold	Max Threshold	DTC Raised
Voltage	3.0 V (DTC=3)	4.2 V (DTC=1)	1 or 3
Temperature	—	60 °C (DTC=2)	2
Current	—	200 A	—
SOC	10 %	100 %	—
3.2 DTC Flag Table
DTC Value	Fault Type	Condition
0	No fault	Normal operation
1	Overvoltage	V > 4.2V
2	Overtemperature	T > 60°C
3	Undervoltage	V < 3.0V
3.3 Fault Detection Code
python
def check_faults(self):
    if self.voltage > self.voltage_max:          # Overvoltage
        self.state = BMSState.FAULT
        self.dtc_flag = 1
        return True
    if self.temperature > self.temperature_max:  # Overtemperature
        self.state = BMSState.FAULT
        self.dtc_flag = 2
        return True
    if self.voltage < self.voltage_min:          # Undervoltage
        self.state = BMSState.FAULT
        self.dtc_flag = 3
        return True
    return False
4. CAN Message Map
All CAN messages use standard 11-bit IDs on interface vcan0.

Message Name	ID (hex)	ID (dec)	DLC	Description
BMS_STATUS	0x100	256	8	Main status: voltage, temp, state, DTC
BMS_FAULT	0x101	257	8	Fault notification + DTC code
BMS_SENSOR	0x102	258	8	Raw sensor data
BMS_DIAGNOSTIC	0x103	259	8	Diagnostic data (reserved)
FAULT_INJECTION	0x200	512	8	Fault injection command (Phase 3)
VALIDATOR_CMD	0x300	768	8	Validator command (Phase 4)
4.1 BMS_STATUS Signal Layout (ID=0x100)
Byte	Signal	Scale	Unit	Example
0	voltage	÷ 10	V	37 → 3.7 V
1	temperature	× 1	°C	25 → 25 °C
2	dtc_flag	× 1	—	1 = OV fault
3	state	× 1	—	0 = NORMAL
4–7	(reserved)	—	—	0x00
4.2 Periodic CAN Transmission (live demo)
text
candump vcan0 output example:
vcan0  100   [8]  25 19 00 00 00 00 00 00   ← NORMAL (V=3.7, T=25°C, DTC=0)
vcan0  100   [8]  2D 1E 01 01 00 00 00 00   ← FAULT  (V=4.5V, DTC=1, State=FAULT)
vcan0  100   [8]  2D 1E 01 02 00 00 00 00   ← SAFE   (V=4.5V, DTC=1, State=SAFE)
vcan0  100   [8]  25 19 00 00 00 00 00 00   ← NORMAL (V=3.7V, T=25°C, recovered)
5. Configuration Files
5.1 bms_config.json — BMS Parameters
json
{
  "bms_parameters": {
    "voltage_min": 3.0,
    "voltage_max": 4.2,
    "temperature_min": -20,
    "temperature_max": 60,
    "current_max": 200,
    "soc_min": 10,
    "soc_max": 100
  },
  "state_machine": {
    "states": ["NORMAL", "FAULT", "SAFE", "RECOVERY"],
    "transitions": {
      "NORMAL_TO_FAULT": "voltage > voltage_max OR temperature > temperature_max",
      "FAULT_TO_SAFE": "auto",
      "SAFE_TO_RECOVERY": "voltage < 4.0 AND temperature < 50",
      "RECOVERY_TO_NORMAL": "auto"
    }
  },
  "can_config": {
    "channel": "vcan0",
    "interface": "socketcan",
    "bitrate": 500000
  }
}
5.2 can_ids.json — CAN Identifiers
json
{
  "CAN_IDS": {
    "BMS_STATUS": 256,
    "BMS_FAULT": 257,
    "BMS_SENSOR": 258,
    "BMS_DIAGNOSTIC": 259,
    "FAULT_INJECTION": 512,
    "VALIDATOR_COMMAND": 768
  }
}
6. Module Descriptions
6.1 config_manager.py
Centralizes all JSON configuration loading. Provides a single interface for thresholds, CAN IDs, and fault scenarios. Handles FileNotFoundError and JSONDecodeError gracefully.

6.2 can_interface.py
Abstracts all CAN communication via python-can + SocketCAN. Manages connection to vcan0, sends 8-byte CAN frames, and handles disconnection. Data is automatically truncated to 8 bytes if longer.

6.3 bms_simulator.py
Core module. Implements the FSM, fault detection logic, manual fault injection, and CAN data generation. Uses threading.Lock for thread-safety when injecting faults from external threads.

7. Validation Results
Tests run with: python3 scripts/test_bms_state_machine.py

Test	Description	Expected	Result
1	Initial state	NORMAL	✔ PASS
2	Overvoltage (4.5V > 4.2V)	FAULT, DTC=1	✔ PASS
3	Transition FAULT → SAFE	SAFE	✔ PASS
4	Overtemperature (75°C > 60°C)	FAULT, DTC=2	✔ PASS
5	Undervoltage (2.5V < 3.0V)	FAULT, DTC=3	✔ PASS
6	Full cycle → NORMAL	NORMAL	✔ PASS
Score : 6/6 — 100% — PHASE 2 FULLY VALIDATED

8. How to Run
8.1 Setup vcan0 Interface
bash
sudo modprobe vcan
sudo ip link add dev vcan0 type vcan 2>/dev/null || true
sudo ip link set up vcan0
8.2 Run Validation Tests
bash
cd ~/bms_project
source myenv/bin/activate
python3 scripts/test_bms_state_machine.py
8.3 Live CAN Demo (2 terminals)
Terminal 1 - Observer:

bash
candump vcan0
Terminal 2 - Run BMS:

bash
cd ~/bms_project
source myenv/bin/activate
python3 scripts/run_validator.py
8.4 Inject Faults Manually (Python)
python
from src.bms_simulator import BMSSimulator
from src.config_manager import ConfigManager
from src.fault_injector import FaultInjector

config = ConfigManager()
bms = BMSSimulator(config)
injector = FaultInjector(bms)

# Inject overvoltage for 3 seconds
injector.inject_overvoltage(4.5, 3000)
9. Conclusion
Phase 2 is 100% complete with:

✅ Functional Simulated BMS

✅ Defined state machine (4 states)

✅ CAN message map

✅ Fault detection logic

✅ DTC / Diagnostic flags

✅ Recovery logic

✅ Configurable fault thresholds (Voltage, Temperature)

✅ Validation tests (6/6)

✅ Complete documentation
