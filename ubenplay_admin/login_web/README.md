# Ubenplay – portada de aprendizaje de alemán

## Estructura
- `index.html`: portada con navegación y panel central dinámico.
- `styles.css`: diseño adaptable, paleta, distribución de pantalla y carrusel.
- `app.js`: navegación interna, carrusel y ventanas emergentes de los 11 juegos.
- `assets/`: logotipo, mascota, iconos SVG e ilustraciones PNG de Puerta Verde y Puente de Cristal.

## Comportamiento
- **Inicio** abre https://www.exxasoft.com/.
- **Cómo funciona** muestra en la zona central los roles de estudiante y profesor.
- **Actividades** muestra en la zona central Retos, Destrezas (Lesen, Schreiben y Hören) y Niveles (A1, A2, B1 y B2).
- El panel central cambia sin desplazar la página.
- En escritorio se muestran exactamente cuatro tarjetas del carrusel; las flechas avanzan y retroceden por grupos de cuatro. En pantallas pequeñas se muestran dos.
- Al seleccionar una tarjeta se abre una ventana emergente con nombre, ilustración y descripción ampliada. Puerta Verde utiliza una ilustración de elección entre puertas y Puente de Cristal una ilustración de recorrido sobre plataformas de cristal.

## Integrar el formulario de ingreso
En `index.html`, sustituye el contenido del bloque `aside.login-slot` por el formulario real. Conserva la clase `login-form` en el contenedor raíz del formulario para retirar el marco de reserva y ocupar el espacio completo.

## Pie de página
- Se muestra “© 2026 Ubenplay. Todos los derechos reservados.” al pie de la portada.

## Publicación
Publica la carpeta completa en el subdominio, manteniendo `assets/` junto a `index.html`, `styles.css` y `app.js`.

## Pantalla
En escritorio, la portada se ajusta a la altura disponible y evita el scroll vertical. En móviles se habilita el desplazamiento vertical para que el contenido siga siendo accesible.
