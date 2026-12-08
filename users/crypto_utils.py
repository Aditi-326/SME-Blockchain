"""AES-256-GCM encryption + SHA-256 hashing helpers for medical images."""
import hashlib
import os

from cryptography.hazmat.primitives.ciphers.aead import AESGCM


def encrypt_bytes(data: bytes):
    """Encrypt with a fresh random AES-256 key. Returns (key_hex, nonce + ciphertext)."""
    key = AESGCM.generate_key(bit_length=256)
    nonce = os.urandom(12)
    ciphertext = AESGCM(key).encrypt(nonce, data, None)
    return key.hex(), nonce + ciphertext


def decrypt_bytes(key_hex: str, blob: bytes) -> bytes:
    """Raises cryptography.exceptions.InvalidTag if the blob was modified."""
    nonce, ciphertext = blob[:12], blob[12:]
    return AESGCM(bytes.fromhex(key_hex)).decrypt(nonce, ciphertext, None)


def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()
