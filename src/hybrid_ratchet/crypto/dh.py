from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric import x25519


def generate_dh_keypair():
    '''
    Generates a new X25519 Diffie-Hellman key pair.

    A fresh X25519 private is generated and the corresponding public key
    is derived. Both keys are returned as hexadecimal strings to simplify
    serialisation and transmission within the protocol.
    '''
    private_key = x25519.X25519PrivateKey.generate()
    public_key = private_key.public_key()
    return private_key_to_hex(private_key), public_key_to_hex(public_key)

def private_key_to_hex(private_key):
    '''Converts private key bytes into hexadecimal string.'''
    return private_key.private_bytes(
        encoding=serialization.Encoding.Raw,
        format=serialization.PrivateFormat.Raw,
        encryption_algorithm=serialization.NoEncryption()
    ).hex()

def public_key_to_hex(public_key):
    '''Converts public key bytes into hexadecimal string.'''
    return public_key.public_bytes(
        encoding=serialization.Encoding.Raw,
        format=serialization.PublicFormat.Raw
    ).hex()

def load_private_key(private_hex):
    '''Reconstructs an X25519 private key from its hexadecimal string.'''
    return x25519.X25519PrivateKey.from_private_bytes(bytes.fromhex(private_hex))

def load_public_key(public_hex):
    '''Reconstructs an X25519 public key from its hexadecimal string.'''
    return x25519.X25519PublicKey.from_public_bytes(bytes.fromhex(public_hex))

def dh_shared_secret(private_hex, public_hex):
    '''
    Computes an XX25519 Diffie-Hellman shared secret.

    The local private key and the remote public key are reconstructed from
    their hexadecimal representations before performing the Diffie-Hellman
    key exchange. The resulting shared secret is returned as a hexadecimal
    string for use in subsequent key derivation.
    '''

    # Reconstruct the local and remote X25519 objects.
    private_key = load_private_key(private_hex)
    public_key = load_public_key(public_hex)

    return private_key.exchange(public_key).hex()