import getpass
import hashlib
import secrets

ROUNDS = 600_000
password = getpass.getpass("Contraseña de acceso piloto (mínimo 14 caracteres): ")
confirm = getpass.getpass("Repite la contraseña: ")
if password != confirm:
    raise SystemExit("Las contraseñas no coinciden")
if len(password) < 14:
    raise SystemExit("Usa una contraseña de al menos 14 caracteres")
salt = secrets.token_bytes(16)
digest = hashlib.pbkdf2_hmac("sha256", password.encode(), salt, ROUNDS).hex()
print(f"pbkdf2_sha256${ROUNDS}${salt.hex()}${digest}")
