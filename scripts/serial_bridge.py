"""
Milk Hub AMCU — Local Serial Hardware Bridge Daemon
==================================================
Listens to incoming RS-232 / USB Serial telemetry from Milk Analyzers
(Lactoscan, Ekomilk, Essae, Milkotester) and Weighing Scales, and forward
readings directly to the Milk Hub Ingest API (/api/admin/analyzer/ingest).

Usage:
    python scripts/serial_bridge.py --port COM3 --baud 9600
    python scripts/serial_bridge.py --list-ports
    python scripts/serial_bridge.py --simulate
"""

import sys
import time
import argparse
import requests

try:
    import serial
    import serial.tools.list_ports
except ImportError:
    serial = None

DEFAULT_SERVER = "http://127.0.0.1:5000"

def list_serial_ports():
    if not serial:
        print("[ERROR] pyserial is not installed. Install via: pip install pyserial")
        return []
    ports = serial.tools.list_ports.comports()
    print("\nAvailable Serial / COM Ports:")
    print("=" * 45)
    if not ports:
        print("  (No serial devices detected. Check USB cable and drivers.)")
    for p in ports:
        print(f"  * {p.device} - {p.description}")
    print("=" * 45 + "\n")
    return ports

def simulate_feed(server_url):
    print(f"[SIMULATOR] Streaming simulated analyzer readings to {server_url}...")
    import random
    while True:
        fat = round(random.uniform(3.8, 4.6), 2)
        clr = round(random.uniform(27.0, 29.5), 1)
        snf = round((clr / 4.0) + (0.2 * fat) + 0.36, 2)
        sample_line = f"FAT:{fat:.2f} SNF:{snf:.2f} CLR:{clr:.1f}"
        
        print(f"[SIMULATE] Generated line: {sample_line}")
        try:
            res = requests.post(
                f"{server_url}/api/admin/analyzer/ingest",
                json={"lines": [sample_line]},
                timeout=5
            )
            print(f"[SERVER] HTTP {res.status_code} - {res.text}")
        except Exception as e:
            print(f"[SERVER ERROR] Could not reach {server_url}: {e}")
        time.sleep(5)

def run_bridge(port_name, baud_rate, server_url):
    if not serial:
        print("[ERROR] pyserial is not installed. Please run: pip install pyserial")
        sys.exit(1)

    print(f"\n==========================================")
    print(f"  Milk Hub Hardware Serial Bridge")
    print(f"  Port: {port_name} | Baud: {baud_rate}")
    print(f"  Destination: {server_url}/api/admin/analyzer/ingest")
    print(f"==========================================\n")

    while True:
        try:
            print(f"[INFO] Connecting to {port_name} at {baud_rate} baud (8N1)...")
            with serial.Serial(port_name, baudrate=baud_rate, timeout=1) as ser:
                print(f"[CONNECTED] Listening for milk analyzer data stream on {port_name}. (Press Ctrl+C to stop)")
                while True:
                    raw = ser.readline()
                    if raw:
                        line = raw.decode("utf-8", errors="ignore").strip()
                        if line:
                            now_str = time.strftime("%H:%M:%S")
                            print(f"[{now_str}] Received: {line}")
                            try:
                                resp = requests.post(
                                    f"{server_url}/api/admin/analyzer/ingest",
                                    json={"lines": [line]},
                                    timeout=4
                                )
                                print(f"[{now_str}] Ingest Status: HTTP {resp.status_code} -> {resp.text}")
                            except requests.RequestException as re:
                                print(f"[{now_str}] [WARN] Forwarding failed: {re}")
        except serial.SerialException as se:
            print(f"[PORT ERROR] {se}. Reconnecting in 3 seconds...")
            time.sleep(3)
        except KeyboardInterrupt:
            print("\n[STOPPED] Serial bridge terminated by user.")
            break

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Milk Hub AMCU Serial Bridge")
    parser.add_argument("--port", default="COM3", help="Serial COM port (default: COM3)")
    parser.add_argument("--baud", type=int, default=9600, help="Baud rate (default: 9600)")
    parser.add_argument("--server", default=DEFAULT_SERVER, help=f"Milk Hub server URL (default: {DEFAULT_SERVER})")
    parser.add_argument("--list-ports", action="store_true", help="List all available COM ports and exit")
    parser.add_argument("--simulate", action="store_true", help="Run in mock simulation mode without physical serial hardware")

    args = parser.parse_args()

    if args.list_ports:
        list_serial_ports()
    elif args.simulate:
        simulate_feed(args.server)
    else:
        run_bridge(args.port, args.baud, args.server)
