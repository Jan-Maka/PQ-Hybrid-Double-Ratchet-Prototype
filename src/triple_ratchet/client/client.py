import socket
import sys
import threading

from src.triple_ratchet.protocol.packet import Packet
import src.triple_ratchet.client.client_packets as send
from . import client_handler as handler
from src.triple_ratchet.client.ratchet_store import RatchetStore
from src.triple_ratchet.client.reliable_transport import ReliableTransport
from ..ratchet import ratchet_engine
from src.triple_ratchet.crypto.dh import generate_dh_keypair
from src.triple_ratchet.crypto.pq_kem import generate_pq_keypair

HOST = '127.0.0.1'
PORT = 65432
BUFFSIZE = 65535
ADDR = (HOST, PORT)

server_socket = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
server_socket.settimeout(0.5)

ratchet_store = RatchetStore()
reliable_transport = ReliableTransport(server_socket, ADDR)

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

    reg_packet = send.build_register_packet(username, dh_pk, pq_pk)
    send_packet(reg_packet)

    response = wait_for_response()
    success = handler.handle_packet(response)
    if not success:
        handle_register()
    else:
        prekey_store = {
            "dh_sk": dh_sk,
            "dh_pk": dh_pk,
            "pq_sk": pq_sk,
            "pq_pk": pq_pk,
        }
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
    receive_thread = threading.Thread(target=receive_message_loop, args=(username,), daemon=True)
    receive_thread.start()
    while True:
        msg = input(f"[{username}]> ")
        if msg == "/exit":
            leave_packet = send.build_leave_chat_packet(username,session_id)
            send_packet(leave_packet)
            receive_running = False
            logged_in_menu(username)
            return

        header, cipher_text = ratchet_engine.send_ratchet_step(ratchet_store, session_id, msg)

        packet = send.build_message_packet(
            sender=username,
            recipient=recipient,
            header=header,
            message=cipher_text
        )
        try:
            reliable_transport.send_message_packet(packet, header)
        except TimeoutError as e:
            print(f"\nSEND FAILED: {e}")
            print(f"[{username}]> ", end="", flush=True)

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

def validate_ratchet_update_header(state, header):
    is_ratchet_update = header.get("is_ratchet_update", False)
    remote_counter = header["ratchet_counter"]

    if is_ratchet_update and remote_counter < state.ratchet_counter:
        raise ValueError("Ratchet update does not contain a newer ratchet counter")

    if not is_ratchet_update and remote_counter > state.ratchet_counter:
        raise ValueError("New ratchet counter received without ratchet-update marker")

def handle_message_packet(local_username, result):
    header = result["header"]
    sender = result["sender"]
    session_id = header["session_id"]

    is_ratchet_update = header.get("is_ratchet_update", False)

    if is_ratchet_update and reliable_transport.was_update_processed(header):
        reliable_transport.send_ratchet_ack(sender=local_username, recipient=sender, header=header)
        return

    state = ratchet_store.get_state(session_id)
    validate_ratchet_update_header(state, header)

    plaintext = ratchet_engine.receive_ratchet_step(
        ratchet_store, header, result["message"]["ciphertext"], result["message"]["nonce"]
    )

    if is_ratchet_update:
        reliable_transport.mark_update_processed(header)
        reliable_transport.send_ratchet_ack(sender=local_username, recipient=sender, header=header)

    print(f"\n[{sender}] {plaintext}")
    print(f"[{local_username}]> ", end="", flush=True)

def receive_message_loop(local_username):
    while receive_running:
        try:
            data,_ = server_socket.recvfrom(BUFFSIZE)
        except socket.timeout:
            continue
        except OSError:
            break
        try:
            packet = Packet.from_bytes(data)
            result = handler.handle_packet(packet)

            if not isinstance(result, dict):
                continue

            match result["kind"]:
                case "ratchet_ack":
                    reliable_transport.handle_ack(result["payload"])
                case "message":
                    handle_message_packet(local_username, result)
                case _:
                    print("UNKNOWN HANDLER RESULT:", result["kind"])
        except Exception as e:
            print("\nRECEIVE ERROR:", type(e).__name__, str(e),)
            print(f"[{local_username}]> ", end="", flush=True)

main_menu()