import hmac
import hashlib

def hkdf_expand(key, info):
    '''
    Derives a new cryptographic key using an HMAC-based key derivation
    function.

    The input key is used as the HMAC key, whilst the supplied context
    information distinguishes different derived keys. This allows multiple
    independent keys to be generated from the same secret without key reuse.

    :param key: Hexadecimal encoded input key.
    :param info: Context-specific label or input used to derive a unique key.
    :return: The 256-bit key encoded as a hexadecimal string.
    '''

    # Convert the input key into bytes before performing key derivation.
    key = bytes.fromhex(key)
    return hmac.new(key, info, hashlib.sha256).digest().hex()

def derive_message_key(chain_key):
    '''
    Derives the next message key from the current chain key.

    A unique message key is generated for each message, providing forward
    secrecy within the sending or receiving chain.
    '''
    return hkdf_expand(chain_key, b"message-key")

def advance_chain_key(chain_key):
    '''
    Advances the symmetric ratchet by deriving the next chain key.

    Each advancement produces a fresh chain key, ensuring that future
    message keys cannot be derived from previous chain keys.
    '''
    return hkdf_expand(chain_key, b"next-chain-key")

def root_ratchet_step(root_key, dh_secret, pq_secret=None):
    '''
    Performs a root ratchet update.

    The root key is updated using newly established shared secret material.
    The Diffie-Hellman shared secret may also be included. The updated
    root key is then used to derive a fresh chain key.
    '''

    # Initialise the key derivation material within the DH shared secret.
    material = bytes.fromhex(dh_secret)

    # Incorporate the post-quantum shared secret when available.
    if pq_secret is not None:
        material += bytes.fromhex(pq_secret)

    # Derive the next root key and chain key from the combined shared secret.
    new_root_key = hkdf_expand(root_key, material+b"root-key")
    new_chain_key = hkdf_expand(root_key, material+b"chain-key")
    return new_root_key, new_chain_key