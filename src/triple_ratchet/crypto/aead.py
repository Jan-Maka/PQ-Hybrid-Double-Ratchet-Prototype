import os
import json
from cryptography.hazmat.primitives.ciphers.aead import AESGCM

def encrypt(message_key_hex, plaintext, header):
    key = bytes.fromhex(message_key_hex)
    nonce = os.urandom(12)
    aead = AESGCM(key)

    associated_data = json.dumps(
        header,
        sort_keys=True,
    ).encode()

    ciphertext = aead.encrypt(
        nonce,
        plaintext.encode(),
        associated_data
    )

    return {
        "nonce": nonce.hex(),
        "ciphertext": ciphertext.hex(),
    }

def decrypt(message_key_hex, nonce_hex, ciphertext_hex,header):
    key = bytes.fromhex(message_key_hex)
    nonce = bytes.fromhex(nonce_hex)
    ciphertext = bytes.fromhex(ciphertext_hex)
    aead = AESGCM(key)

    associated_data = json.dumps(
        header,
        sort_keys=True,
    ).encode()

    plaintext = aead.decrypt(
        nonce,
        ciphertext,
        associated_data
    )

    return plaintext.decode()
