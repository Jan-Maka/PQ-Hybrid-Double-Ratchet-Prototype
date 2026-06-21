import socket
import sys
import threading

from src.triple_ratchet.protocol.packet import Packet
import src.triple_ratchet.client.client_packets as send
from . import client_handler as handler
from src.triple_ratchet.client.ratchet_store import RatchetStore
from ..ratchet import ratchet_engine
from src.triple_ratchet.crypto.dh import generate_dh_keypair
from src.triple_ratchet.crypto.pq_kem import generate_pq_keypair

HOST = '127.0.0.1'
PORT = 65432
BUFFSIZE = 4096
ADDR = (HOST, PORT)

server_socket = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
server_socket.settimeout(0.5)
ratchet_store = RatchetStore()
receive_running = False
prekey_store = {}

def send_packet(packet):
    server_socket.sendto(packet.to_bytes(), ADDR)

def wait_for_response():
    data, _ = server_socket.recvfrom(BUFFSIZE)
    return Packet.from_bytes(data)

def handle_register():
    global prekey_store
    print("\n========== ENTER USERNAME TO REGISTER =========")
    username = input("> ")

    dh_sk, dh_pk = generate_dh_keypair()
    pq_pk, pq_sk = generate_pq_keypair()
    prekey_store = {
        "dh_sk": dh_sk,
        "dh_pk": dh_pk,
        "pq_sk": pq_sk,
        "pq_pk": pq_pk,
    }

    reg_packet = send.build_register_packet(username, dh_pk, pq_pk)
    send_packet(reg_packet)

    response = wait_for_response()
    success = handler.handle_packet(response)
    if not success:
        handle_register()
    else:
        main_menu()


def handle_login():
    print("\n========== ENTER USERNAME TO LOGIN =========")
    username = input("> ")

    login_packet = send.build_login_packet(username)
    send_packet(login_packet)
    response_data = wait_for_response()
    success = handler.handle_packet(response_data)

    if success:
        logged_in_menu(username)
    else:
        handle_login()

def handle_enter_chat(username):
    print("\n========== ENTER USERNAME TO CHAT WITH =========")
    recipient = input("> ")
    packet = send.build_enter_chat_packet(username, recipient)
    send_packet(packet)

    response = wait_for_response()
    result = handler.handle_packet(response)

    if not isinstance(result, dict):
        logged_in_menu(username)
        return

    session_id = result["session_id"]
    chat_with = result["chat_with"]
    root_key = result["root_key"]

    if not ratchet_store.has_session(session_id):
        peer_prekeys = result["peer_prekeys"]
        ratchet_store.initialise_session(session_id = session_id, root_key = root_key, local_prekeys=prekey_store, peer_prekeys=peer_prekeys)

    enter_chat_mode(username, chat_with, session_id)

def enter_chat_mode(username, recipient, session_id):
    print(f"\n========== IN CHAT WITH {recipient} ==========")
    print("TYPE /exit TO EXIT")
    global receive_running
    receive_running = True
    receive_thread = threading.Thread(target=receive_message_loop, daemon=True)
    receive_thread.start()
    while True:
        msg = input("> ")
        if msg == "/exit":
            leave_packet = send.build_leave_chat_packet(username,session_id)
            send_packet(leave_packet)
            receive_running = False
            logged_in_menu(username)

        header, cipher_text = ratchet_engine.send_ratchet_step(ratchet_store, session_id, msg)

        packet = send.build_message_packet(
            sender=username,
            recipient=recipient,
            header=header,
            message=cipher_text
        )
        send_packet(packet)

def logged_in_menu(username):
    print(f"\n========== LOGGED IN AS {username} =========")
    print("ENTER CHAT: 1")
    print("EXIT: 2")
    choice = input("> ")
    match choice:
        case "1":
            handle_enter_chat(username)
        case "2":
            main_menu()
        case _:
            print("UNKNOWN COMMAND:", choice)

def main_menu():
    while True:
        print("\n========== MENU =========")
        print("REGISTER: 1")
        print("LOGIN: 2")
        print("EXIT: 3")
        choice = input("> ")
        match choice:
            case "1":
                handle_register()
            case "2":
                handle_login()
            case "3":
                sys.exit(0)
            case _:
                print("UNKNOWN COMMAND:", choice)

def receive_message_loop():
    while receive_running:
        try:
            data,_ = server_socket.recvfrom(BUFFSIZE)
        except socket.timeout:
            continue
        packet = Packet.from_bytes(data)
        result = handler.handle_packet(packet)

        plaintext = ratchet_engine.receive_ratchet_step(ratchet_store, result["header"], result["message"]["ciphertext"], result["message"]["nonce"])

        print(f"\n[{result['sender']}] {plaintext}")
        print("> ", end="", flush=True)

main_menu()