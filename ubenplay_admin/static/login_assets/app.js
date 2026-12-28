const games = [
  {title:'Unión de Palabras',art:'🔗',description:'El estudiante recibe un grupo de palabras distribuidas en dos columnas: una en su idioma natal y otra en alemán. El objetivo es encontrar la relación correcta entre ambos grupos y unir cada palabra con su equivalente.',skill:'Vocabulario, comprensión lectora (Lesen) y asociación de significados.'},
  {title:'Caza del Artículo',art:'🟦🟥🟨',description:'Este juego invita a recordar los sustantivos en alemán y el artículo que acompaña a cada uno. Se presenta una palabra y el estudiante debe escoger el artículo correcto entre der, die y das.',skill:'Reconocimiento de sustantivos, género gramatical y vocabulario.'},
  {title:'Traduce',art:'🔤',description:'Se presenta una palabra en español junto con varias opciones en alemán. El estudiante debe seleccionar el término que corresponde y así recuperar de la memoria el vocabulario aprendido.',skill:'Memoria léxica, comprensión y reconocimiento de equivalencias.'},
  {title:'Ahorcado',art:'🔠',description:'El juego plantea el reto de recordar las letras que conforman una palabra. El estudiante propone letras para descubrirla; si no encuentra la palabra correcta dentro del número permitido de intentos, pierde la ronda.',skill:'Ortografía, reconocimiento de letras y escritura (Schreiben).'},
  {title:'Memoria',art:'🃏',description:'El participante debe encontrar cuadros que formen parejas. Primero elige una tarjeta que muestra una palabra en alemán o español y, en su siguiente elección, intenta encontrar la traducción correspondiente. Los pares descubiertos se mantienen visibles cuando acierta.',skill:'Memoria, vocabulario y asociación entre idiomas.'},
  {title:'Sopa de letras',art:'🔎',description:'El estudiante recibe un listado de palabras en español y debe localizar en la cuadrícula las palabras equivalentes en alemán. El reto consiste en reconocer y encontrar las letras que forman cada término.',skill:'Lectura (Lesen), reconocimiento visual y ortografía.'},
  {title:'Ruleta de palabras',art:'🎡',description:'Se presenta un conjunto de palabras distribuidas alrededor de un círculo. Las palabras aparecen en alemán y español, y el objetivo es identificar y relacionar cada término con su equivalente.',skill:'Vocabulario, asociación de significados y agilidad mental.'},
  {title:'Puerta Verde',artImage:'/static/login_assets/puerta-verde.png',description:'En este juego se plantea una pregunta y el estudiante debe elegir la respuesta correcta para superar el desafío y avanzar.',skill:'Comprensión lectora, recuperación de conocimientos y toma de decisiones.'},
  {title:'Puente de Cristal – Palabra',artImage:'/static/login_assets/puente-cristal.png',description:'El estudiante debe establecer el orden correcto de las letras para escribir una palabra. El reto consiste en reconstruir el término sin alterar su composición.',skill:'Construcción de palabras, ortografía y escritura (Schreiben).'},
  {title:'Ordena filas',art:'🔀',description:'El estudiante debe relacionar los pronombres personales ubicados en el lado izquierdo con la conjugación verbal correcta presentada en el lado derecho.',skill:'Pronombres personales, conjugación de verbos y gramática alemana.'},
  {title:'Puente de Cristal – Oración',artImage:'/static/login_assets/puente-cristal.png',description:'El estudiante debe establecer el orden correcto de las palabras para construir una oración en alemán. La actividad permite practicar la estructura y la posición de los elementos dentro de la frase.',skill:'Orden de palabras, estructura de oraciones y escritura (Schreiben).'}
];

// La navegación principal cambia únicamente el panel central: no desplaza la página.
const navLinks = [...document.querySelectorAll('.nav-link[data-panel]')];
const panelViews = [...document.querySelectorAll('.panel-view')];
function showPanel(name){
  panelViews.forEach(view => { view.hidden = view.dataset.view !== name; });
  navLinks.forEach(link => link.classList.toggle('active', link.dataset.panel === name));
}
navLinks.forEach(link => link.addEventListener('click', () => showPanel(link.dataset.panel)));

// Carrusel: cuatro tarjetas visibles en escritorio y desplazamiento por grupos de cuatro.
const track = document.getElementById('gamesTrack');
const prev = document.getElementById('prevGames');
const next = document.getElementById('nextGames');
const status = document.getElementById('carouselStatus');
const dots = [...document.querySelectorAll('#carouselDots i')];
let page = 0;
const pageSize = () => window.matchMedia('(max-width: 760px)').matches ? 2 : 4;
const maxPage = () => Math.ceil(games.length / pageSize()) - 1;
function renderCarousel(){
  const size = pageSize();
  const cards = [...track.children];
  if (!cards.length) return;
  const cardWidth = cards[0].getBoundingClientRect().width;
  const gap = parseFloat(getComputedStyle(track).gap) || 12;
  track.style.transform = `translateX(${-page * size * (cardWidth + gap)}px)`;
  const first = page * size + 1;
  const last = Math.min((page + 1) * size, games.length);
  status.textContent = `Mostrando ${first}–${last} de ${games.length} actividades`;
  prev.disabled = page === 0;
  next.disabled = page >= maxPage();
  dots.forEach((dot, i) => dot.classList.toggle('active', i === page));
}
prev.addEventListener('click', () => { page = Math.max(0, page - 1); renderCarousel(); });
next.addEventListener('click', () => { page = Math.min(maxPage(), page + 1); renderCarousel(); });
window.addEventListener('resize', () => { page = Math.min(page, maxPage()); renderCarousel(); });

// Cada tarjeta abre una ficha con la descripción completa de su actividad.
const dialog = document.getElementById('gameDialog');
const dialogTitle = document.getElementById('dialogTitle');
const dialogDescription = document.getElementById('dialogDescription');
const dialogSkill = document.getElementById('dialogSkill');
const dialogArt = document.getElementById('dialogArt');
track.addEventListener('click', event => {
  const card = event.target.closest('[data-game]');
  if (!card) return;
  const game = games[Number(card.dataset.game)];
  if (!game) return;
  dialogTitle.textContent = game.title;
  dialogDescription.textContent = game.description;
  dialogSkill.textContent = game.skill;
  dialogArt.replaceChildren();
  if (game.artImage) {
    const illustration = document.createElement('img');
    illustration.src = game.artImage;
    illustration.alt = `Ilustración del juego ${game.title}`;
    dialogArt.appendChild(illustration);
  } else {
    dialogArt.textContent = game.art;
  }
  dialog.showModal();
});
document.getElementById('closeDialog').addEventListener('click', () => dialog.close());
dialog.addEventListener('click', event => { if (event.target === dialog) dialog.close(); });
renderCarousel();
