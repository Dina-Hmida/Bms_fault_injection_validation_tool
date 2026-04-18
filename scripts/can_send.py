#!/usr/bin/env python3
"""Phase 1: CAN Send Script - Validates CAN transmission"""
 
import can
import sys
 
def send_can_message(channel='vcan0', arbitration_id=0x123, data=[0x11, 0x22, 0x33, 0x44]):
    try:
        bus = can.interface.Bus(channel=channel, interface='socketcan')
        msg = can.Message(arbitration_id=arbitration_id, data=data, is_extended_id=False)
        bus.send(msg)
        print(f"✅ CAN message sent on {channel}")
        print(f"   ID: 0x{arbitration_id:X}")
        print(f"   Data: {' '.join(f'{b:02X}' for b in data)}")
        bus.shutdown()
        return True
    except Exception as e:
        print(f"❌ Failed to send: {e}")
        return False
 
if __name__ == "__main__":
    if len(sys.argv) > 2:
        can_id = int(sys.argv[1], 16)
        data = [int(x, 16) for x in sys.argv[2].split(',')]
        send_can_message(arbitration_id=can_id, data=data)
    else:
        send_can_message()
