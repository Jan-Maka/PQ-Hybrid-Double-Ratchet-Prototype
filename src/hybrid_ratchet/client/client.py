import queue
import socket
import sys
import threading
import time

from prompt_toolkit import PromptSession
from prompt_toolkit.patch_stdout import patch_stdout

from src.hybrid_ratchet.protocol.packet import Packet
import src.hybrid_ratchet.client.client_packets as send
from . import client_handler as handler
from src.hybrid_ratchet.client.ratchet_store import RatchetStore
from src.hybrid_ratchet.client.reliable_transport import ReliableTransport
from ..ratchet import ratchet_engine
from src.hybrid_ratchet.crypto.dh import generate_dh_keypair
from src.hybrid_ratchet.crypto.pq_kem import generate_pq_keypair
from ..utils.protocol_trace import log_session_configuration

HOST = '127.0.0.1'
PORT = 65432
BUFFSIZE = 65535
ADDR = (HOST, PORT)

server_socket = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
server_socket.settimeout(0.5)

ratchet_store = RatchetStore()
reliable_transport = ReliableTransport(server_socket, ADDR)

prompt_session = PromptSession()
chat_display_ready = threading.Event()

receive_running = False
receive_thread = None
prekey_store = {}
response_queue = queue.Queue()

def send_packet(packet):
    '''Sends a packet to a server'''
    server_socket.sendto(packet.to_bytes(), ADDR)

def wait_for_response():
    '''Client expects a response from the server and waits for a response'''
    data, _ = server_socket.recvfrom(BUFFSIZE)
    return Packet.from_bytes(data)

def start_receive_thread(username):
    '''Starts the persistent background receive thread after login.'''
    global receive_running, receive_thread

    if receive_thread is not None and receive_thread.is_alive():
        return

    receive_running = True
    receive_thread = threading.Thread(
        target=receive_message_loop,
        args=(username,),
        daemon=True,
    )
    receive_thread.start()

def stop_receive_thread():
    '''Stops the persistent background receive thread.'''
    global receive_running, receive_thread

    receive_running = False
    if receive_thread is not None:
        receive_thread.join(timeout=1)
        receive_thread = None

def handle_register():
    '''
    Registers a new client with the server.

    The client generates its Diffie-Hellman and post-quantum pre-key pairs,
    sends the public key material to the server along with the chosen username,
    and waits for a successful registration response.
    '''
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
    '''
    Authenticates an existing client with the server.

    The client sends the supplied username to the server and waits for a
    login response. On successful authentication, the logged-in menu is
    displayed. Otherwise, the user is prompted to try again.
    '''
    print("\n========== ENTER USERNAME TO LOGIN =========")
    username = input("> ")

    login_packet = send.build_login_packet(username)
    send_packet(login_packet)
    response_data = wait_for_response()
    success = handler.handle_packet(response_data)

    if success:
        start_receive_thread(username)
        logged_in_menu(username)
    else:
        handle_login()

def handle_enter_chat(username):
    '''
    Enters a secure chat session with another user.

    The client requests a chat session from the server. If this is the first
    time communicating with the recipient, a new Ratchet session is
    initialised using the shared root key and exchanged pre-keys. Otherwise,
    the existing ratchet state is reused before entering the chat interface.
    '''
    print("\n========== ENTER USERNAME TO CHAT WITH =========")
    recipient = input("> ")

    chat_display_ready.clear()

    packet = send.build_enter_chat_packet(username, recipient)
    send_packet(packet)

    try:
        result = response_queue.get(timeout=5.0)
    except queue.Empty:
        print("Timed out waiting for session response")
        return

    if not isinstance(result, dict):
        logged_in_menu(username)
        return

    session_id = result["session_id"]
    chat_with = result["chat_with"]
    root_key = result["root_key"]

    pq_interval = 1
    if not ratchet_store.has_session(session_id):
        peer_prekeys = result["peer_prekeys"]
        ratchet_store.initialise_session(session_id = session_id, root_key = root_key, local_prekeys=prekey_store, peer_prekeys=peer_prekeys, pq_interval=pq_interval)
    log_session_configuration(session_id, pq_interval)

    enter_chat_mode(username, chat_with, session_id)

def enter_chat_mode(username, recipient, session_id):
    '''
    Starts the interactive secure chat interface.

    A background receive thread is created to process incoming messages and
    acknowledgement packets asynchronously while the main thread encrypts and
    transmits outgoing messages using the current Ratchet state. The
    chat session remains active until the user exits.
    '''
    print(f"\n========== IN CHAT WITH {recipient} ==========")
    print("TYPE /exit TO EXIT")

    chat_display_ready.set()

    with patch_stdout(raw=True):
        while True:
            msg = prompt_session.prompt(f"[{username}]> ")
            if msg == "/exit":
                leave_packet = send.build_leave_chat_packet(username,session_id)
                send_packet(leave_packet)
                break

            header, cipher_text = ratchet_engine.send_ratchet_step(
                ratchet_store,
                session_id,
                msg,
            )

            packet = send.build_message_packet(
                sender=username,
                recipient=recipient,
                header=header,
                message=cipher_text,
            )

            try:
                sent = reliable_transport.send_message_packet(packet, header)

                if not sent:
                    print("\nThe ratchet update could not be registered for transmission.")

            except RuntimeError as exc:
                print(f"\n{exc}")

    chat_display_ready.clear()
    logged_in_menu(username)


def logged_in_menu(username):
    '''
    Displays the main menu for an authenticated user.

    Allows the user to start a secure chat session with another user or exit
    back to the application's main menu.
    '''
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
    '''
    Displays the application's main menu and handles user navigation between
    registration, login, and program termination.
    '''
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
    '''
    Validates the header of an incoming ratchet update.

    Ensures that the received ratchet counter is consistent with the current
    ratchet state, preventing invalid, stale, or unexpected asymmetric
    ratchet transitions from being processed.
    '''

    is_ratchet_update = header.get("is_ratchet_update", False)
    remote_counter = header["ratchet_counter"]

    if is_ratchet_update and remote_counter < state.ratchet_counter:
        raise ValueError("Ratchet update does not contain a newer ratchet counter")

    if not is_ratchet_update and remote_counter > state.ratchet_counter:
        raise ValueError("New ratchet counter received without ratchet-update marker")

def handle_message_packet(local_username, result):
    '''
    Processes an incoming encrypted message packet.

    Duplicate asymmetric ratchet updates are acknowledged without being
    processed again. New ratchet updates are validated, applied to the local
    ratchet state, acknowledged, and the message is decrypted before being
    displayed to the user.
    '''
    header = result["header"]
    sender = result["sender"]
    session_id = header["session_id"]

    is_ratchet_update = header.get("is_ratchet_update", False)

    if is_ratchet_update and reliable_transport.was_update_processed(header):
        reliable_transport.send_ratchet_ack(sender=local_username, recipient=sender, header=header)
        return

    state = ratchet_store.get_state(session_id)
    if is_ratchet_update: validate_ratchet_update_header(state, header)

    plaintext = ratchet_engine.receive_ratchet_step(
        ratchet_store, header, result["message"]["ciphertext"], result["message"]["nonce"]
    )

    if is_ratchet_update:
        reliable_transport.mark_update_processed(header)
        reliable_transport.send_ratchet_ack(sender=local_username, recipient=sender, header=header)

    print(f"[{sender}] {plaintext}")

def receive_message_loop(local_username):
    '''
    Runs the client's background receive loop.

    Incoming UDP packets are continuously received and processed. Message
    packets are decrypted and handled by the ratchet protocol, while
    acknowledgement packets are forwarded to the reliable transport layer.
    '''
    while receive_running:
        try:
            data, _ = server_socket.recvfrom(BUFFSIZE)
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
                    chat_display_ready.wait()
                    handle_message_packet(local_username, result)
                case "session_ready":
                    response_queue.put(result)
                case _:
                    print("UNKNOWN HANDLER RESULT:", result["kind"])
        except Exception as e:
            print("\nRECEIVE ERROR:", type(e).__name__, str(e),)

if __name__ == "__main__":
    main_menu()