from sqlalchemy import Column, Integer, String, Text, DateTime, ForeignKey, Boolean, Index
from sqlalchemy.orm import relationship
from datetime import datetime
from database import Base

class Noticia(Base):
    __tablename__ = "noticias"
    id = Column(Integer, primary_key=True, index=True)
    titulo = Column(String(100), nullable=False)
    descripcion_breve = Column(Text, nullable=False)
    descripcion_completa = Column(Text, nullable=False)
    fecha = Column(DateTime, default=datetime.utcnow, index=True)
    imagenes_urls = Column(Text)  # Para almacenar múltiples URLs de imágenes
    created_at = Column(DateTime, default=datetime.utcnow)
    cantidad_imagenes = Column(Integer, default=0)
    
    # Índice para mejor rendimiento de búsquedas
    __table_args__ = (
        Index('idx_noticia_fecha', 'fecha'),
    )

class Bombero(Base):
    __tablename__ = "bomberos"
    id = Column(Integer, primary_key=True, index=True)
    nombre = Column(String(50), nullable=False)
    apellido = Column(String(50), nullable=False)
    cargo = Column(String(50), nullable=False)
    foto_url = Column(String(200))  # URL de la imagen del bombero
    orden = Column(Integer, default=0, index=True)
    
    # Índice para mejor rendimiento de búsquedas
    __table_args__ = (
        Index('idx_bombero_orden', 'orden'),
    )

class Documento(Base):
    __tablename__ = "documentos"
    id = Column(Integer, primary_key=True, index=True)
    titulo = Column(String(100), nullable=False)
    descripcion = Column(Text, nullable=False)
    fecha = Column(DateTime, default=datetime.utcnow, index=True)
    archivo_pdf = Column(String(200))  # Ruta del PDF
    
    # Índice para mejor rendimiento de búsquedas
    __table_args__ = (
        Index('idx_documento_fecha', 'fecha'),
    )

class Usuario(Base):
    __tablename__ = "usuarios"
    id = Column(Integer, primary_key=True, index=True)
    username = Column(String(50), unique=True, index=True)
    password_hash = Column(String(100))
    is_admin = Column(Boolean, default=False)
    created_at = Column(DateTime, default=datetime.utcnow)
    
    # Índice para mejor rendimiento de búsquedas
    __table_args__ = (
        Index('idx_usuario_username', 'username'),
    )

class RFID(Base):
    __tablename__ = "rfid"
    id = Column(Integer, primary_key=True, index=True)
    codigo = Column(String(50), unique=True)
    nombre = Column(String(100))
    activo = Column(Boolean, default=True)

class Comentario(Base):
    __tablename__ = "comentarios"
    id = Column(Integer, primary_key=True, index=True)
    noticia_id = Column(Integer, ForeignKey("noticias.id"), index=True)
    autor = Column(String(100), nullable=False)
    contenido = Column(Text, nullable=False)
    fecha = Column(DateTime, default=datetime.utcnow, index=True)
    aprobado = Column(Boolean, default=False)
    
    # Índice para mejor rendimiento de búsquedas
    __table_args__ = (
        Index('idx_comentario_noticia', 'noticia_id'),
        Index('idx_comentario_fecha', 'fecha'),
    )

class Visitas(Base):
    __tablename__ = "visitas"
    id = Column(Integer, primary_key=True, index=True)
    pagina = Column(String(100), nullable=False)
    ip = Column(String(50))
    fecha = Column(DateTime, default=datetime.utcnow, index=True)
    user_agent = Column(Text)