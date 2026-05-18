from src.triple_ratchet.protocol.packet import Packet


def build_message_packet(sender, recipient, session_id, message):
    return Packet(
        packet_type="MESSAGE",
        sender=sender,
        recipient=recipient,
        payload={
            "message": message,
        },
        session_id=session_id,
    )

def build_enter_chat_packet(sender, recipient):
    return Packet(
        packet_type="ENTER_CHAT",
        sender=sender,
        recipient=recipient,
    )

def build_register_packet(username):
    return Packet(
        packet_type="REGISTER",
        payload={
            "username": username
        },
    )

def build_login_packet(username):
    return Packet(
        packet_type="LOGIN",
        payload={
            "username": username
        },
    )