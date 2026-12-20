# Perfil personal adaptable · Prueba técnica

Página de perfil de **Wilson Javier Molina Lozano — Desarrollador Web Full Stack** (Analista de datos con Power BI · Administrador Financiero) en un único `index.html` (49 KB) con HTML, CSS y JavaScript incluidos. Sin frameworks, sin dependencias, cero peticiones de red.

El contenido (perfil, habilidades, experiencia, formación, cursos, proyectos y contacto) sale de la hoja de vida `CV_Wilson_Molina_Lozano_-_Definitiva.pdf`, y los enlaces de los proyectos salen del portafolio React. El teléfono no se publica en la página a propósito: el correo y LinkedIn bastan como canal de contacto en un sitio público.

El sistema visual (paleta oscura por defecto, escala de espaciado, radios, tarjetas con chips de tecnología) está tomado del portafolio React de la carpeta padre (`src/styles/variables.css`, `pages/Home`, `components/ui/ProjectCard`) y portado a HTML/CSS/JS nativo.

---

## Cómo abrirla

**Opción 1 — doble clic:** abre `index.html` en cualquier navegador moderno. Funciona desde `file://`.

**Opción 2 — servidor local:**

```bash
cd prueba-tecnica-perfil
python -m http.server 8000
# abrir http://localhost:8000
```

---

## Requisitos cumplidos

| # | Requisito | Estado | Dónde |
|---|-----------|:------:|-------|
| 1 | Un solo `index.html`, CSS y JS incluidos, sin dependencias | ✅ | 0 peticiones externas (verificado) |
| 2 | Nombre, cargo y 3 habilidades (JavaScript, CSS moderno, UI/UX accesible) | ✅ | `#inicio`, `#habilidades` (más stack complementario) |
| + | Datos del CV: experiencia, formación, cursos, contacto | ✅ | `#experiencia`, `#contacto` |
| 3 | Interruptor claro/oscuro: fondo, texto, bordes y sombras | ✅ | `#theme-switch` + variables `--color-*`, `--shadow` |
| 3 | Persistencia en `localStorage` | ✅ | clave `perfil:theme` |
| 3 | Respeta `prefers-color-scheme` en la primera visita | ✅ | script en `<head>` |
| 3 | Accesible: `role="switch"`, `aria-checked`, teclado | ✅ | `<button role="switch">` (Enter y Espacio) |
| 4 | Responsive con Grid/Flexbox y media queries | ✅ | puntos de corte en 900px y 640px |
| 5 | Jerarquía clara, tipografía legible, contraste AA | ✅ | mínimo medido 4,73:1 (texto) |
| + | HTML semántico (`header`, `nav`, `main`, `section`, `footer`) | ✅ | |
| + | Variables CSS para el tema | ✅ | `--color-bg`, `--color-text`, `--color-surface`, `--color-accent`… |
| + | JS modular sin globales | ✅ | IIFE con `'use strict'` y módulos `Theme`, `Accent`, `Projects`, `Reveal`, `Shortcuts`, `ActiveNav` |
| + | Foco visible, labels, texto alternativo | ✅ | `:focus-visible`, `<label for>`, `aria-label` en el avatar SVG |

---

## Función adicional: proyectos filtrables + selector de acento

Elegí la combinación recomendada porque muestra dos habilidades distintas sin recargar la página: manejo de estado y del DOM (filtros) y diseño de sistemas de temas (acentos).

### Proyectos filtrables
- **Etiquetas** generadas desde los datos (sin listas duplicadas a mano) como botones con `aria-pressed`.
- **Búsqueda en vivo** por título, descripción y etiquetas, con un *debounce* de 120 ms.
- **Etiqueta y búsqueda se combinan** (AND).
- **Ignora tildes y mayúsculas**: `FACTURACION` encuentra "facturación" (normalización Unicode NFD).
- **Proyectos reales**: OrdenaYa, Sistema de citas y Portafolio con enlaces a la demo y al repositorio; VentasBot y el control de facturación de Radiología muestran una nota (privado o uso interno) en lugar de enlaces vacíos. Cada tarjeta lleva un estado ("En vivo", "En desarrollo", "Laboral") en vez de un año, para no inventar fechas que no están en el CV.
- **Contador anunciado** al lector de pantalla con `role="status"` y `aria-live="polite"`.
- **Estado vacío** con botón "Limpiar filtros", que además devuelve el foco al buscador.
- **Atajo `/`** para enfocar la búsqueda (oculto en pantallas táctiles).
- Las tarjetas se construyen con `createElement` y `textContent`, nunca con `innerHTML`, para que no haya riesgo de XSS si los datos vienen de una API.

### Selector de acento
- Cuatro acentos: azul, verde, violeta y naranja, guardados en `localStorage` (`perfil:accent`).
- **Cada acento tiene un tono por tema**: por ejemplo azul `#60a5fa` en oscuro y `#1d4ed8` en claro. Un solo tono no puede cumplir AA sobre fondo negro y sobre fondo blanco a la vez.
- Implementado con **radios nativos** dentro de un `fieldset`, así las flechas del teclado funcionan sin JavaScript adicional.

### Animaciones sutiles
- Entrada escalonada de las tarjetas con `IntersectionObserver` y elevación al pasar el cursor, solo dentro de `@media (prefers-reduced-motion: no-preference)`.
- Con `reduce` se eliminan transiciones, animaciones y el `scroll-behavior: smooth`.

---

## Resultados de las pruebas

Ejecutadas con **Playwright + Chromium (headless)** mediante el script `tests/run_tests.py`. Resultado: **37/37 OK**. Las capturas están en `capturas/`.

```bash
pip install playwright && playwright install chromium
python tests/run_tests.py index.html capturas
```

| # | Prueba | Qué se verificó | Resultado |
|---|--------|-----------------|-----------|
| 1 | Carga sin errores | Mensajes de consola de tipo error o warning y errores de página | ✅ 0 mensajes · 0 peticiones externas · 49 KB |
| 2 | Interruptor y persistencia | Tema inicial según el sistema; un clic cambia `data-theme`, el fondo (`rgb(10,12,15)` → `rgb(248,250,252)`) y `aria-checked`; se guarda en `localStorage`; **persiste al recargar**; funciona con Espacio y con Enter | ✅ 7/7 |
| 3 | Responsive | `scrollWidth === clientWidth` y ningún elemento fuera del viewport a **375, 768 y 1280 px** | ✅ sin desbordamiento en los 3 |
| 4 | Teclado | Recorrido completo con Tab: **35 paradas** en orden lógico (enlace de salto → 5 enlaces de navegación → acento → switch → 3 botones del hero → buscador → 13 etiquetas → 6 enlaces de proyecto → 4 tarjetas de contacto); foco visible (≥2 px) en todas; el enlace de salto lleva a `<main>`; las flechas cambian el acento | ✅ 4/4 |
| 5 | Función adicional | 6 → etiqueta "React" = 3 → + búsqueda "pedidos" = 1; "FACTURACION" = 1; "kotlin" = 0 con estado vacío; "Limpiar" = 6 con foco devuelto; etiqueta "PHP" muestra VentasBot con la nota "repositorio privado" en vez de enlaces rotos; todos los enlaces externos llevan `rel="noopener"`; atajo `/`; acento violeta persiste al recargar | ✅ 12/12 |
| 5 | Contraste | Calculado con la fórmula WCAG sobre los colores computados en los **8 combos** tema × acento | ✅ ver tabla siguiente |
| 6 | `prefers-color-scheme` | Sistema claro en la primera visita → claro; si cambia el sistema, la página lo sigue en vivo; tras una elección manual, la elección prevalece | ✅ 3/3 |
| 6 | `prefers-reduced-motion` | `reduce`: tarjetas con `opacity: 1` y `transform: none`, sin desplazamiento en hover, `scroll-behavior: auto`; `no-preference`: las transiciones de 0,3 s sí existen | ✅ 3/3 |

**Contraste mínimo medido (peor caso de los 8 combos):**

| Par | Mínimo | Requisito AA |
|-----|-------:|-------------:|
| Texto / fondo | 15,96:1 | 4,5:1 |
| Texto secundario / tarjeta | 7,24:1 | 4,5:1 |
| Acento / fondo | 4,95:1 | 4,5:1 |
| Acento / chip | 4,73:1 | 4,5:1 |
| Texto del botón / acento | 5,18:1 | 4,5:1 |
| Borde de controles / tarjeta | 3,93:1 | 3:1 (WCAG 1.4.11) |

**Problemas encontrados y corregidos durante la iteración:**
- La primera ejecución dio 31/33. Los dos fallos eran de la propia prueba, no de la página: leía el color de fondo a mitad de la transición de 0,3 s, y contaba como parada de foco el `body` cuando el Tab salía hacia la barra del navegador. Corregí las dos pruebas.
- Al pasar a los datos del CV, dos pruebas nuevas fallaron por el orden de sus propios pasos (una búsqueda anterior seguía activa y el botón "Limpiar" solo aparece cuando no hay resultados). Las reordené; la página no necesitó cambios.
- En móvil, los separadores "·" de la línea de datos quedaban colgando al inicio de las líneas. Ahora se ocultan y la línea se centra.
- A partir de la revisión visual de las capturas: tarjetas de habilidades horizontales en móvil (menos altura), zona táctil más amplia en las muestras de color, `meta theme-color` sincronizado con el tema, `aria-current` en la sección visible del menú y la pista `/` oculta en pantallas táctiles.

**Cómo repetir las pruebas 6 a mano en DevTools:** `Ctrl+Shift+P` → "Show Rendering" → *Emulate CSS media feature* `prefers-color-scheme` / `prefers-reduced-motion`. Para simular una primera visita, borra antes `localStorage` (Application → Local Storage).

---

## Decisiones técnicas

- **Script bloqueante mínimo en `<head>`**: aplica tema y acento antes del primer pintado, así no hay parpadeo de tema incorrecto. Es la única excepción justificada a "JS al final".
- **`<button role="switch">` en lugar de un checkbox oculto**: el botón ya trae foco, Enter y Espacio; `role="switch"` y `aria-checked` comunican el estado activado/desactivado. La etiqueta "Modo oscuro" no cambia, solo cambia el estado (patrón ARIA del switch).
- **Elección explícita frente a sistema**: mientras la persona no haya elegido, la página sigue a `prefers-color-scheme` incluso en vivo; cuando elige, se guarda y esa elección manda.
- **`localStorage` envuelto en `try/catch`**: en modo privado o con el almacenamiento bloqueado, la página funciona igual, solo que sin persistir.
- **Bordes en dos niveles**: `--color-border` (decorativo) y `--color-border-strong` (inputs y botones, ≥3:1).
- **`minmax(min(100%, 300px), 1fr)`** en la cuadrícula de proyectos para que nunca desborde, ni siquiera por debajo de 300 px.
- **Avatar SVG con iniciales** en lugar de una foto: sin peticiones extra y con `role="img"` y `aria-label` como texto alternativo.
- **Mejoras frente a la plantilla original**: el `ThemeToggle` del portafolio React no tenía `role="switch"`, ignoraba `prefers-color-scheme` (siempre arrancaba en oscuro) y sus animaciones no respetaban `prefers-reduced-motion`. Aquí las tres cosas quedan resueltas.

## Posibles mejoras futuras

- Cargar los proyectos desde JSON o la API de GitHub, con estados de carga y de error.
- Sincronizar filtro y búsqueda con la URL (`?tag=CSS&q=...`) para poder compartir y usar el botón "atrás".
- Incluir la foto de perfil (en WebP y en línea) en lugar de las iniciales y un botón para descargar el CV en PDF.
- Formulario de contacto con validación en vivo en lugar de `mailto:`.
- Auditoría con axe-core y Lighthouse en CI (GitHub Actions) sobre cada cambio.
- Selector de acento personalizado (`<input type="color">`) que calcule su propio tono AA por tema.
