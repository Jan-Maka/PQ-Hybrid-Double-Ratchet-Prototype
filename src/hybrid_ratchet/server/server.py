import socket
import threading

from src.hybrid_ratchet.protocol.packet import Packet
from src.hybrid_ratchet.server.client_store import ClientStore
from src.hybrid_ratchet.server.session_store import SessionStore
from . import server_handler as handler

HOST = '127.0.0.1'
PORT = 65432
BUFFSIZE = 65535
ADDR = (HOST, PORT)

server_sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
server_sock.bind(ADDR)

client_store = ClientStore()
session_store = SessionStore()

def handle_packet(data, client_addr):
    '''
    Processes an incoming packet received by the server.

    The packet is deserialised and dispatched to the appropriate handler
    based on the packet type.
    '''
    packet = Packet.from_bytes(data)
    match packet.packet_type:
        case "REGISTER":
            handler.handle_register(packet, client_addr,server_sock,client_store)
        case "LOGIN":
            handler.handle_login(server_sock,client_addr, packet, client_store)
        case "ENTER_CHAT":
            handler.handle_enter_chat(server_sock,packet,client_addr,client_store, session_store)
        case "MESSAGE":
            handler.handle_message(server_sock,packet, client_addr,client_store, session_store)
        case "RATCHET_ACK":
            handler.handle_ratchet_ack(server_sock, client_addr,packet, client_store, session_store)
        case "LEAVE_CHAT":
            handler.handle_leave_chat(packet,client_store)
        case _:
            print("Unknown packet type:", packet.type)

def main():
    print("SERVER STARTED")
    while True:
        data, client_addr = server_sock.recvfrom(BUFFSIZE)
        # Handle each received packet un a separate thread to allow the server
        # to continue processing incoming request concurrently.
        threading.Thread(target=handle_packet, args=(data, client_addr), daemon=True).start()

if __name__ == "__main__":
    main()