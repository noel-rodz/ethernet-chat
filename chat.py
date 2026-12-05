#!/usr/bin/env python3
"""Ethernet Chat: Layer 2 chat on raw frames (EtherType 0x88B5), no IP.
Usage: sudo python3 chat.py <iface> <dest_mac> <username>
Frame: Ethernet | type(1) seq(2) user(8) len(1) | payload
"""
import sys, struct, threading
from scapy.all import Ether, Raw, sendp, sniff, get_if_hwaddr

ETYPE = 0x88B5
MSG, ACK = 1, 2
HDR = struct.Struct("!BH8sB")  # type, seq, username, payload length

if len(sys.argv) != 4:
    sys.exit("usage: sudo python3 chat.py <iface> <dest_mac> <username>")
iface, dst, user = sys.argv[1], sys.argv[2], sys.argv[3]
me = get_if_hwaddr(iface)
waiting = {}   # seq -> Event, set when the ACK arrives
seq_counter = 0

def send_frame(ftype, seq, text=""):
    data = text.encode()[:200]
    hdr = HDR.pack(ftype, seq, user.encode()[:8], len(data))
    sendp(Ether(src=me, dst=dst, type=ETYPE) / Raw(hdr + data),
          iface=iface, verbose=False)

def on_frame(p):
    if Ether not in p or Raw not in p or p[Ether].src == me:
        return
    raw = bytes(p[Raw].load)
    if len(raw) < HDR.size:
        return
    ftype, seq, name, length = HDR.unpack(raw[:HDR.size])
    # Use the length field: Ethernet pads short frames to 60 bytes
    body = raw[HDR.size:HDR.size + length].decode(errors="ignore")
    name = name.rstrip(b"\x00").decode(errors="ignore")
    if ftype == MSG:
        print(f"\r[{name}] {body}\n> ", end="", flush=True)
        send_frame(ACK, seq)           # acknowledge receipt
    elif ftype == ACK and seq in waiting:
        waiting[seq].set()

def send_reliable(text):
    global seq_counter
    seq_counter += 1
    seq = seq_counter
    ev = waiting[seq] = threading.Event()
    if dst.lower() == "ff:ff:ff:ff:ff:ff":   # broadcast: no ACKs expected
        send_frame(MSG, seq, text)
        return
    for attempt in range(3):
        send_frame(MSG, seq, text)
        if ev.wait(2):
            print("  ✓ delivered")
            return
        print(f"  no ACK, retry {attempt + 1}/3")
    print("  ✗ failed to deliver")

threading.Thread(
    target=lambda: sniff(iface=iface, filter="ether proto 0x88b5",
                         prn=on_frame, store=0),
    daemon=True).start()

print(f"Chatting as {user} on {iface} ({me}) -> {dst}. Ctrl+C to quit.")
try:
    while True:
        msg = input("> ")
        if msg.strip():
            send_reliable(msg)
except (KeyboardInterrupt, EOFError):
    print("\nbye")
