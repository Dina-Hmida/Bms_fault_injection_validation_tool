#!/usr/bin/env python3
"""
DBC Parser - Phase 3
Parses a basic .dbc file and decodes CAN messages.
Author: Dina Hmida - ENTECOM
"""

import re
import logging

logger = logging.getLogger(__name__)


# ============================================================
# SIGNAL CLASS
# ============================================================
class DBCSignal:
    """Represents one signal inside a CAN message."""

    def __init__(self, name, start_bit, length, scale, offset, unit, receivers):
        self.name      = name
        self.start_bit = start_bit
        self.length    = length
        self.scale     = scale
        self.offset    = offset
        self.unit      = unit
        self.receivers = receivers

    def decode(self, raw_bytes):
        """
        Extract and scale this signal from a raw CAN payload.
        Supports little-endian signals only (@1+).
        """

        byte_index = self.start_bit // 8

        # Safety check
        if byte_index >= len(raw_bytes):
            return None

        raw_value = 0

        # FIX: correct byte calculation
        num_bytes = (self.length + 7) // 8

        for i in range(num_bytes):
            if byte_index + i < len(raw_bytes):
                raw_value |= raw_bytes[byte_index + i] << (8 * i)

        # Apply mask
        mask = (1 << self.length) - 1
        raw_value = raw_value & mask

        # Scale + offset
        physical_value = raw_value * self.scale + self.offset

        return round(physical_value, 3)

    def __repr__(self):
        return (
            f"DBCSignal(name={self.name}, "
            f"bit={self.start_bit}, "
            f"len={self.length}, "
            f"scale={self.scale}, "
            f"unit={self.unit})"
        )


# ============================================================
# MESSAGE CLASS
# ============================================================
class DBCMessage:
    """Represents one CAN message (BO_ block) from the DBC."""

    def __init__(self, msg_id, name, dlc, sender):
        self.msg_id  = msg_id
        self.name    = name
        self.dlc     = dlc
        self.sender  = sender
        self.signals = {}

    def add_signal(self, signal):
        self.signals[signal.name] = signal

    def decode_frame(self, raw_bytes):
        result = {}
        for name, sig in self.signals.items():
            value = sig.decode(raw_bytes)
            if value is not None:
                result[name] = value
        return result

    def __repr__(self):
        return f"DBCMessage(id=0x{self.msg_id:X}, name={self.name})"


# ============================================================
# PARSER CLASS
# ============================================================
class DBCParser:
    """Basic DBC parser for decoding CAN frames."""

    def __init__(self, dbc_path):
        self.dbc_path = dbc_path
        self.messages = {}
        self.values   = {}
        self._parse()
    def list_messages(self):
        """Afficher tous les messages et signaux du DBC"""
        for msg_id, msg in self.messages.items():
            print(f"0x{msg_id:03X} ({msg_id}) : {msg.name}")
            for sig in msg.signals:
                print(f"   - {sig}")

    def _parse(self):
        try:
            with open(self.dbc_path, "r") as f:
                content = f.read()
        except FileNotFoundError:
            logger.error(f"DBC file not found: {self.dbc_path}")
            return

        # Patterns
        bo_pattern = re.compile(r'^BO_\s+(\d+)\s+(\w+)\s*:\s*(\d+)\s+(\w+)', re.MULTILINE)
        sg_pattern = re.compile(
            r'^\s+SG_\s+(\w+)\s*:\s*(\d+)\|(\d+)@\d+[+-]\s*'
            r'\(([\d.+-]+),([\d.+-]+)\)\s*\[([\d.+-]+)\|([\d.+-]+)\]\s*"([^"]*)"\s*([\w,]*)',
            re.MULTILINE
        )
        val_pattern = re.compile(
            r'^VAL_\s+(\d+)\s+(\w+)\s+((?:\d+\s+"[^"]*"\s*)+)', re.MULTILINE
        )

        # Messages
        for m in bo_pattern.finditer(content):
            msg_id = int(m.group(1))
            msg = DBCMessage(msg_id, m.group(2), int(m.group(3)), m.group(4))
            self.messages[msg_id] = msg

        # Signals
        lines = content.split('\n')
        current_msg_id = None

        for line in lines:
            bo_m = bo_pattern.match(line)
            if bo_m:
                current_msg_id = int(bo_m.group(1))
                continue

            if current_msg_id is not None:
                sg_m = sg_pattern.match(line)
                if sg_m:
                    sig = DBCSignal(
                        name      = sg_m.group(1),
                        start_bit = int(sg_m.group(2)),
                        length    = int(sg_m.group(3)),
                        scale     = float(sg_m.group(4)),
                        offset    = float(sg_m.group(5)),
                        unit      = sg_m.group(8),
                        receivers = sg_m.group(9).split(',') if sg_m.group(9) else []
                    )
                    if current_msg_id in self.messages:
                        self.messages[current_msg_id].add_signal(sig)

        # Value descriptions
        for m in val_pattern.finditer(content):
            msg_id = int(m.group(1))
            sig_name = m.group(2)
            pairs = re.findall(r'(\d+)\s+"([^"]*)"', m.group(3))
            self.values[(msg_id, sig_name)] = {int(k): v for k, v in pairs}

        logger.info(f"DBC loaded: {len(self.messages)} messages")

    # ============================================================
    # DECODE FUNCTION
    # ============================================================
    def decode(self, msg_id, raw_bytes):
        if msg_id not in self.messages:
            return {}

        msg = self.messages[msg_id]
        raw = msg.decode_frame(raw_bytes)
        result = {}

        for sig_name, value in raw.items():
            sig = msg.signals[sig_name]
            label = self.values.get((msg_id, sig_name), {}).get(int(value), "")

            result[sig_name] = {
                "value": value,
                "unit": sig.unit,
                "label": label
            }

        return result

    def print_decoded(self, msg_id, raw_bytes):
        decoded = self.decode(msg_id, raw_bytes)

        if not decoded:
            print(f"Unknown message ID: 0x{msg_id:X}")
            return

        msg = self.messages[msg_id]

        print(f"\n=== {msg.name} (0x{msg_id:X}) ===")
        for sig_name, info in decoded.items():
            label = f" [{info['label']}]" if info['label'] else ""
            unit  = f" {info['unit']}" if info['unit'] else ""
            print(f"{sig_name:15} = {info['value']}{unit}{label}")
# ============================================================
# TEST (run: python3 src/dbc_parser.py)
# ============================================================
if __name__ == "__main__":
    import sys
    import os
    
    # Configurer le logging
    logging.basicConfig(level=logging.INFO)
    
    # Chemin vers le fichier DBC
    dbc_path = "config/bms.dbc"
    
    print("=" * 50)
    print("DBC Parser - Phase 3 Test")
    print("=" * 50)
    
    parser = DBCParser(dbc_path)
    
    if parser.messages:
        print(f"\n✅ {len(parser.messages)} messages chargés:\n")
        for msg_id, msg in parser.messages.items():
            print(f"  0x{msg_id:03X} ({msg_id}) : {msg.name}")
            for sig_name in msg.signals:
                print(f"      - {sig_name}")
        
        # Test décodage BMS_STATUS
        print(f"\n📊 Test décodage BMS_STATUS (0x100):")
        test_data = [37, 25, 1, 0, 0, 0, 0, 0]
        parser.print_decoded(256, test_data)
        
    else:
        print("❌ Aucun message trouvé")
