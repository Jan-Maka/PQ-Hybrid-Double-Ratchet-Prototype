def handle_packet(packet):
    '''
    Processes packets received from the server.

    Interprets each packet according to its type and returns the corresponding
    result for use by the client. Authentication responses, chat session
    information, encrypted messages, and ratchet acknowledgements are handled
    by their respective packet handlers.
    '''
    match packet.packet_type:
        case "REGISTER_SUCCESS":
            print(packet.payload["message"])
            return True
        case "LOGIN_SUCCESS":
            print(packet.payload["message"])
            return True
        case "SESSION_READY":
            print("SESSION READY!")
            return {
                "kind": "session_ready",
                "session_id": packet.session_id,
                "chat_with": packet.payload["chat_with"],
                "root_key": packet.payload["root_key"],
                "peer_prekeys": packet.payload["peer_prekeys"],
            }
        case "RATCHET_ACK":
            return {
                "kind": "ratchet_ack",
                "payload": packet.payload,
            }
        case "MESSAGE":
            sender = packet.sender
            message = packet.payload["message"]
            header = packet.payload["header"]
            return {
                "kind": "message",
                "sender": sender,
                "message": message,
                "header": header,
            }
        case "ERROR":
            print(packet.payload["message"])
            return False
        case _:
            print("UNKNOWN PACKET: ", packet.packet_type)
            return False