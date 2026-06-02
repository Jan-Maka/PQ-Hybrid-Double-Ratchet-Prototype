import src.triple_ratchet.protocol.server_packets as send

def send_packet(server_sock, packet, client_addr):
    server_sock.sendto(packet.to_bytes(), client_addr)

def send_error(server_sock,address, error):
    packet = send.build_error_packet(error)
    send_packet(server_sock,packet, address)

def handle_register(packet,address, server_sock, client_store):
    username = packet.payload["username"]
    success = client_store.add_client(username)

    if not success:
        send_error(server_sock,address, f"USER {username} ALREADY REGISTERED\n")
        return

    print(f"[USER REGISTERED] {username}\n")

    response = send.build_success_register_packet(username)
    send_packet(server_sock,response, address)

def handle_login(server_sock, client_addr, packet, client_store):
    username = packet.payload["username"]
    success = client_store.login_client(username, client_addr)
    if not success:
        send_error(server_sock, client_addr, f"USER {username} DOESN'T EXIST\n")
        return
    print(f"[USER LOGIN] {username}\n")

    response = send.build_success_login_packet(username)
    send_packet(server_sock,response, client_addr)

def handle_enter_chat(server_sock,packet, client_addr, client_store, session_store):
    sender = packet.sender
    recipient = packet.recipient
    if not client_store.client_exists(sender):
        send_error(server_sock, client_addr, f"USER {sender} DOESN'T EXIST\n")
        return

    if not client_store.is_online_client(sender):
        send_error(server_sock, client_addr, f"USER {sender} IS NOT ONLINE\n")
        return

    if not client_store.client_exists(recipient):
        send_error(server_sock, client_addr, f"USER {recipient} DOESN'T EXIST\n")
        return

    session_id, new_session = session_store.get_or_create_session(sender, recipient)
    root_key = session_store.get_session_key(session_id)

    if new_session:
        print(f"[NEW SESSION] {session_id}: {sender} <-> {recipient}\n")
    else:
        print(f"[EXISTING SESSION] {session_id}: {sender} <-> {recipient}\n")

    response = send.build_session_ready_packet(sender, recipient, session_id, root_key,new_session)
    send_packet(server_sock,response, client_addr)

def handle_message(server_sock, packet, client_addr, client_store, session_store):
    sender = packet.sender
    recipient = packet.recipient
    session_id = packet.payload["header"]["session_id"]
    message = packet.payload["message"]
    header = packet.payload["header"]
    if not session_store.session_exists(session_id):
        send_error(server_sock, client_addr, f"SESSION {session_id} DOESN'T EXIST\n")
        return

    session = session_store.get_session(session_id)

    if sender not in session["users"]:
        send_error(server_sock, client_addr, f"USER {sender} IS NOT PART OF THIS SESSION\n")
        return

    if recipient not in session["users"]:
        send_error(server_sock, client_addr, f"USER {recipient} IS NOT PART OF THIS SESSION\n")
        return

    if not client_store.is_online_client(sender):
        send_error(server_sock, client_addr, f"USER {sender} IS NOT ONLINE\n")
        return

    recipient_address = client_store.get_address(recipient)

    relay_packet = send.build_relay_message_packet(sender, recipient, message, header)
    send_packet(server_sock ,relay_packet, recipient_address)

    print(f"[MESSAGE] {sender} <-> {recipient}: {session_id}: {message}\n")

