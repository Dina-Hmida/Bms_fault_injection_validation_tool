# Phase 2 — Simulated BMS (Summary)

## 🎯 Objective
Design a simulated Battery Management System (BMS) capable of:
- Monitoring voltage and temperature
- Detecting faults
- Managing system states
- Sending CAN messages

---

## 🔁 Workflow

Config → BMS → Fault Detection → FSM → CAN

---

## 🔍 Fault Detection

- Overvoltage → V > 4.2V → DTC = 1  
- Overtemperature → T > 60°C → DTC = 2  
- Undervoltage → V < 3.0V → DTC = 3  

---

## 🔁 State Machine (FSM)

States:
- NORMAL
- FAULT
- SAFE
- RECOVERY

Cycle:
NORMAL → FAULT → SAFE → RECOVERY → NORMAL

---

## 📡 CAN Communication

Message ID: 0x100

| Byte | Signal |
|------|--------|
| 0 | Voltage |
| 1 | Temperature |
| 2 | DTC |
| 3 | State |

---

## 🧪 Validation

Test file:
scripts/test_bms_state_machine.py

✔ All tests passed (6/6)

---

## ✅ Conclusion

Phase 2 delivers a functional BMS with:
- Fault detection
- State machine
- CAN communication
- Automated validation
