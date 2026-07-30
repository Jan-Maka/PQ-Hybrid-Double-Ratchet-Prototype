import src.triple_ratchet.server.server_packets as send
from src.triple_ratchet.utils.protocol_trace import truncate


def send_packet(server_sock, packet, client_addr):
    '''Serialises and transmits a packet to the specified client.'''
    server_sock.sendto(packet.to_bytes(), client_addr)

def send_error(server_sock,address, error):
    '''Constructs and sends an error packet to the specified client.'''
    packet = send.build_error_packet(error)
    send_packet(server_sock,packet, address)

def handle_register(packet,address, server_sock, client_store):
    '''
    Processes a client registration request.

    Registers the client using the supplied username and public prekeys.
    If registration succeeds, a success response is returned; Otherwise,
    an error packet is sent indicating that the username is already registered.
    '''

    username = packet.payload["username"]
    dh_prekey = packet.payload["dh_prekey"]
    pq_prekey = packet.payload["pq_prekey"]
    success = client_store.add_client(username, dh_prekey, pq_prekey)

    if not success:
        send_error(server_sock,address, f"USER {username} ALREADY REGISTERED\n")
        return

    print(f"[USER REGISTERED] {username}")
    print(f"[{username} DH_PREKEY] {truncate(dh_prekey)}")
    print(f"[{username} PQ_PREKEY] {truncate(pq_prekey)}\n")

    response = send.build_success_register_packet(username)
    send_packet(server_sock,response, address)

def handle_login(server_sock, client_addr, packet, client_store):
    '''
    Processes a client login request.

    Marks the client as online by associating its current network address
    with the registered account. If the client does not exist, an error
    packet is returned; otherwise a successful login response is sent.
    '''
    username = packet.payload["username"]
    success = client_store.login_client(username, client_addr)
    if not success:
        send_error(server_sock, client_addr, f"USER {username} DOESN'T EXIST\n")
        return
    print(f"[USER LOGIN] {username}\n")

    response = send.build_success_login_packet(username)
    send_packet(server_sock,response, client_addr)

def handle_enter_chat(server_sock,packet, client_addr, client_store, session_store):
    '''
    Processes a request to enter a communication session.

    Creates a new session or retrieves an existing one, associates the
    session with the requesting client, returns the information required
    to establish the secure session, and delivers any pending acknowledgements
    or queued messages.
    '''

    sender = packet.sender
    recipient = packet.recipient

    if not client_store.client_exists(sender):
        send_error(server_sock, client_addr, f"USER {sender} DOESN'T EXIST\n")
        return

    if not client_store.client_exists(recipient):
        send_error(server_sock, client_addr, f"USER {recipient} DOESN'T EXIST\n")
        return


    session_id, new_session = session_store.get_or_create_session(sender, recipient)
    root_key = session_store.get_session_key(session_id)
    client_store.set_active_session(sender, session_id)
    peer_keys = client_store.get_client_prekeys(recipient)

    if new_session:
        print(f"[NEW SESSION] {session_id}: {sender} <-> {recipient}\n")
    else:
        print(f"[ENTER SESSION] {sender} joined session {session_id}\n")

    response = send.build_session_ready_packet(
        sender,
        recipient,
        session_id,
        root_key,
        new_session,
        peer_keys
    )
    send_packet(server_sock,response, client_addr)

    # Deliver any acknowledgement that could not previously be sent because the client was offline.
    pending_ack = session_store.get_pending_ack(session_id, sender)
    if pending_ack is not None:
        send_packet(server_sock, pending_ack, client_addr)
        print(f"[PENDING ACK] {pending_ack.sender} <-> {pending_ack.recipient} {session_id}: PENDING_ACK\n")

    session_store.clear_pending_ack(session_id, sender)

    # Deliver messages queued while the client was offline.
    pending = session_store.get_pending_messages(session_id, sender)
    for pending_packet in pending:
        send_packet(server_sock,pending_packet, client_addr)
        print(f"[PENDING MESSAGE] {pending_packet.sender} <-> {pending_packet.recipient} {session_id}: {pending_packet.payload['message']}\n")

    session_store.clear_pending_messages(session_id,sender)

def handle_leave_chat(packet, client_store):
    '''
    Processes a request to leave an active communication session.

    Clears the clients active session association whilst leaving the session
    itself available for future communication.
    '''
    username = packet.sender
    session_id = packet.payload["session_id"]

    client_store.clear_active_session(username)

    print(f"[LEAVE SESSION] {username} left session {session_id}\n")

def handle_ratchet_ack(server_sock, client_addr ,packet, client_store, session_store):
    '''
    Processes a ratchet acknowledgement request.

    Forwards the acknowledgement to the intended recipient when they are
    online. If the recipient is offline, the acknowledgement is stored for
    delivery when they next enter the session.
    '''
    session_id = packet.payload["session_id"]
    session = session_store.get_session(session_id)

    if session is None:
        send_error(server_sock, client_addr, f"SESSION {session_id} DOESN'T EXIST\n")
        return

    if packet.recipient not in session.users:
        send_error(server_sock, client_addr, f"USER {packet.recipient} IS NOT PART OF THIS SESSION\n")
        return

    recipient_online = client_store.is_online_client(packet.recipient)
    recipient_in_session = client_store.get_active_session(packet.recipient)

    if recipient_online and recipient_in_session:
        recipient_addr = client_store.get_address(packet.recipient)
        send_packet(server_sock, packet, recipient_addr)
        print(f"[RATCHET_ACK] {packet.sender} <-> {packet.recipient}: {session_id}\n")
        return

    # Store the acknowledgement for delivery when the recipient reconnects.

    session_store.add_pending_ack(session_id, packet.recipient, packet)
    print(f"[ACK_STORED] {packet.sender} <-> {packet.recipient}: {session_id}: ACK PACKET\n")

def handle_message(server_sock, packet, client_addr, client_store, session_store):
    '''
    Processes an encrypted message received from a client.

    Validates the communication session and participants before relaying the
    message to the intended recipient. If the recipient is offline or not
    currently participating in the session, the message is queued for
    delivery when they re-enter the session.
    '''
    sender = packet.sender
    recipient = packet.recipient
    session_id = packet.payload["header"]["session_id"]
    message = packet.payload["message"]
    header = packet.payload["header"]
    if not session_store.session_exists(session_id):
        send_error(server_sock, client_addr, f"SESSION {session_id} DOESN'T EXIST\n")
        return

    session = session_store.get_session(session_id)

    if sender not in session.users:
        send_error(server_sock, client_addr, f"USER {sender} IS NOT PART OF THIS SESSION\n")
        return

    if recipient not in session.users:
        send_error(server_sock, client_addr, f"USER {recipient} IS NOT PART OF THIS SESSION\n")
        return

    # Queue the message as the client is either offline or in a different session.
    if not client_store.is_online_client(recipient) or client_store.get_active_session(recipient) != session_id:
        message_id = (sender, header["ratchet_counter"], header["msg_num"])
        relay_packet = send.build_relay_message_packet(sender, recipient, message, header)
        stored = session_store.add_pending_message(session_id, recipient, message_id, relay_packet)
        if stored: print(f"[MESSAGE STORED] {sender} <-> {recipient}: {session_id}: {message}\n")
        return

    recipient_address = client_store.get_address(recipient)

    relay_packet = send.build_relay_message_packet(sender, recipient, message, header)
    send_packet(server_sock ,relay_packet, recipient_address)

    print(f"[MESSAGE] {sender} <-> {recipient}: {session_id}: {message}\n")

