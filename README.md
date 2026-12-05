# Ethernet Chat

A tiny chat protocol that runs directly on raw Ethernet frames (Layer 2 only). It uses a custom EtherType, `0x88B5` (reserved for local experiments), and **no IP addresses, no TCP, no UDP**. Two VMs talk to each other using only MAC addresses.

Built with Python and Scapy for my networks course.

## Features
- Layer 2 messaging with a custom frame format
- Sequence numbers and ACKs
- Automatic retransmission (3 tries, 2 second timeout) and a "failed to deliver" message
- Broadcast mode (`ff:ff:ff:ff:ff:ff`), with no ACKs

## Setup

**Topology:** two Ubuntu VMs in VirtualBox connected by one Internal Network.

1. Create an Ubuntu VM and set up its network adapters (Settings → Network):
   - **Adapter 1:** NAT (for installing packages)
   - **Adapter 2:** Internal Network, name `lanchat`
     - Advanced → **Promiscuous Mode: Allow All**
2. Install the dependencies:
   ```bash
   sudo apt update && sudo apt install -y python3-scapy tcpdump
   ```
3. Shut the VM down and **clone it**, choosing "Generate new MAC addresses for all network adapters".
4. On each VM, find the internal interface name and MAC address (no IP address is needed):
   ```bash
   ip link
   sudo ip link set enp0s8 up
   ```
   The interface is usually `enp0s8`, and the MAC is the `link/ether` value.
5. Copy `chat.py` onto both VMs.

## How to run

Each VM is given the **other** VM's MAC address and its own username. Use the real MACs.

```bash
# On VM-A
sudo python3 chat.py enp0s8 <VM-B MAC> alice

# On VM-B
sudo python3 chat.py enp0s8 <VM-A MAC> bob
```

Example: `sudo python3 chat.py enp0s8 08:00:27:11:22:33 alice`

Type a message and press Enter. You'll see `✓ delivered` when the other side ACKs. Stop one side and send a message to see the retries and `✗ failed to deliver`.

To capture the traffic for Wireshark:
```bash
sudo tcpdump -i enp0s8 -w chat.pcap ether proto 0x88b5
```
Then open `chat.pcap` in Wireshark with the filter `eth.type == 0x88b5`.

## Frame format

```
Ethernet | type(1) seq(2) user(8) len(1) | payload
```

| Field | Size | Description |
|---|---|---|
| Destination MAC | 6 bytes | Other VM's MAC (or `ff:ff:ff:ff:ff:ff` for broadcast) |
| Source MAC | 6 bytes | Sender's MAC |
| EtherType | 2 bytes | `0x88B5` |
| type | 1 byte | `1` = message, `2` = ACK |
| seq | 2 bytes | Sequence number, used to match ACKs to messages |
| user | 8 bytes | Username, padded with null bytes |
| len | 1 byte | Payload length (needed because Ethernet pads short frames) |
| payload | up to 200 bytes | Message text (UTF-8) |

## Demo
- Video: https://drive.google.com/file/d/1X--jAFzxuwacBeHU-MprZ-i4LMpNIUAk/view?usp=sharing
- Screenshots: 
	![Both chat terminals]
	<img width="1364" height="716" alt="echat convo" src="https://github.com/user-attachments/assets/c5483a3f-254e-4e1b-b580-0fd556c92f64" />
	
	![Wireshark frame detail]
	<img width="1364" height="721" alt="echat wshark" src="https://github.com/user-attachments/assets/da23cb7a-ed8e-4262-b2f8-355eab3b2ad0" />




## References
- Scapy documentation: https://scapy.readthedocs.io
- freeCodeCamp, "How to Use Scapy in Python for Networking": https://www.freecodecamp.org/news/how-to-use-scapy-python-networking/
- Ubuntu tutorials, "How to run an Ubuntu Desktop virtual machine using VirtualBox 7": https://ubuntu.com/tutorials/how-to-run-ubuntu-desktop-on-a-virtual-machine-using-virtualbox#1-overview
