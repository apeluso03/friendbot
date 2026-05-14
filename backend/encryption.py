import base64
import os

from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from cryptography.hazmat.primitives.kdf.hkdf import HKDF

from config import cfg


def derive_user_key(master_key: bytes, user_id: str) -> bytes:
    """Derive a 32-byte AES key unique to this user using HKDF."""
    hkdf = HKDF(
        algorithm=hashes.SHA256(),
        length=32,
        salt=None,
        info=user_id.encode(),
    )
    return hkdf.derive(master_key)


def encrypt(plaintext: str, user_id: str) -> str:
    """
    Encrypt plaintext using AES-256-GCM with a random 12-byte nonce.
    Returns base64-encoded nonce + ciphertext (GCM tag included by the library).
    """
    key = derive_user_key(cfg.encryption_master_key, user_id)
    nonce = os.urandom(12)
    aesgcm = AESGCM(key)
    ciphertext = aesgcm.encrypt(nonce, plaintext.encode("utf-8"), None)
    return base64.b64encode(nonce + ciphertext).decode("ascii")


def decrypt(ciphertext_b64: str, user_id: str) -> str:
    """
    Decrypt a value produced by encrypt().
    Raises cryptography.exceptions.InvalidTag if data has been tampered with.
    """
    key = derive_user_key(cfg.encryption_master_key, user_id)
    data = base64.b64decode(ciphertext_b64)
    nonce = data[:12]
    ciphertext = data[12:]
    aesgcm = AESGCM(key)
    return aesgcm.decrypt(nonce, ciphertext, None).decode("utf-8")
