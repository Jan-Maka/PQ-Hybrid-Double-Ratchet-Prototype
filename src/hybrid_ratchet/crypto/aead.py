import os
import json
from cryptography.hazmat.primitives.ciphers.aead import AESGCM

def encrypt(message_key_hex, plaintext, header):
    '''
    Encrypts plaintext message using AES-GCM.

    The message key is supplied as a hexadecimal string and converted into
    bytes before encryption. The message header is serialised and used as associated
    data, meaning that it remains unencrypted but is authenticated alongside the
    ciphertext. Any modification to the header will therefore cause decryption to fail.
    '''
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
    '''
    Decrypts an AES-GCM encrypted message.

    The message key, nonce, and ciphertext are provided as hexadecimal strings
    and converted to bytes before decryption. The same header used during
    encryption must also be supplied as associated data. If either the
    ciphertext or header has been modified, authentication will fail and the
    message will not decrypt.
    '''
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
