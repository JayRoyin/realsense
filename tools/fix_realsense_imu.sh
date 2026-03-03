#!/bin/bash
# RealSense D455 IMU Permission Fixer
# Run this script at login or as a systemd service to fix IMU permissions

echo "Fixing RealSense D455 IMU permissions..."

# Find and fix all IIO devices related to RealSense
for device in /sys/bus/iio/devices/iio:device*; do
    if [ -f "$device/name" ]; then
        name=$(cat "$device/name" 2>/dev/null)
        if [[ "$name" == *"HID-SENSOR"* ]]; then
            echo "  Found: $name"
            chmod -R 777 "$device" 2>/dev/null
            chmod -R 777 "$device/scan_elements" 2>/dev/null
            chmod -R 777 "$device/buffer" 2>/dev/null
            chmod -R 777 "$device/trigger" 2>/dev/null
        fi
    fi
done

# Also fix trigger devices
for trigger in /sys/bus/iio/devices/trigger*; do
    if [ -d "$trigger" ]; then
        chmod -R 777 "$trigger" 2>/dev/null
    fi
done

echo "Done!"
