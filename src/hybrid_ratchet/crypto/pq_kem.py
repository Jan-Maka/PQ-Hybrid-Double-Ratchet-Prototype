import oqs

KYBER = "ML-KEM-512"

def generate_pq_keypair():
    '''
    Generates a new ML-KEM (Kyber) public and secret key pair.

    The generated key pair is used during the post-quantum component of the
    hybrid ratchet protocol.
    '''
    kem = oqs.KeyEncapsulation(KYBER)
    public_key = kem.generate_keypair()
    secret_key = kem.export_secret_key()
    return public_key.hex(), secret_key.hex()

def encapsulate(public_key_hex):
    '''
    Encapsulates a shared secret using an ML-KEM public key.

    A fresh shared secret is generated together with a ciphertext. The
    ciphertext is transmitted to the recipient, who can recover the same
    shared secret using the corresponding secret key.
    '''
    public_key = bytes.fromhex(public_key_hex)
    kem = oqs.KeyEncapsulation(KYBER)
    ciphertext , shared_secret = kem.encap_secret(public_key)
    return ciphertext.hex(), shared_secret.hex()

def decapsulate(ciphertext_hex, secret_key_hex):
    '''
     Recovers an encapsulated shared secret using an ML-KEM secret key.

    The received ciphertext is decapsulated with the local secret key to
    reproduce the shared secret originally generated during encapsulation.
    '''
    ciphertext = bytes.fromhex(ciphertext_hex)
    secret_key = bytes.fromhex(secret_key_hex)
    kem = oqs.KeyEncapsulation(KYBER, secret_key)
    shared_secret = kem.decap_secret(ciphertext)
    return shared_secret.hex()