from src.triple_ratchet.protocol.packet import Packet

'''
Packet construction utilities used by the server.

This module provides helper functions for constructing the protocol packets
sent by the server. Each function creates and returns a specific packet type
used during client registration, authentication, session establishment,
message relaying, or error reporting.
'''

def build_error_packet(msg):
    return Packet(
        packet_type="ERROR",
        payload={
            "message": msg
        }
    )

def build_success_register_packet(username):
    return Packet(
        packet_type="REGISTER_SUCCESS",
        payload={
            "message": "REGISTRATION COMPLETE",
            "username": username,
        },
    )

def build_success_login_packet(username):
    return Packet(
        packet_type="LOGIN_SUCCESS",
        payload={
            "message": "LOGIN SUCCESS",
            "username": username,
        }
    )

def build_session_ready_packet(sender, recipient, session_id, root_key,new_session, peer_prekeys):
    return Packet(
        packet_type="SESSION_READY",
        sender="server",
        recipient=sender,
        payload={
            "chat_with": recipient,
            "new_session": new_session,
            "root_key": root_key,
            "peer_prekeys": peer_prekeys,
        },
        session_id = session_id,
    )

def build_relay_message_packet(sender, recipient, message, header):
    return Packet(
        packet_type="MESSAGE",
        sender=sender,
        recipient=recipient,
        payload={
            "message": message,
            "header": header
        },
    )