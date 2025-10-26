from passlib.pwd import genword
from passlib.context import CryptContext

# Genera una contraseña hasheada
pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")

# Contraseña que quieres usar
contrasena = "Chang941@"
hashed = pwd_context.hash(contrasena)

print(f"Contraseña original: {contrasena}")
print(f"Contraseña hasheada: {hashed}")

# Ahora puedes usar esta contraseña hasheada en tu base de datos