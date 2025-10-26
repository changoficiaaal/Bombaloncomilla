# scripts/simple_admin.py
import sqlite3
import hashlib
import secrets
from datetime import datetime

def create_admin_user():
    try:
        # Conectar a la base de datos
        conn = sqlite3.connect('bomba_loncomilla.db')
        cursor = conn.cursor()
        
        # Crear hash de contraseña simple (sin bcrypt)
        password = "admin123"
        salt = secrets.token_hex(16)
        password_hash = hashlib.sha256((password + salt).encode()).hexdigest() + ":" + salt
        
        # Verificar si ya existe el usuario
        cursor.execute("SELECT * FROM usuarios WHERE username = ?", ('admin',))
        if cursor.fetchone():
            print("⚠️  Usuario administrador ya existe")
            conn.close()
            return
            
        # Insertar usuario
        cursor.execute('''
            INSERT INTO usuarios (username, password_hash, is_admin) 
            VALUES (?, ?, ?)
        ''', ('admin', password_hash, 1))
        
        conn.commit()
        conn.close()
        
        print("✅ Usuario administrador creado con éxito!")
        print("Usuario: admin")
        print("Contraseña: admin123")
        print("⚠️  Cambia la contraseña inmediatamente después del primer inicio de sesión")
        
    except Exception as e:
        print(f"❌ Error al crear usuario: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    create_admin_user()