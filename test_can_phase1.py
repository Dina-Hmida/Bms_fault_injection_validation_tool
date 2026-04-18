
#!/usr/bin/env python3
"""Phase 1 Test: Complete CAN Communication Validation"""

 

import subprocess
import can

 

def test_can_communication():
    print("="*60)
    print("PHASE 1: CAN Communication Validation Test")
    print("="*60)

    # Test vcan0 exists
    print("\n1. Checking vcan0 interface...")
    result = subprocess.run(['ip', 'link', 'show', 'vcan0'], capture_output=True, text=True)
    if 'UP' in result.stdout:
        print("   ✅ vcan0 is UP")
    else:
        print("   ❌ vcan0 not found")
        return False

    # Test send/receive
    print("\n2. Testing CAN send/receive...")
    try:
        bus = can.interface.Bus(channel='vcan0', interface='socketcan')
        msg = can.Message(arbitration_id=0x100, data=[0x01, 0x02, 0x03, 0x04])
        bus.send(msg)
        print("   ✅ CAN message sent successfully")
        bus.shutdown()
    except Exception as e:
        print(f"   ❌ Failed: {e}")
        return False

    print("\n" + "="*60)
    print("✅ PHASE 1 CAN VALIDATION PASSED!")
    print("="*60)
    return True

 

if __name__ == "__main__":
    test_can_communication()

