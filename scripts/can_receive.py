#!/usr/bin/env python3
"""Phase 1: CAN Receive Script - Validates CAN reception"""
 
import can
import sys
import signal
 
running = True
 
def signal_handler(sig, frame):
    global running
    print("\n⏹️ Stopping receiver...")
    running = False
 
def receive_can_messages(channel='vcan0'):
    try:
        bus = can.interface.Bus(channel=channel, interface='socketcan')
        print(f"👂 Listening on {channel} (Press Ctrl+C to stop)")
        print("-" * 50)
        while running:
            msg = bus.recv(timeout=1)
            if msg:
                data_hex = ' '.join(f'{b:02X}' for b in msg.data)
                print(f"0x{msg.arbitration_id:03X} [{len(msg.data)}] {data_hex}")
        bus.shutdown()
    except Exception as e:
        print(f"❌ Error: {e}")
 
if __name__ == "__main__":
    signal.signal(signal.SIGINT, signal_handler)
    channel = sys.argv[1] if len(sys.argv) > 1 else 'vcan0'
    receive_can_messages(channel)
