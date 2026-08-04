from src.hybrid_ratchet.protocol.packet import Packet

'''
Helper functions for constructing protocol packets exchanged between the
client and server.

This module provides factory functions for creating packets used during
client registration, authentication, session management, secure message
transmission, and acknowledgement of asymmetric ratchet updates.
'''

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

def build_register_packet(username, dh_pk, pq_pk):
    return Packet(
        packet_type="REGISTER",
        payload={
            "username": username,
            "dh_prekey": dh_pk,
            "pq_prekey": pq_pk
        },
    )

def build_login_packet(username):
    return Packet(
        packet_type="LOGIN",
        payload={
            "username": username
        },
    )

def build_leave_chat_packet(username,session_id):
    return Packet(
        packet_type="LEAVE_CHAT",
        sender=username,
        recipient=None,
        payload={
            "session_id": session_id
        },
    )

def build_message_header(state,session_id, pq_ct, is_ratchet_update):
    return {
        "session_id": session_id,
        "ratchet_pub": state.pk_r,
        "pq_pub": state.pq_pk,
        "ratchet_counter": state.ratchet_counter,
        "pq_epoch": state.pq_epoch,
        "pq_ct": pq_ct,
        "msg_num": state.n_send+1,
        "is_ratchet_update": is_ratchet_update
    }

def build_ratchet_ack_payload(header):
    return {
        "session_id": header["session_id"],
        "ratchet_counter": header["ratchet_counter"],
        "ratchet_pub": header["ratchet_pub"],
        "pq_pub": header["pq_pub"],
        "msg_num": header["msg_num"]
    }

def build_ratchet_ack_packet(sender, recipient, header):
    '''
    Constructs a ratchet acknowledgement packet.

    The acknowledgement identifies a successfully processed asymmetric
    ratchet update, allowing the sender to stop retransmitting the
    corresponding transition packet.
    '''
    return Packet(
        packet_type="RATCHET_ACK",
        sender=sender,
        recipient=recipient,
        payload=build_ratchet_ack_payload(header)
    )

def ratchet_update_id(data):
    return (
        data["session_id"],
        data["ratchet_counter"],
        data["ratchet_pub"],
        data["pq_pub"],
        data["msg_num"]
    )