from sqlalchemy import create_engine, text
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker
from dotenv import load_dotenv
import os

load_dotenv()

# Usar SQLite en lugar de PostgreSQL/MySQL
DATABASE_URL = os.getenv("DATABASE_URL", "sqlite:///./bomba_loncomilla.db")

engine = create_engine(DATABASE_URL, connect_args={"check_same_thread": False})
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()

def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

def init_db():
    """Inicializar base de datos con índices y configuraciones"""
    Base.metadata.create_all(bind=engine)
    
    # Crear índices para mejor rendimiento
    with engine.connect() as conn:
        # Índices para tablas principales
        conn.execute(text("CREATE INDEX IF NOT EXISTS idx_noticia_fecha ON noticias(fecha);"))
        conn.execute(text("CREATE INDEX IF NOT EXISTS idx_bombero_orden ON bomberos(orden);"))
        conn.execute(text("CREATE INDEX IF NOT EXISTS idx_documento_fecha ON documentos(fecha);"))
        conn.execute(text("CREATE INDEX IF NOT EXISTS idx_usuario_username ON usuarios(username);"))
        conn.commit()