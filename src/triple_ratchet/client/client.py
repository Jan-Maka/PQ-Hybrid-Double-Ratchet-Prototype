import socket
import sys

from src.triple_ratchet.protocol.packet import Packet
import src.triple_ratchet.protocol.client_packets as send
from . import client_handler as handler

HOST = '127.0.0.1'
PORT = 65432
BUFFSIZE = 4096
ADDR = (HOST, PORT)

server_socket = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)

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
        enter_chat_mode(username, chat_with, session_id)
    else:
        logged_in_menu(username)

def enter_chat_mode(username, recipient, session_id):
    print(f"\n========== IN CHAT WITH {recipient} ==========")
    print("TYPE /exit TO EXIT")

    while True:
        msg = input("> ")
        if msg == "/exit":
            logged_in_menu(username)

        packet = send.build_message_packet(
            sender=username,
            recipient=recipient,
            session_id=session_id,
            message=msg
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

main_menu()