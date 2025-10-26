# main.py - Versión corregida
from fastapi import FastAPI, Request, Depends, HTTPException, status, Form, Cookie, Query, UploadFile, File
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from fastapi.middleware.cors import CORSMiddleware
from fastapi.middleware.gzip import GZipMiddleware
from fastapi.security import OAuth2PasswordBearer
from typing import Optional, List
from pydantic import BaseModel
from datetime import datetime, timedelta
from jose import JWTError, jwt
import hashlib
import secrets
import logging
import os
import uuid
import json
import time
from contextlib import contextmanager

# Configuración de logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Configuración de FastAPI
app = FastAPI(
    title="Bomba Loncomilla",
    description="Sitio web de la Primera Compañía de Bomberos de San Javier de Loncomilla",
    version="1.0.0"
)

# Cargar variables de entorno
from dotenv import load_dotenv
load_dotenv()

# Importaciones necesarias
from database import SessionLocal, engine, Base, get_db
from models import Noticia, Bombero, Documento, Usuario, RFID, Comentario, Visitas
from sqlalchemy.orm import Session
from starlette.responses import RedirectResponse, FileResponse

# Middleware de compresión GZIP
app.add_middleware(GZipMiddleware, minimum_size=1000)

# Configuración
app.mount("/static", StaticFiles(directory="static"), name="static")
app.mount("/uploads", StaticFiles(directory="uploads"), name="uploads")
templates = Jinja2Templates(directory="templates")

# CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Crear tablas
Base.metadata.create_all(bind=engine)

# Autenticación
SECRET_KEY = os.getenv("SECRET_KEY", "mi_secreto_muy_seguro_para_desarrollo")
ALGORITHM = os.getenv("ALGORITHM", "HS256")
ACCESS_TOKEN_EXPIRE_MINUTES = int(os.getenv("ACCESS_TOKEN_EXPIRE_MINUTES", 30))

# OAuth2
oauth2_scheme = OAuth2PasswordBearer(tokenUrl="token")

# Contexto de hashing
def get_password_hash(password: str) -> str:
    """Generar hash de contraseña simple"""
    salt = secrets.token_hex(16)
    return hashlib.sha256((password + salt).encode()).hexdigest() + ":" + salt

def verify_password(plain_password: str, hashed_password: str) -> bool:
    """Verificar contraseña simple"""
    try:
        password_hash, salt = hashed_password.split(":")
        return password_hash == hashlib.sha256((plain_password + salt).encode()).hexdigest()
    except:
        return False

def create_access_token( dict, expires_delta: Optional[timedelta] = None):
    """Crear token JWT"""
    to_encode = data.copy()
    if expires_delta:
        expire = datetime.utcnow() + expires_delta
    else:
        expire = datetime.utcnow() + timedelta(minutes=30)
    
    to_encode.update({"exp": expire})
    encoded_jwt = jwt.encode(to_encode, SECRET_KEY, algorithm=ALGORITHM)
    return encoded_jwt

def decode_token(token: str) -> Optional[dict]:
    """Decodificar token JWT"""
    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        return payload
    except JWTError:
        return None

def authenticate_user(username: str, password: str, db):
    """Autenticar usuario"""
    user = db.query(Usuario).filter(Usuario.username == username).first()
    if not user:
        return None
    if not verify_password(password, user.password_hash):
        return None
    return user

# Middleware de logging
@app.middleware("http")
async def log_requests(request: Request, call_next):
    start_time = time.time()
    response = await call_next(request)
    process_time = time.time() - start_time
    logger.info(f"{request.method} {request.url.path} - {response.status_code} - {process_time:.2f}s")
    return response

# Middleware de seguridad
@app.middleware("http")
async def security_middleware(request: Request, call_next):
    # Prevenir XSS en parámetros
    for key, value in request.query_params.items():
        if '<' in value or '>' in value:
            raise HTTPException(status_code=400, detail="Parámetros inválidos")
    
    response = await call_next(request)
    # Headers de seguridad
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["X-Frame-Options"] = "DENY"
    response.headers["X-XSS-Protection"] = "1; mode=block"
    return response

# Funciones auxiliares para manejo de visitas
def registrar_visita(pagina: str, request: Request, db):
    """Registrar visita en base de datos"""
    try:
        visita = Visitas(
            pagina=pagina,
            ip=request.client.host if request.client else "unknown",
            user_agent=str(request.headers.get("user-agent", ""))[:500]
        )
        db.add(visita)
        db.commit()
    except Exception as e:
        logger.error(f"Error al registrar visita: {e}")

# Rutas públicas
@app.get("/")
async def root(request: Request, db: Session = Depends(get_db)):
    try:
        # Registrar visita
        registrar_visita("/", request, db)
        
        noticias = db.query(Noticia).order_by(Noticia.fecha.desc()).limit(3).all()
        return templates.TemplateResponse("index.html", {"request": request, "noticias": noticias})
    except Exception as e:
        logger.error(f"Error en root: {e}")
        raise HTTPException(status_code=500, detail="Error interno del servidor")

@app.get("/nosotros")
async def nosotros(request: Request, db: Session = Depends(get_db)):
    try:
        registrar_visita("/nosotros", request, db)
        return templates.TemplateResponse("nosotros.html", {"request": request})
    except Exception as e:
        logger.error(f"Error en nosotros: {e}")
        raise HTTPException(status_code=500, detail="Error interno del servidor")

@app.get("/noticias")
async def noticias(request: Request, db: Session = Depends(get_db)):
    try:
        registrar_visita("/noticias", request, db)
        noticias = db.query(Noticia).order_by(Noticia.fecha.desc()).all()
        return templates.TemplateResponse("noticias.html", {"request": request, "noticias": noticias})
    except Exception as e:
        logger.error(f"Error en noticias: {e}")
        raise HTTPException(status_code=500, detail="Error interno del servidor")

@app.get("/noticia/{id}")
async def noticia_detalle(request: Request, id: int, db: Session = Depends(get_db)):
    try:
        registrar_visita(f"/noticia/{id}", request, db)
        noticia = db.query(Noticia).filter(Noticia.id == id).first()
        if not noticia:
            raise HTTPException(status_code=404, detail="Noticia no encontrada")
        return templates.TemplateResponse("noticia_detalle.html", {"request": request, "noticia": noticia})
    except Exception as e:
        logger.error(f"Error en noticia_detalle: {e}")
        raise HTTPException(status_code=500, detail="Error interno del servidor")

@app.get("/bomberos")
async def bomberos(request: Request, db: Session = Depends(get_db)):
    try:
        registrar_visita("/bomberos", request, db)
        bomberos = db.query(Bombero).order_by(Bombero.orden).all()
        return templates.TemplateResponse("bomberos.html", {"request": request, "bomberos": bomberos})
    except Exception as e:
        logger.error(f"Error en bomberos: {e}")
        raise HTTPException(status_code=500, detail="Error interno del servidor")

@app.get("/ordendeldia")
async def ordendeldia(request: Request, db: Session = Depends(get_db)):
    try:
        registrar_visita("/ordendeldia", request, db)
        documentos = db.query(Documento).order_by(Documento.fecha.desc()).all()
        return templates.TemplateResponse("ordendeldia.html", {"request": request, "documentos": documentos})
    except Exception as e:
        logger.error(f"Error en ordendeldia: {e}")
        raise HTTPException(status_code=500, detail="Error interno del servidor")

@app.get("/contacto")
async def contacto(request: Request, db: Session = Depends(get_db)):
    try:
        registrar_visita("/contacto", request, db)
        return templates.TemplateResponse("contacto.html", {"request": request})
    except Exception as e:
        logger.error(f"Error en contacto: {e}")
        raise HTTPException(status_code=500, detail="Error interno del servidor")

@app.get("/login")
async def login(request: Request):
    return templates.TemplateResponse("login.html", {"request": request})

# Rutas de autenticación
@app.post("/token")
async def login_for_access_token(
    username: str = Form(...), 
    password: str = Form(...), 
    db: Session = Depends(get_db)
):
    try:
        user = authenticate_user(username, password, db)
        if not user:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Credenciales incorrectas",
                headers={"WWW-Authenticate": "Bearer"},
            )
        access_token_expires = timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES)
        access_token = create_access_token(
            data={"sub": user.username}, expires_delta=access_token_expires
        )
        
        # Redirigir al dashboard con token en la cookie
        response = RedirectResponse(url="/dashboard", status_code=303)
        response.set_cookie(
            key="access_token",
            value=access_token,
            httponly=True,
            secure=False,
            samesite="lax",
            max_age=ACCESS_TOKEN_EXPIRE_MINUTES * 60
        )
        return response
    except Exception as e:
        logger.error(f"Error en login_for_access_token: {e}")
        raise HTTPException(status_code=500, detail="Error interno del servidor")

@app.get("/dashboard")
async def dashboard(request: Request, db: Session = Depends(get_db)):
    try:
        # Obtener token de la cookie
        token = request.cookies.get("access_token")
        
        if not token:
            # Si no hay token, redirigir al login
            return RedirectResponse(url="/login", status_code=303)
        
        payload = decode_token(token)
        if payload is None:
            # Token inválido, redirigir al login
            response = RedirectResponse(url="/login", status_code=303)
            response.delete_cookie("access_token")
            return response
        
        username = payload.get("sub")
        if username is None:
            # Usuario inválido, redirigir al login
            response = RedirectResponse(url="/login", status_code=303)
            response.delete_cookie("access_token")
            return response
            
        user = db.query(Usuario).filter(Usuario.username == username).first()
        if not user or not user.is_admin:
            # No es admin, redirigir al login
            response = RedirectResponse(url="/login", status_code=303)
            response.delete_cookie("access_token")
            return response
            
        return templates.TemplateResponse("dashboard.html", {"request": request, "user": user})
        
    except JWTError:
        # Error en token, redirigir al login
        response = RedirectResponse(url="/login", status_code=303)
        response.delete_cookie("access_token")
        return response

# Rutas de dashboard
@app.get("/dashboard/noticias")
async def dashboard_noticias(request: Request, db: Session = Depends(get_db)):
    try:
        noticias = db.query(Noticia).order_by(Noticia.fecha.desc()).all()
        return templates.TemplateResponse("dashboard/noticias.html", {"request": request, "noticias": noticias})
    except Exception as e:
        logger.error(f"Error en dashboard_noticias: {e}")
        raise HTTPException(status_code=500, detail="Error interno del servidor")

@app.get("/dashboard/noticias/create")
async def dashboard_noticias_create(request: Request, db: Session = Depends(get_db)):
    return templates.TemplateResponse("dashboard/noticias_create.html", {"request": request})

@app.post("/dashboard/noticias/create")
async def dashboard_noticias_create_post(
    titulo: str = Form(...),
    descripcion_breve: str = Form(...),
    descripcion_completa: str = Form(...),
    fecha: str = Form(...),
    # Para manejar múltiples archivos de imagen
    imagenes: List[UploadFile] = File([]),
    db: Session = Depends(get_db)
):
    try:
        # Validar que no haya más de 10 imágenes
        if len(imagenes) > 10:
            raise HTTPException(status_code=400, detail="Máximo 10 imágenes permitidas")
        
        # Procesar imágenes
        imagenes_urls = []
        for i, imagen in enumerate(imagenes):
            if imagen and imagen.filename:
                # Validar tipo de archivo
                if not imagen.content_type or not imagen.content_type.startswith('image/'):
                    raise HTTPException(status_code=400, detail="Solo se permiten archivos de imagen")
                
                # Generar nombre único para la imagen
                file_extension = os.path.splitext(imagen.filename)[1]
                unique_filename = f"{uuid.uuid4()}{file_extension}"
                file_location = f"uploads/noticias/{unique_filename}"
                
                # Crear directorio si no existe
                os.makedirs(os.path.dirname(file_location), exist_ok=True)
                
                # Guardar archivo
                with open(file_location, "wb+") as file_object:
                    file_object.write(imagen.file.read())
                
                imagenes_urls.append(file_location)
        
        # Convertir lista a JSON para almacenar en base de datos
        imagenes_json = json.dumps(imagenes_urls)
        
        noticia = Noticia(
            titulo=titulo,
            descripcion_breve=descripcion_breve,
            descripcion_completa=descripcion_completa,
            fecha=datetime.fromisoformat(fecha),
            imagenes_urls=imagenes_json,
            cantidad_imagenes=len(imagenes_urls)  # Asignar cantidad de imágenes
        )
        db.add(noticia)
        db.commit()
        db.refresh(noticia)
        return RedirectResponse(url="/dashboard/noticias", status_code=303)
    except Exception as e:
        logger.error(f"Error en dashboard_noticias_create_post: {e}")
        raise HTTPException(status_code=500, detail="Error interno del servidor")

@app.get("/dashboard/noticias/edit/{id}")
async def dashboard_noticias_edit(request: Request, id: int, db: Session = Depends(get_db)):
    try:
        noticia = db.query(Noticia).filter(Noticia.id == id).first()
        if not noticia:
            raise HTTPException(status_code=404, detail="Noticia no encontrada")
        return templates.TemplateResponse("dashboard/noticias_edit.html", {"request": request, "noticia": noticia})
    except Exception as e:
        logger.error(f"Error en dashboard_noticias_edit: {e}")
        raise HTTPException(status_code=500, detail="Error interno del servidor")

@app.post("/dashboard/noticias/edit/{id}")
async def dashboard_noticias_edit_post(
    id: int,
    titulo: str = Form(...),
    descripcion_breve: str = Form(...),
    descripcion_completa: str = Form(...),
    fecha: str = Form(...),
    # Para manejar múltiples archivos de imagen
    imagenes: List[UploadFile] = File([]),
    db: Session = Depends(get_db)
):
    try:
        # Buscar noticia existente
        noticia = db.query(Noticia).filter(Noticia.id == id).first()
        if not noticia:
            raise HTTPException(status_code=404, detail="Noticia no encontrada")
        
        # Validar que no haya más de 10 imágenes
        if len(imagenes) > 10:
            raise HTTPException(status_code=400, detail="Máximo 10 imágenes permitidas")
        
        # Procesar nuevas imágenes
        imagenes_urls = []
        for i, imagen in enumerate(imagenes):
            if imagen and imagen.filename:
                # Validar tipo de archivo
                if not imagen.content_type or not imagen.content_type.startswith('image/'):
                    raise HTTPException(status_code=400, detail="Solo se permiten archivos de imagen")
                
                # Generar nombre único para la imagen
                file_extension = os.path.splitext(imagen.filename)[1]
                unique_filename = f"{uuid.uuid4()}{file_extension}"
                file_location = f"uploads/noticias/{unique_filename}"
                
                # Crear directorio si no existe
                os.makedirs(os.path.dirname(file_location), exist_ok=True)
                
                # Guardar archivo
                with open(file_location, "wb+") as file_object:
                    file_object.write(imagen.file.read())
                
                imagenes_urls.append(file_location)
        
        # Si hay nuevas imágenes, combinar con las existentes
        if imagenes_urls:
            # Combinar con las imágenes existentes
            if noticia.imagenes_urls and noticia.imagenes_urls != "[]":
                try:
                    imagenes_existentes = json.loads(noticia.imagenes_urls)
                    imagenes_urls = imagenes_existentes + imagenes_urls
                except:
                    pass
            imagenes_json = json.dumps(imagenes_urls)
        else:
            # Mantener las imágenes existentes
            imagenes_json = noticia.imagenes_urls
        
        # Actualizar los datos de la noticia
        noticia.titulo = titulo
        noticia.descripcion_breve = descripcion_breve
        noticia.descripcion_completa = descripcion_completa
        noticia.fecha = datetime.fromisoformat(fecha)
        noticia.imagenes_urls = imagenes_json
        
        db.commit()
        db.refresh(noticia)
        return RedirectResponse(url="/dashboard/noticias", status_code=303)
    except Exception as e:
        logger.error(f"Error en dashboard_noticias_edit_post: {e}")
        raise HTTPException(status_code=500, detail="Error interno del servidor")

@app.post("/dashboard/noticias/delete/{id}")
async def dashboard_noticias_delete(request: Request, id: int, db: Session = Depends(get_db)):
    try:
        noticia = db.query(Noticia).filter(Noticia.id == id).first()
        if not noticia:
            raise HTTPException(status_code=404, detail="Noticia no encontrada")
        
        # Eliminar archivos de imagen si existen
        if noticia.imagenes_urls and noticia.imagenes_urls != "[]":
            try:
                imagenes = json.loads(noticia.imagenes_urls)
                for imagen_path in imagenes:
                    if os.path.exists(imagen_path):
                        os.remove(imagen_path)
            except:
                pass  # Ignorar errores al eliminar archivos
        
        db.delete(noticia)
        db.commit()
        return RedirectResponse(url="/dashboard/noticias", status_code=303)
    except Exception as e:
        logger.error(f"Error en dashboard_noticias_delete: {e}")
        raise HTTPException(status_code=500, detail="Error interno del servidor")

@app.get("/dashboard/bomberos")
async def dashboard_bomberos(request: Request, db: Session = Depends(get_db)):
    try:
        bomberos = db.query(Bombero).order_by(Bombero.orden).all()
        return templates.TemplateResponse("dashboard/bomberos.html", {"request": request, "bomberos": bomberos})
    except Exception as e:
        logger.error(f"Error en dashboard_bomberos: {e}")
        raise HTTPException(status_code=500, detail="Error interno del servidor")

@app.get("/dashboard/bomberos/create")
async def dashboard_bomberos_create(request: Request, db: Session = Depends(get_db)):
    return templates.TemplateResponse("dashboard/bomberos_create.html", {"request": request})

@app.post("/dashboard/bomberos/create")
async def dashboard_bomberos_create_post(
    nombre: str = Form(...),
    apellido: str = Form(...),
    cargo: str = Form(...),
    orden: int = Form(...),
    foto_url: UploadFile = File(None),  # Archivo de imagen
    db: Session = Depends(get_db)
):
    try:
        # Manejar la subida de archivo
        foto_url_path = None
        if foto_url and foto_url.filename:
            # Validar tipo de archivo
            if not foto_url.content_type or not foto_url.content_type.startswith('image/'):
                raise HTTPException(status_code=400, detail="Solo se permiten archivos de imagen")
            
            # Generar nombre único para la imagen
            file_extension = os.path.splitext(foto_url.filename)[1]
            unique_filename = f"{uuid.uuid4()}{file_extension}"
            file_location = f"uploads/bomberos/{unique_filename}"
            
            # Crear directorio si no existe
            os.makedirs(os.path.dirname(file_location), exist_ok=True)
            
            # Guardar archivo
            with open(file_location, "wb+") as file_object:
                file_object.write(foto_url.file.read())
            
            foto_url_path = file_location
        
        bombero = Bombero(
            nombre=nombre,
            apellido=apellido,
            cargo=cargo,
            orden=orden,
            foto_url=foto_url_path
        )
        db.add(bombero)
        db.commit()
        db.refresh(bombero)
        return RedirectResponse(url="/dashboard/bomberos", status_code=303)
    except Exception as e:
        logger.error(f"Error en dashboard_bomberos_create_post: {e}")
        raise HTTPException(status_code=500, detail="Error interno del servidor")

@app.get("/dashboard/bomberos/edit/{id}")
async def dashboard_bomberos_edit(request: Request, id: int, db: Session = Depends(get_db)):
    try:
        bombero = db.query(Bombero).filter(Bombero.id == id).first()
        if not bombero:
            raise HTTPException(status_code=404, detail="Bombero no encontrado")
        return templates.TemplateResponse("dashboard/bomberos_edit.html", {"request": request, "bombero": bombero})
    except Exception as e:
        logger.error(f"Error en dashboard_bomberos_edit: {e}")
        raise HTTPException(status_code=500, detail="Error interno del servidor")

@app.post("/dashboard/bomberos/edit/{id}")
async def dashboard_bomberos_edit_post(
    id: int,
    nombre: str = Form(...),
    apellido: str = Form(...),
    cargo: str = Form(...),
    orden: int = Form(...),
    foto_url: UploadFile = File(None),  # Archivo de imagen
    db: Session = Depends(get_db)
):
    try:
        # Buscar bombero existente
        bombero = db.query(Bombero).filter(Bombero.id == id).first()
        if not bombero:
            raise HTTPException(status_code=404, detail="Bombero no encontrado")
        
        # Manejar la subida de archivo
        foto_url_path = bombero.foto_url  # Mantener la imagen existente por defecto
        if foto_url and foto_url.filename:
            # Validar tipo de archivo
            if not foto_url.content_type or not foto_url.content_type.startswith('image/'):
                raise HTTPException(status_code=400, detail="Solo se permiten archivos de imagen")
            
            # Eliminar imagen antigua si existe
            if bombero.foto_url and os.path.exists(bombero.foto_url):
                os.remove(bombero.foto_url)
            
            # Generar nombre único para la nueva imagen
            file_extension = os.path.splitext(foto_url.filename)[1]
            unique_filename = f"{uuid.uuid4()}{file_extension}"
            file_location = f"uploads/bomberos/{unique_filename}"
            
            # Crear directorio si no existe
            os.makedirs(os.path.dirname(file_location), exist_ok=True)
            
            # Guardar archivo
            with open(file_location, "wb+") as file_object:
                file_object.write(foto_url.file.read())
            
            foto_url_path = file_location
        
        # Actualizar los datos del bombero
        bombero.nombre = nombre
        bombero.apellido = apellido
        bombero.cargo = cargo
        bombero.orden = orden
        bombero.foto_url = foto_url_path
        
        db.commit()
        db.refresh(bombero)
        return RedirectResponse(url="/dashboard/bomberos", status_code=303)
    except Exception as e:
        logger.error(f"Error en dashboard_bomberos_edit_post: {e}")
        raise HTTPException(status_code=500, detail="Error interno del servidor")

@app.post("/dashboard/bomberos/delete/{id}")
async def dashboard_bomberos_delete(request: Request, id: int, db: Session = Depends(get_db)):
    try:
        bombero = db.query(Bombero).filter(Bombero.id == id).first()
        if not bombero:
            raise HTTPException(status_code=404, detail="Bombero no encontrado")
        
        # Eliminar archivo de imagen si existe
        if bombero.foto_url and os.path.exists(bombero.foto_url):
            os.remove(bombero.foto_url)
        
        db.delete(bombero)
        db.commit()
        return RedirectResponse(url="/dashboard/bomberos", status_code=303)
    except Exception as e:
        logger.error(f"Error en dashboard_bomberos_delete: {e}")
        raise HTTPException(status_code=500, detail="Error interno del servidor")

@app.get("/dashboard/documentos")
async def dashboard_documentos(request: Request, db: Session = Depends(get_db)):
    try:
        documentos = db.query(Documento).order_by(Documento.fecha.desc()).all()
        return templates.TemplateResponse("dashboard/documentos.html", {"request": request, "documentos": documentos})
    except Exception as e:
        logger.error(f"Error en dashboard_documentos: {e}")
        raise HTTPException(status_code=500, detail="Error interno del servidor")

@app.get("/dashboard/documentos/create")
async def dashboard_documentos_create(request: Request, db: Session = Depends(get_db)):
    return templates.TemplateResponse("dashboard/documentos_create.html", {"request": request})

@app.post("/dashboard/documentos/create")
async def dashboard_documentos_create_post(
    titulo: str = Form(...),
    descripcion: str = Form(...),
    fecha: str = Form(...),
    archivo_pdf: UploadFile = File(None),  # Archivo PDF
    db: Session = Depends(get_db)
):
    try:
        # Manejar la subida de archivo PDF
        archivo_pdf_path = None
        if archivo_pdf and archivo_pdf.filename:
            # Validar tipo de archivo
            if archivo_pdf.content_type != 'application/pdf':
                raise HTTPException(status_code=400, detail="Solo se permiten archivos PDF")
            
            # Generar nombre único para el PDF
            file_extension = os.path.splitext(archivo_pdf.filename)[1]
            unique_filename = f"{uuid.uuid4()}{file_extension}"
            file_location = f"uploads/documentos/{unique_filename}"
            
            # Crear directorio si no existe
            os.makedirs(os.path.dirname(file_location), exist_ok=True)
            
            # Guardar archivo
            with open(file_location, "wb+") as file_object:
                file_object.write(archivo_pdf.file.read())
            
            archivo_pdf_path = file_location
        
        documento = Documento(
            titulo=titulo,
            descripcion=descripcion,
            fecha=datetime.fromisoformat(fecha),
            archivo_pdf=archivo_pdf_path
        )
        db.add(documento)
        db.commit()
        db.refresh(documento)
        return RedirectResponse(url="/dashboard/documentos", status_code=303)
    except Exception as e:
        logger.error(f"Error en dashboard_documentos_create_post: {e}")
        raise HTTPException(status_code=500, detail="Error interno del servidor")

@app.get("/dashboard/documentos/edit/{id}")
async def dashboard_documentos_edit(request: Request, id: int, db: Session = Depends(get_db)):
    try:
        documento = db.query(Documento).filter(Documento.id == id).first()
        if not documento:
            raise HTTPException(status_code=404, detail="Documento no encontrado")
        return templates.TemplateResponse("dashboard/documentos_edit.html", {"request": request, "documento": documento})
    except Exception as e:
        logger.error(f"Error en dashboard_documentos_edit: {e}")
        raise HTTPException(status_code=500, detail="Error interno del servidor")

@app.post("/dashboard/documentos/edit/{id}")
async def dashboard_documentos_edit_post(
    id: int,
    titulo: str = Form(...),
    descripcion: str = Form(...),
    fecha: str = Form(...),
    archivo_pdf: UploadFile = File(None),  # Archivo PDF
    db: Session = Depends(get_db)
):
    try:
        # Buscar documento existente
        documento = db.query(Documento).filter(Documento.id == id).first()
        if not documento:
            raise HTTPException(status_code=404, detail="Documento no encontrado")
        
        # Manejar la subida de archivo PDF
        archivo_pdf_path = documento.archivo_pdf  # Mantener el PDF existente por defecto
        if archivo_pdf and archivo_pdf.filename:
            # Validar tipo de archivo
            if archivo_pdf.content_type != 'application/pdf':
                raise HTTPException(status_code=400, detail="Solo se permiten archivos PDF")
            
            # Eliminar PDF antiguo si existe
            if documento.archivo_pdf and os.path.exists(documento.archivo_pdf):
                os.remove(documento.archivo_pdf)
            
            # Generar nombre único para el nuevo PDF
            file_extension = os.path.splitext(archivo_pdf.filename)[1]
            unique_filename = f"{uuid.uuid4()}{file_extension}"
            file_location = f"uploads/documentos/{unique_filename}"
            
            # Crear directorio si no existe
            os.makedirs(os.path.dirname(file_location), exist_ok=True)
            
            # Guardar archivo
            with open(file_location, "wb+") as file_object:
                file_object.write(archivo_pdf.file.read())
            
            archivo_pdf_path = file_location
        
        # Actualizar los datos del documento
        documento.titulo = titulo
        documento.descripcion = descripcion
        documento.fecha = datetime.fromisoformat(fecha)
        documento.archivo_pdf = archivo_pdf_path
        
        db.commit()
        db.refresh(documento)
        return RedirectResponse(url="/dashboard/documentos", status_code=303)
    except Exception as e:
        logger.error(f"Error en dashboard_documentos_edit_post: {e}")
        raise HTTPException(status_code=500, detail="Error interno del servidor")

@app.post("/dashboard/documentos/delete/{id}")
async def dashboard_documentos_delete(request: Request, id: int, db: Session = Depends(get_db)):
    try:
        documento = db.query(Documento).filter(Documento.id == id).first()
        if not documento:
            raise HTTPException(status_code=404, detail="Documento no encontrado")
        
        # Eliminar archivo PDF si existe
        if documento.archivo_pdf and os.path.exists(documento.archivo_pdf):
            os.remove(documento.archivo_pdf)
        
        db.delete(documento)
        db.commit()
        return RedirectResponse(url="/dashboard/documentos", status_code=303)
    except Exception as e:
        logger.error(f"Error en dashboard_documentos_delete: {e}")
        raise HTTPException(status_code=500, detail="Error interno del servidor")

# Rutas para ver PDFs directamente
@app.get("/documentos/{id}/pdf")
async def descargar_pdf(id: int, db: Session = Depends(get_db)):
    try:
        documento = db.query(Documento).filter(Documento.id == id).first()
        if not documento or not documento.archivo_pdf:
            raise HTTPException(status_code=404, detail="PDF no encontrado")
        
        if not os.path.exists(documento.archivo_pdf):
            raise HTTPException(status_code=404, detail="Archivo PDF no encontrado")
        
        return FileResponse(documento.archivo_pdf, media_type='application/pdf', filename=os.path.basename(documento.archivo_pdf))
    except Exception as e:
        logger.error(f"Error en descargar_pdf: {e}")
        raise HTTPException(status_code=500, detail="Error interno del servidor")

@app.get("/dashboard/usuarios")
async def dashboard_usuarios(request: Request):
    return templates.TemplateResponse("dashboard/usuarios.html", {"request": request})

@app.post("/dashboard/usuarios/create")
async def dashboard_usuarios_create(
    username: str = Form(...),
    password: str = Form(...),
    is_admin: bool = Form(False),
    db: Session = Depends(get_db)
):
    try:
        existing_user = db.query(Usuario).filter(Usuario.username == username).first()
        if existing_user:
            raise HTTPException(status_code=400, detail="Usuario ya existe")
        
        hashed_password = get_password_hash(password)
        db_user = Usuario(username=username, password_hash=hashed_password, is_admin=is_admin)
        db.add(db_user)
        db.commit()
        db.refresh(db_user)
        return RedirectResponse(url="/dashboard/usuarios", status_code=303)
    except Exception as e:
        logger.error(f"Error en dashboard_usuarios_create: {e}")
        raise HTTPException(status_code=500, detail="Error interno del servidor")

@app.get("/dashboard/rfid")
async def dashboard_rfid(request: Request, db: Session = Depends(get_db)):
    try:
        rfids = db.query(RFID).all()
        return templates.TemplateResponse("dashboard/rfid.html", {"request": request, "rfids": rfids})
    except Exception as e:
        logger.error(f"Error en dashboard_rfid: {e}")
        raise HTTPException(status_code=500, detail="Error interno del servidor")

@app.get("/dashboard/rfid/create")
async def dashboard_rfid_create(request: Request, db: Session = Depends(get_db)):
    return templates.TemplateResponse("dashboard/rfid_create.html", {"request": request})

@app.post("/dashboard/rfid/create")
async def dashboard_rfid_create_post(
    codigo: str = Form(...),
    nombre: str = Form(...),
    db: Session = Depends(get_db)
):
    try:
        rfid = RFID(
            codigo=codigo,
            nombre=nombre
        )
        db.add(rfid)
        db.commit()
        db.refresh(rfid)
        return RedirectResponse(url="/dashboard/rfid", status_code=303)
    except Exception as e:
        logger.error(f"Error en dashboard_rfid_create_post: {e}")
        raise HTTPException(status_code=500, detail="Error interno del servidor")

# Rutas de acceso
@app.get("/acceder")
async def acceder_redirect():
    return RedirectResponse(url="/login")

@app.get("/logout")
async def logout(request: Request):
    response = RedirectResponse(url="/login", status_code=303)
    response.delete_cookie("access_token")
    return response

# Rutas de búsqueda
@app.get("/buscar")
async def buscar(request: Request, q: str = Query(...), db: Session = Depends(get_db)):
    try:
        # Validar búsqueda
        if len(q) < 2:
            raise HTTPException(status_code=400, detail="Búsqueda demasiado corta")
        
        # Búsqueda en noticias
        noticias = db.query(Noticia).filter(
            Noticia.titulo.contains(q) | Noticia.descripcion_breve.contains(q)
        ).order_by(Noticia.fecha.desc()).limit(20).all()
        
        return templates.TemplateResponse("buscar.html", {
            "request": request, 
            "query": q, 
            "noticias": noticias
        })
    except Exception as e:
        logger.error(f"Error en buscar: {e}")
        raise HTTPException(status_code=500, detail="Error interno del servidor")

# Rutas de API para estadísticas
@app.get("/api/stats")
async def api_stats(db: Session = Depends(get_db)):
    """Estadísticas del sitio"""
    try:
        total_noticias = db.query(Noticia).count()
        total_bomberos = db.query(Bombero).count()
        total_documentos = db.query(Documento).count()
        total_usuarios = db.query(Usuario).count()
        
        return {
            "total_noticias": total_noticias,
            "total_bomberos": total_bomberos,
            "total_documentos": total_documentos,
            "total_usuarios": total_usuarios
        }
    except Exception as e:
        logger.error(f"Error en api_stats: {e}")
        raise HTTPException(status_code=500, detail="Error interno del servidor")

# Rutas de sitemap y robots.txt
@app.get("/sitemap.xml")
async def sitemap():
    """Sitemap XML para SEO"""
    sitemap_content = """<?xml version="1.0" encoding="UTF-8"?>
<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">
<url>
<loc>http://localhost:8000/</loc>
<changefreq>daily</changefreq>
<priority>1.0</priority>
</url>
<url>
<loc>http://localhost:8000/nosotros</loc>
<changefreq>monthly</changefreq>
<priority>0.8</priority>
</url>
<url>
<loc>http://localhost:8000/noticias</loc>
<changefreq>daily</changefreq>
<priority>0.9</priority>
</url>
<url>
<loc>http://localhost:8000/bomberos</loc>
<changefreq>monthly</changefreq>
<priority>0.7</priority>
</url>
<url>
<loc>http://localhost:8000/ordendeldia</loc>
<changefreq>weekly</changefreq>
<priority>0.6</priority>
</url>
<url>
<loc>http://localhost:8000/contacto</loc>
<changefreq>monthly</changefreq>
<priority>0.5</priority>
</url>
</urlset>"""
    return Response(content=sitemap_content, media_type="application/xml")

@app.get("/robots.txt")
async def robots_txt():
    """Robots.txt para SEO"""
    robots_content = """User-agent: *
Disallow: /dashboard/
Disallow: /admin/
Allow: /
Sitemap: http://localhost:8000/sitemap.xml"""
    return Response(content=robots_content, media_type="text/plain")

# Ruta de prueba de rendimiento
@app.get("/health")
async def health_check():
    """Verificación de salud del sistema"""
    return {"status": "healthy", "timestamp": datetime.now().isoformat()}

# Ruta para testear errores
@app.get("/test-error")
async def test_error():
    """Ruta para probar manejo de errores"""
    raise HTTPException(status_code=500, detail="Error de prueba")