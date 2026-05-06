#!/usr/bin/env python3
"""
CAN Interface Module
Author: Dina Hmida - ENTECOM
"""
import can
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class CANInterface:
    def __init__(self, channel="vcan0", interface="socketcan"):
        self.channel = channel
        self.interface = interface
        self.bus = None

    def connect(self):
        try:
            self.bus = can.interface.Bus(
                channel=self.channel,
                interface=self.interface
            )
            logger.info(f"Connected to {self.channel}")
            return True
        except Exception as e:
            logger.error(f"Connection failed: {e}")
            return False

    def send(self, arbitration_id, data):
        if self.bus is None:
            return False
        try:
            msg = can.Message(
                arbitration_id=arbitration_id,
                data=data[:8],
                is_extended_id=False
            )
            self.bus.send(msg)
            return True
        except Exception as e:
            logger.error(f"Send failed: {e}")
            return False

    def disconnect(self):
        if self.bus:
            self.bus.shutdown()
            logger.info("CAN disconnected")

