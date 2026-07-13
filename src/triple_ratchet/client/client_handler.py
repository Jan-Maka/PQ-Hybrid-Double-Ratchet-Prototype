def handle_packet(packet):
    type = packet.packet_type
    match type:
        case "REGISTER_SUCCESS":
            print(packet.payload["message"])
            return True
        case "LOGIN_SUCCESS":
            print(packet.payload["message"])
            return True
        case "SESSION_READY":
            print("SESSION READY!")
            return {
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