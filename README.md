<h1 align="center"><img src="docs/brand/banner.webp" width="100%" alt="TUF Frost · Dotfiles para Fedora"></h1>

<p align="center">
  <img src="docs/brand/stack.svg" width="494" alt="Fedora 45 · Hyprland · QuickShell · Lucid 1.21.2">
</p>

<p align="center">
  <strong>Un escritorio, cuatro modos en Lucid.</strong><br>
  Nueve módulos para personalizar Fedora en la ASUS TUF Gaming A16.
</p>

<p align="center">
  <a href="README.en.md">English</a>　·　
  <a href="#vistas-previas">Galería</a>　·　
  <a href="#instalación">Instalación</a>　·　
  <a href="#módulos">Módulos</a>　·　
  <a href="docs/recuperacion.md#atajos">Atajos</a>　·　
  <a href="#restauración">Restauración</a>
</p>

## Vistas previas

### Frost Suite 1.1

Miku, Asuka y Rei tienen centro de control, biblioteca de juegos, minirreproductor de Spotifast y barra de rendimiento propios. Las capturas usan datos de ejemplo.

![Centro de control para los tres modos](docs/previews/modes-controls.jpg)

![Barras de rendimiento de Miku, Asuka y Rei](docs/previews/modes-hud.png)

Elige **Displays → Workspaces → Primary** para que el espacio 1 siga al monitor principal. Con seis espacios visibles, el principal recibe del 1 al 4 y el secundario el 5 y el 6. Usa Split para asignarlos a mano.

![Selector de videos](docs/previews/modes-live.png)

Cada perfil ofrece 15 imágenes y 15 fondos animados. Cada grupo tiene 12 entradas web y tres originales. Los videos originales son paisajes silenciosos de 1920 × 1200. Descarga cada video Full HD en **Animados** o ejecuta el siguiente comando tras instalar. Se requieren curl, FFmpeg y ffprobe. El selector reutiliza los cuatro videos anteriores de Teto y guarda las descargas personales fuera del repositorio.

    python3 ~/.local/share/tuf-kasane-teto/teto.py sync-live

### Frost Modes

**1** Kasane Teto　·　**2** Hatsune Miku　·　**3** Asuka Langley　·　**4** Rei Ayanami

Cambia la paleta y el fondo de Lucid desde una sola ventana. Cada modo recuerda tu selección. Pulsa **0** para volver al escritorio anterior, incluido Nagi si estaba activo.

[![Selector de Frost Modes con las cuatro paletas y la galería de Teto sin conexión](docs/previews/modes.webp)](#galería-personal)

[Instalar el selector y completar los 60 fondos](#galería-personal)

### Escritorio y reproductor

| Fuji · Modo global | Kasane Teto · Midnight Glass |
| :---: | :---: |
| [![Monte Fuji al anochecer con la barra de Lucid y el reproductor abierto](docs/previews/fuji.webp)](docs/previews/fuji.webp) | [![Kasane Teto en Tokio con el reproductor carmesí y el visualizador de Lucid](docs/previews/teto.webp)](docs/previews/teto.webp) |
| Cristal lavanda y controles compactos | Acentos carmesí y portada panorámica |

Abre las capturas para ampliarlas. Se tomaron en una sesión de prueba de QuickShell con música e indicadores de ejemplo.

### Lucid Gaming 1.5

Abre la biblioteca con **Super + G**. En Global verás la barra lateral completa. En Teto empieza plegada. Cada tema recuerda tu elección. Ajusta las columnas con **−** y **+** o abre la ficha con un doble clic.

| Global · Biblioteca de Steam y Epic | Teto · Barra compacta |
| :---: | :---: |
| [![Biblioteca Glacier con ocho columnas y barra lateral](docs/previews/gaming-fuji.webp)](docs/previews/gaming-fuji.webp) | [![Biblioteca Teto con Silver Palace seleccionado](docs/previews/gaming-teto.webp)](docs/previews/gaming-teto.webp) |
| **Final Fantasy VII Remake Intergrade · Steam** | **Silver Palace · Epic Games / Heroic** |
| [![Ficha de Steam con logros y rendimiento](docs/previews/game-fuji.webp)](docs/previews/game-fuji.webp) | [![Ficha de Epic con información de Heroic](docs/previews/game-teto.webp)](docs/previews/game-teto.webp) |

Las sesiones, los recuentos y el progreso son ejemplos. Las portadas proceden de las cachés locales de los clientes. [Configurar Steam, Heroic y unidades externas](docs/gaming.md).

<details>
<summary><strong>Menú contextual y colecciones</strong></summary>

Haz clic derecho en una portada para jugar, abrir la ficha, añadir a favoritos, organizar colecciones o marcar como pendiente.

[![Menú contextual en la biblioteca Teto](docs/previews/game-menu.webp)](docs/previews/game-menu.webp)

</details>

### Rendimiento en pantalla · Alt + R

Consulta FPS, 1 % bajo, tiempo por fotograma y uso de recursos. Vuelve a pulsar **Alt + R** para ocultar el panel. Las capturas muestran una prueba de Vulkan. El guion indica que no había lectura disponible.

<p align="center">
  <img src="docs/previews/hud-fuji.png" width="38%" alt="HUD Global · Fuji">
  <img src="docs/previews/hud-teto.png" width="38%" alt="HUD Teto · Midnight Glass">
</p>

Para medir FPS en Steam y Heroic de Flatpak, instala la [capa Vulkan para 64 y 32 bits](docs/performance.md).

### Centro de control · TUF Frost Voz 1.1

Elige **Directo** o **Voz A16** para el micrófono. Pulsa el nombre para ajustar su nivel y el botón grande para silenciarlo. El perfil de entrada se mantiene al alternar entre Normal, Juego y Cine.

<p align="center">
  <a href="docs/previews/voz.png"><img src="docs/previews/voz.png" width="80%" alt="Entrada independiente y nivel de micrófono en Fuji y Teto"></a>
</p>

Con los módulos `lucid` y `audio` instalados, guarda tus ajustes de entrada de EasyEffects, ejecuta `touch ~/.config/tuf-frost/voz-a16.activa` y vuelve a entrar en la sesión. Elige **Voz A16** para aplicar RNNoise, ecualización, compresión y limitador. La omisión global afecta a las dos cadenas. [Instalación y recuperación de Voz 1.1](docs/voz.md).

<details>
<summary><strong>Kitty · Fuji 1.2</strong></summary>

La imagen de Fuji sigue las celdas del saludo y se desplaza con el texto. Al limpiar la terminal, el dibujo desaparece. Vista de ejemplo generada con el saludo y los colores del módulo.

[![Saludo Fuji con el prompt debajo de la imagen](docs/previews/kitty.png)](docs/previews/kitty.png)

</details>

<details>
<summary><strong>Kasane Teto · Explorar los nueve fondos incluidos</strong></summary>

![Selector de fondos con las nueve ilustraciones incluidas en el repositorio](docs/previews/selector.webp)

[Cómo cambiar de fondo e importar videos](#galería-personal)

</details>

<details>
<summary><strong>Spotifast · Ver el minirreproductor y las paletas</strong></summary>

| Teto 0401 | Temas de color |
| :---: | :---: |
| [![Minirreproductor Teto 0401 con tres fondos y visualizadores](docs/Spotifast-Teto-Vista.png)](docs/Spotifast-Teto-Vista.png) | [![Paletas Fuji, Frost y Teto para Spotifast](docs/Spotifast-Paletas.png)](docs/Spotifast-Paletas.png) |

[Configurar Spotifast](#spotifast)

</details>

<a id="antes-de-instalar"></a>

## Instalación

TUF Frost configura tu cuenta de usuario. Necesitas **Python 3.11 o posterior** y una sesión de **Hyprland con Lua**, QuickShell, PipeWire y WirePlumber. Revisa las [dependencias y los ajustes específicos de ASUS](docs/recuperacion.md) si usas otro equipo o partes de una instalación limpia.

### Revisar los cambios

Ejecuta estos comandos sin `sudo`. El diagnóstico muestra las herramientas disponibles y el plan enumera los cambios sin aplicarlos.

```bash
git clone https://github.com/lvssadako/tuf-frost-dotfiles.git
cd tuf-frost-dotfiles
./frost doctor
./frost plan -v
```

Si descargaste el ZIP y se perdió el permiso de ejecución, sustituye `./frost` por `python3 frost`.

### Elegir qué instalar

Cierra Spotifast y RustyFiles. Si Teto está activo, elige **Restaurar escritorio**. Ejecuta **una** de las siguientes opciones y guarda el ID del respaldo.

**Solo Lucid, Teto y Kitty** en una sesión existente de Hyprland, con el módulo de audio incluido.

```bash
./frost install lucid teto kitty
```

**Escritorio completo** con los nueve módulos, el inicio automático y los atajos de la laptop.

```bash
./frost install
```

Vuelve a iniciar sesión en Hyprland. Antes de activar Teto por primera vez, [elige un fondo global](docs/recuperacion.md#aplicar-sin-perder-los-ajustes-locales) para poder recuperarlo al salir.

<a id="recuperar-el-escritorio"></a>

## Módulos

Combina los nombres con `./frost plan` para revisar tu selección y con `./frost install` para aplicarla.

| Módulo | Qué configura |
| --- | --- |
| [`lucid`](modules/lucid/) | Barra, centro de control 1.1, widgets, reproductor MPRIS, efecto cristal y Matugen |
| [`teto`](modules/teto/) | Frost Modes, cuatro paletas, galería y restauración del escritorio |
| [`hyprland`](modules/hyprland/) | Configuración Lua, ventanas, atajos, teclas ASUS e inicio de sesión |
| [`audio`](modules/audio/) | Ocho perfiles de salida, dos de micrófono, mezclador y detección de juegos |
| [`spotifast`](modules/spotifast/) | Nueve paletas, Frost Auto, cuatro minirreproductores y tres visualizadores MilkDrop |
| [`kitty`](modules/kitty/) | Tema Fuji, Bash, Fish y compatibilidad opcional con Starship |
| [`hdmi`](modules/hdmi/) | Fondo para la TV en `HDMI-A-1` y servicio de usuario |
| [`gtk`](modules/gtk/) | Colores y decoraciones para GTK 3 y 4 |
| [`rustyfiles`](modules/rustyfiles/) | Distribución, iconos y apariencia del explorador |

El instalador añade `audio` al elegir `lucid`. Tanto `hdmi` como `hyprland` incluyen `lucid`. Si ya usas Lucid, puedes instalar `teto` por separado.

## Biblioteca de Steam y Epic Games

Pulsa **Super + G** o abre **TUF Frost Gaming**. La [biblioteca de Lucid](docs/gaming.md) sigue el modo activo de Lucid y permite buscar juegos, crear colecciones y consultar fichas con tiempo jugado y logros. Combina Steam con los juegos de Epic Games que Heroic guarda localmente y señala las unidades sin montar.

## Galería personal

En una sesión de Lucid con un fondo global seleccionado y `awww` activo, ejecuta estos comandos desde la raíz del repositorio. Conservamos el nombre del módulo `teto` por compatibilidad con tus atajos. El segundo comando usa `curl` e ImageMagick 7 para importar las imágenes externas de uso personal.

```bash
./frost install teto
python3 ~/.local/share/tuf-kasane-teto/teto.py sync
```

Busca **Frost Modes** en el lanzador. Elige un personaje con un clic o con **1–4**. Cambia de página con la rueda o **Re Pág / Av Pág**. Haz clic en una miniatura para aplicarla o clic derecho en un fondo web para abrir su fuente. **0** restaura el escritorio y **Esc** cierra el selector.

Cada colección completa tiene **12 fondos de internet y 3 generados con IA**. El repositorio incluye los generados y el [catálogo con enlaces y créditos](modules/teto/.local/share/tuf-kasane-teto/web.json). Las descargas quedan en `~/.local/share/tuf-frost/mode-art/`. Si alguna falla, repite `sync` y vuelve a abrir el selector. Los demás fondos locales aparecen en **Mis fondos** y quedan fuera del recuento.

```bash
python3 ~/.local/share/tuf-kasane-teto/teto.py miku
python3 ~/.local/share/tuf-kasane-teto/teto.py next
python3 ~/.local/share/tuf-kasane-teto/teto.py off
```

<details>
<summary><strong>Importar tres fondos externos y cuatro videos opcionales</strong></summary>

La galería clásica de Teto incluye nueve ilustraciones. Los otros siete recursos se guardan en `privado/`, fuera de Git. El selector oculta los archivos ausentes y conserva la numeración del catálogo. Consulta las [fuentes y los créditos](docs/creditos.md).

Si ya tienes los 16 fondos instalados en tu cuenta, ejecuta `./frost media` antes de instalar el módulo. En otro equipo, usa tu propia copia del archivo.

```bash
./frost media /ruta/a/TUF-Teto.zip
./frost install teto
```

</details>

## Spotifast

Usa **Ctrl + M** para alternar entre la biblioteca y el minirreproductor. Para que los colores sigan el tema de Lucid, selecciona **Frost Auto** y [activa el servicio de usuario](docs/recuperacion.md#activaciones-opcionales).

El efecto cristal y el fondo de la ventana principal requieren [compilar la versión modificada de Spotifast 0.19.0](spotifast/README.md). La guía incluye el parche en Rust, las pruebas y la corrección de projectM para Fedora.

<a id="revertir-y-mantener"></a>

## Restauración

El instalador guarda los archivos que va a cambiar en `~/.local/state/tuf-dotfiles/ID/`. Sustituye `ID` por el identificador que imprimió al instalar. Si aplicaste varias instalaciones, empieza por la más reciente.

```bash
./frost restore ID
```

La restauración se detiene si detecta cambios posteriores. Revisa la [guía de recuperación](docs/recuperacion.md) para conservar tus ajustes y desactivar los servicios opcionales.

<details>
<summary><strong>Mantenimiento y pruebas</strong></summary>

Para incorporar rutas nuevas, añádelas con `git add` y regenera `files.txt` con `python3 scripts/index.py`. Comprueba el instalador, los dos modos de Lucid y la geometría del reproductor.

```bash
python3 -m unittest discover -s tests -v
bash tests/lucid.sh
python3 spotifast/compilar.py --prueba
```

</details>

### Privacidad y créditos

El repositorio conserva una selección de preferencias. Mantén fuera de Git las credenciales, historiales, coordenadas, cachés, respaldos y la carpeta `privado/`. Revisa los archivos antes de publicar tu propia copia.

[Lucid](modules/lucid/.config/quickshell/LICENSE) y [Spotifast](spotifast/LICENSE) conservan sus licencias MIT. Las fuentes incluyen sus avisos OFL. Las [ilustraciones y los fondos](docs/creditos.md) conservan sus condiciones de uso. TUF Frost es un proyecto personal independiente.

---

<p align="center">
  <img src="docs/brand/logo.svg" width="68" alt="Logo de TUF Frost"><br>
  <a href="docs/brand/logo.svg">Logo SVG</a> · <a href="docs/brand/logo.png">Logo PNG</a> · <a href="docs/brand/banner.webp">Banner</a> · <a href="docs/brand/social.jpg">Portada para compartir</a>
</p>
