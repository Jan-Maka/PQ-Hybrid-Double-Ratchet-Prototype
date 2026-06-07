import oqs

KYBER = "ML-KEM-512"

def generate_pq_keypair():
    kem = oqs.KeyEncapsulation(KYBER)
    public_key = kem.generate_keypair()
    secret_key = kem.export_secret_key()
    return public_key.hex(), secret_key.hex()

def encapsulate(public_key_hex):
    public_key = bytes.fromhex(public_key_hex)
    kem = oqs.KeyEncapsulation(KYBER)
    ciphertext , shared_secret = kem.encap_secret(public_key)
    return ciphertext.hex(), shared_secret.hex()

def decapsulate(ciphertext_hex, shared_key_hex):
    ciphertext = bytes.fromhex(ciphertext_hex)
    secret_key = bytes.fromhex(shared_key_hex)
    kem = oqs.KeyEncapsulation(KYBER, secret_key)
    shared_secret = kem.decap_secret(ciphertext)
    return shared_secret.hex()