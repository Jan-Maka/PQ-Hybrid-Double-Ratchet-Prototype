import socket
import sys
import threading

from src.triple_ratchet.protocol.packet import Packet
import src.triple_ratchet.protocol.client_packets as send
from . import client_handler as handler
from src.triple_ratchet.storage.ratchet_store import RatchetStore
from src.triple_ratchet.ratchet.dh_ratchet import send_dh_ratchet_step, receive_dh_ratchet_step
from src.triple_ratchet.ratchet.symmetric_ratchet import next_sending_key, next_receiving_key
from src.triple_ratchet.crypto.aead import encrypt, decrypt

HOST = '127.0.0.1'
PORT = 65432
BUFFSIZE = 4096
ADDR = (HOST, PORT)

server_socket = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
ratchet_store = RatchetStore()

def send_packet(packet):
    server_socket.sendto(packet.to_bytes(), ADDR)

def wait_for_response():
    data, _ = server_socket.recvfrom(BUFFSIZE)
    return Packet.from_bytes(data)

def handle_register():
    print("\n========== ENTER USERNAME TO REGISTER =========")
    username = input("> ")

    reg_packet = send.build_register_packet(username)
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

    if isinstance(result, dict):
        session_id = result["session_id"]
        chat_with = result["chat_with"]
        root_key = result["root_key"]
        ratchet_store.initialise_session(session_id = session_id, root_key = root_key, username = username, peer=chat_with)
        enter_chat_mode(username, chat_with, session_id)
    else:
        logged_in_menu(username)

def enter_chat_mode(username, recipient, session_id):
    receive_thread = threading.Thread(target=receive_message_loop, daemon=True)
    receive_thread.start()

    print(f"\n========== IN CHAT WITH {recipient} ==========")
    print("TYPE /exit TO EXIT")
    while True:
        msg = input("> ")
        if msg == "/exit":
            logged_in_menu(username)


        state = ratchet_store.get_state(session_id)
        send_dh_ratchet_step(state)
        message_key = next_sending_key(state)
        print("[SEND MK]: ", message_key)

        header = send.build_message_header(state, session_id)
        message = encrypt(message_key, msg,header)

        packet = send.build_message_packet(
            sender=username,
            recipient=recipient,
            header=header,
            message=message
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
    while True:
        data,_ = server_socket.recvfrom(BUFFSIZE)
        packet = Packet.from_bytes(data)
        result = handler.handle_packet(packet)
        if result is None:
            continue

        session_id = result["header"]["session_id"]
        header = result["header"]
        state = ratchet_store.get_state(session_id)
        receive_dh_ratchet_step(state, header["ratchet_pub"])
        message_key = next_receiving_key(state)
        print("[RECEIVE MK]: ", message_key)
        message = decrypt(message_key,result["message"]["nonce"],result["message"]["ciphertext"],header)

        print(f"\n[{result['sender']}] {message}")
        print("> ", end="", flush=True)

main_menu()