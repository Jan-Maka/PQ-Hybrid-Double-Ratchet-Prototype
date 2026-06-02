from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric import x25519


def generate_dh_keypair():
    private_key = x25519.X25519PrivateKey.generate()
    public_key = private_key.public_key()
    return private_key_to_hex(private_key), public_key_to_hex(public_key)

def private_key_to_hex(private_key):
    return private_key.private_bytes(
        encoding=serialization.Encoding.Raw,
        format=serialization.PrivateFormat.Raw,
        encryption_algorithm=serialization.NoEncryption()
    ).hex()

def public_key_to_hex(public_key):
    return public_key.public_bytes(
        encoding=serialization.Encoding.Raw,
        format=serialization.PublicFormat.Raw
    ).hex()

def load_private_key(private_hex):
    return x25519.X25519PrivateKey.from_private_bytes(bytes.fromhex(private_hex))

def load_public_key(public_hex):
    return x25519.X25519PublicKey.from_public_bytes(bytes.fromhex(public_hex))

def dh_shared_secret(private_hex, public_hex):
    private_key = load_private_key(private_hex)
    public_key = load_public_key(public_hex)
    return private_key.exchange(public_key).hex()