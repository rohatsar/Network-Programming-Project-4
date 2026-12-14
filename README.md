Project 4A – Reliable Chat Application over Raw IPv4

The project implements a client-server chat application operating over raw IPv4 sockets (custom IP protocol: 253) without utilizing TCP or UDP, but having a custom reliable transport layer.

Files:
- raw_read.py: Sends/receives raw IPv4 packets. Includes FaultInjector that drops/corrupts packets during testing process.
- secure_trans.py: Reliable transport layer (ReliableTransport). Implements handling of the packet header, packet checksum, packet sequence/ACK number, timeout, and retransmission of lost packets.
- state_error_controller.py: Application layer protocol (HELLO, CHAT, BYE, ERROR) in JSON format. Keeps track of session states (INIT, ACTIVE, CLOSED), and returns ERROR on invalid messages without crash.

- server.py: Server program (SERVER_ID = 2003, CLIENT_ID = 1903).
- client.py: Client program (CLIENT_ID = 1903, SERVER_ID = 2003).
- test.py: Test file which tests all layers simultaneously.

Requirements:
- Python 3.12.6 (without any third party library)
- Administrative rights: For raw socket programming, it is required to run the terminal as Administrator in Windows and sudo in Linux/ macOS.

Steps for Execution:

1. Client-Server Chat
Start two different administrator terminals.

Terminal 1 (Server): 
python server.py

Terminal 2 (Client):
python client.py

- The client sends the HELLO command automatically upon initialization. Chat begins once the server responds with the HELLO command.
- Input your message and click Enter to send it.
- Input /bye to terminate the session.

2. Automated End-to-End Tests
For the execution of normal flow, JSON check, DATA drop, ACK drop, checksum corruption, BYE close, and retry limit tests:
python test.py

Wireshark Capturing
To view the traffic from the local machine (127.0.0.1) in Wireshark, choose the loopback interface (Adapter for capturing loopback traffic on Windows, or lo for Linux/ Mac) and apply this filter:
ip.proto == 253
