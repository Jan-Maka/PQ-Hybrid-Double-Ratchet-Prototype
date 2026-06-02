from src.triple_ratchet.protocol.packet import Packet


def build_message_packet(sender, recipient, header, message):
    return Packet(
        packet_type="MESSAGE",
        sender=sender,
        recipient=recipient,
        payload={
            "message": message,
            "header": header
        },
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

def build_message_header(state,session_id):
    return {
        "session_id": session_id,
        "ratchet_pub": state.pk_r,
        "ratchet_counter": state.ratchet_counter,
        "pq_epoch": state.pq_epoch,
        "pq_ctr": None,
        "msg_num": state.n_send
    }
