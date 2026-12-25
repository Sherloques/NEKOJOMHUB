"""
NekojomHuB - encrypted vault.

Accounts (including .ROBLOSECURITY cookies and saved passwords) are stored
only on the user's PC, encrypted at rest. Two modes mirror the original
hub:

  * machine mode  -> a random Fernet key kept in KEY_FILE (tied to this PC)
  * password mode -> a key derived from the user's own master password

When the `cryptography` package is unavailable we fall back to a base64 +
XOR obfuscation and clearly warn that it is NOT secure. Install
`cryptography` for real encryption.
"""
import base64
import hashlib
import os

from neko.config import KEY_FILE, log

try:
    from cryptography.fernet import Fernet
    from cryptography.hazmat.primitives import hashes
    from cryptography.hazmat.primitives.kdf.pbkdf2 import PBKDF2HMAC
    HAS_CRYPTO = True
except Exception:  # pragma: no cover - environment without the package
    HAS_CRYPTO = False


class Vault:
    def __init__(self, key_file: str = KEY_FILE):
        self.key_file = key_file

    # -- key handling -----------------------------------------------------
    def _machine_key(self) -> bytes:
        if os.path.exists(self.key_file):
            with open(self.key_file, "rb") as fh:
                return fh.read()
        key = Fernet.generate_key() if HAS_CRYPTO else base64.b64encode(os.urandom(32))
        with open(self.key_file, "wb") as fh:
            fh.write(key)
        return key

    def _password_key(self, password: str) -> bytes:
        if HAS_CRYPTO:
            kdf = PBKDF2HMAC(algorithm=hashes.SHA256(), length=32,
                             salt=b"NekojomHuB_static_salt", iterations=200_000)
            return base64.b64encode(kdf.derive(password.encode()))
        # Insecure fallback: sha256 -> base64
        digest = hashlib.sha256(password.encode()).digest()
        return base64.b64encode(digest)

    def _fernet(self, password=None):
        key = self._password_key(password) if password else self._machine_key()
        return Fernet(key) if HAS_CRYPTO else None

    # -- api --------------------------------------------------------------
    def encrypt(self, data: str, password: str = None) -> bytes:
        raw = data.encode("utf-8")
        if HAS_CRYPTO:
            return self._fernet(password).encrypt(raw)
        # Fallback obfuscation (clearly not secure).
        log("WARNING: cryptography not installed - using insecure obfuscation!")
        key = (self._password_key(password) if password else self._machine_key())
        k = key
        out = bytearray(raw)
        for i in range(len(out)):
            out[i] ^= k[i % len(k)]
        return base64.b64encode(bytes(out))

    def decrypt(self, blob: bytes, password: str = None) -> str:
        if HAS_CRYPTO:
            return self._fernet(password).decrypt(blob).decode("utf-8")
        log("WARNING: cryptography not installed - using insecure de-obfuscation!")
        key = (self._password_key(password) if password else self._machine_key())
        decoded = base64.b64decode(blob)
        out = bytearray(decoded)
        for i in range(len(out)):
            out[i] ^= key[i % len(key)]
        return bytes(out).decode("utf-8", errors="replace")


if __name__ == "__main__":
    v = Vault()
    secret = '{"username":"demo","cookie":".ROBLOSECURITY=abc"}'
    blob = v.encrypt(secret)
    print("encrypted bytes:", len(blob))
    print("roundtrip ok:", v.decrypt(blob) == secret)
