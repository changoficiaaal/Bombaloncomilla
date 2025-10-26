// Toggle menu mobile
function toggleMenu() {
    const navbar = document.getElementById('navbar');
    const menuToggle = document.querySelector('.menu-toggle');
    
    // Forzar el cierre del menú si ya está abierto
    if (navbar.classList.contains('active')) {
        navbar.classList.remove('active');
        menuToggle.classList.remove('active');
    } else {
        navbar.classList.add('active');
        menuToggle.classList.add('active');
    }
}

// Close menu when clicking outside
document.addEventListener('click', function(event) {
    const navbar = document.getElementById('navbar');
    const menuToggle = document.querySelector('.menu-toggle');
    
    // Si el clic fue fuera del menú y del botón de menú
    if (!navbar.contains(event.target) && 
        !menuToggle.contains(event.target) && 
        navbar.classList.contains('active')) {
        navbar.classList.remove('active');
        menuToggle.classList.remove('active');
    }
});

// Banner slider
let slideIndex = 1;

function currentSlide(n) {
    showSlides(slideIndex = n);
}

function showSlides(n) {
    let i;
    const slides = document.querySelectorAll('.banner-img');
    const dots = document.querySelectorAll('.dot');
    
    if (n > slides.length) slideIndex = 1;
    if (n < 1) slideIndex = slides.length;
    
    slides.forEach(slide => slide.style.display = "none");
    dots.forEach(dot => dot.className = dot.className.replace(" active", ""));
    
    if (slides[slideIndex - 1]) {
        slides[slideIndex - 1].style.display = "block";
        dots[slideIndex - 1].className += " active";
    }
}

// Inicializar carrusel
showSlides(slideIndex);

// Cambiar cada 5 segundos automáticamente
const autoSlide = setInterval(() => {
    currentSlide(slideIndex + 1);
}, 5000);

// Pausar auto-slide al pasar el mouse
document.querySelector('.banner').addEventListener('mouseenter', () => {
    clearInterval(autoSlide);
});

// Reanudar auto-slide al salir del mouse
document.querySelector('.banner').addEventListener('mouseleave', () => {
    clearInterval(autoSlide);
    setInterval(() => {
        currentSlide(slideIndex + 1);
    }, 5000);
});

// Cerrar menú al hacer clic en un enlace
document.querySelectorAll('#navbar ul li a').forEach(link => {
    link.addEventListener('click', () => {
        const navbar = document.getElementById('navbar');
        const menuToggle = document.querySelector('.menu-toggle');
        navbar.classList.remove('active');
        menuToggle.classList.remove('active');
    });
});

// Asegurar que el menú se cierre al cambiar de ventana
window.addEventListener('resize', function() {
    const navbar = document.getElementById('navbar');
    const menuToggle = document.querySelector('.menu-toggle');
    if (window.innerWidth > 768 && navbar.classList.contains('active')) {
        navbar.classList.remove('active');
        menuToggle.classList.remove('active');
    }
});

// Asegurar que el menú se cierre al hacer scroll
window.addEventListener('scroll', function() {
    const navbar = document.getElementById('navbar');
    const menuToggle = document.querySelector('.menu-toggle');
    if (navbar.classList.contains('active')) {
        navbar.classList.remove('active');
        menuToggle.classList.remove('active');
    }
});

// Inicialización del DOM
document.addEventListener('DOMContentLoaded', function() {
    // Asegurar que el menú esté correctamente configurado
    const menuToggle = document.querySelector('.menu-toggle');
    const navbar = document.getElementById('navbar');
    
    if (menuToggle && navbar) {
        // Asegurar que el menú no esté activo en desktop
        if (window.innerWidth > 768) {
            navbar.classList.remove('active');
            menuToggle.classList.remove('active');
        }
    }
    
    // Añadir efecto de scroll al header
    window.addEventListener('scroll', function() {
        const header = document.querySelector('header');
        if (window.scrollY > 50) {
            header.style.boxShadow = '0 4px 20px rgba(0,0,0,0.4)';
            header.style.background = 'linear-gradient(135deg, #000, #222)';
        } else {
            header.style.boxShadow = '0 2px 10px rgba(0,0,0,0.3)';
            header.style.background = 'linear-gradient(135deg, #000, #1a1a1a)';
        }
    });
    
    // Agregar animaciones de entrada
    const cards = document.querySelectorAll('.noticia-card, .orden-card');
    cards.forEach((card, index) => {
        card.classList.add('fade-in');
        card.style.animationDelay = `${index * 0.1}s`;
    });
});

// Función para verificar si estamos en modo móvil
function isMobile() {
    return window.innerWidth <= 768;
}

// Añadir clase al body para detectar dispositivo
if (isMobile()) {
    document.body.classList.add('mobile-device');
} else {
    document.body.classList.add('desktop-device');
}

window.addEventListener('resize', function() {
    if (isMobile()) {
        document.body.classList.remove('desktop-device');
        document.body.classList.add('mobile-device');
    } else {
        document.body.classList.remove('mobile-device');
        document.body.classList.add('desktop-device');
    }
});

// Función de búsqueda
function buscarNoticias() {
    const query = document.getElementById('search-input').value;
    if (query.length > 2) {
        window.location.href = `/buscar?q=${encodeURIComponent(query)}`;
    }
}

// Manejo de errores globales
window.addEventListener('error', function(event) {
    console.error('Error en JavaScript:', event.error);
});

// Prevenir errores de carga de imágenes
document.addEventListener('error', function(e) {
    if (e.target.tagName === 'IMG') {
        e.target.src = '/static/images/default.jpg';
        e.target.alt = 'Imagen no disponible';
    }
}, true);

// Soporte para PWA
if ('serviceWorker' in navigator) {
    window.addEventListener('load', function() {
        navigator.serviceWorker.register('/sw.js').catch(function(error) {
            console.log('Service Worker registration failed:', error);
        });
    });
}

// Función para mostrar mensajes de éxito
function mostrarMensaje(mensaje, tipo = 'success') {
    const mensajeDiv = document.createElement('div');
    mensajeDiv.className = `mensaje-${tipo}`;
    mensajeDiv.textContent = mensaje;
    mensajeDiv.style.cssText = `
        position: fixed;
        top: 20px;
        right: 20px;
        padding: 15px 20px;
        border-radius: 5px;
        color: white;
        z-index: 1000;
        animation: fadeInOut 3s ease-out;
        background: ${tipo === 'success' ? '#4CAF50' : '#f44336'};
    `;
    
    document.body.appendChild(mensajeDiv);
    
    setTimeout(() => {
        mensajeDiv.remove();
    }, 3000);
}

// Animación de fade in/out
const style = document.createElement('style');
style.textContent = `
    @keyframes fadeInOut {
        0% { opacity: 0; transform: translateY(-20px); }
        10% { opacity: 1; transform: translateY(0); }
        90% { opacity: 1; transform: translateY(0); }
        100% { opacity: 0; transform: translateY(-20px); }
    }
`;
document.head.appendChild(style);

// Solución específica para problemas de visibilidad en móviles
document.addEventListener('touchstart', function(e) {
    // Forzar actualización de estilos en dispositivos móviles
    if (window.innerWidth <= 768) {
        const navbar = document.getElementById('navbar');
        if (navbar) {
            navbar.style.display = navbar.classList.contains('active') ? 'flex' : 'none';
        }
    }
}, { passive: true });