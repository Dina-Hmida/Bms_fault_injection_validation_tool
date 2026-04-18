
#!/bin/bash
echo "🔧 Setting up vcan0..."

 

# Remove if exists
sudo ip link delete vcan0 2>/dev/null

 

# Load modules
sudo modprobe can
sudo modprobe can_raw
sudo modprobe vcan

 

# Create and activate
sudo ip link add dev vcan0 type vcan
sudo ip link set up vcan0

 

# Verify
if ip link show vcan0 | grep -q "UP"; then
    echo "✅ vcan0 is ready"
    ip -details link show vcan0
else
    echo "❌ vcan0 setup failed"
    exit 1
fi

