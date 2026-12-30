<h1 align="center"><img src="docs/brand/banner.webp" width="100%" alt="TUF Frost · Dotfiles para Fedora"></h1>

<p align="center">
  <img src="docs/brand/stack.svg" width="494" alt="Fedora 45 · Hyprland · QuickShell · Lucid 1.21.2">
</p>

<p align="center">
  <strong>Dos temas para un mismo escritorio.</strong><br>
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

| Fuji · Modo global | Kasane Teto · Midnight Glass |
| :---: | :---: |
| [![Monte Fuji al anochecer con la barra de Lucid y el reproductor abierto](docs/previews/fuji.webp)](docs/previews/fuji.webp) | [![Kasane Teto en Tokio con el reproductor carmesí y el visualizador de Lucid](docs/previews/teto.webp)](docs/previews/teto.webp) |
| Cristal lavanda y controles compactos | Acentos carmesí y portada panorámica |

Abre las capturas para ampliarlas. Se tomaron en una sesión de prueba de QuickShell con música e indicadores de ejemplo.

<details>
<summary><strong>Lucid · Comparar los centros de control</strong></summary>

El panel conserva la posición de los controles al cambiar de tema. Pulsa el icono de Wi-Fi o Bluetooth para activarlo, o su nombre para elegir una red o un dispositivo. La fila de audio abre el mezclador.

![Centros de control de Lucid con Fuji a la izquierda y Teto a la derecha](docs/Lucid-Centros-Vista.png)

</details>

<details>
<summary><strong>Kasane Teto · Explorar los nueve fondos incluidos</strong></summary>

![Selector de fondos con las nueve ilustraciones incluidas en el repositorio](docs/previews/selector.webp)

[Cómo cambiar de fondo e importar videos](#galería-personal)

</details>

<details>
<summary><strong>Spotifast · Ver el minirreproductor y las seis paletas</strong></summary>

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
| [`teto`](modules/teto/) | Modo carmesí, galería, fondos animados opcionales y regreso al tema global |
| [`hyprland`](modules/hyprland/) | Configuración Lua, ventanas, atajos, teclas ASUS e inicio de sesión |
| [`audio`](modules/audio/) | Ocho perfiles de EasyEffects, mezclador y detección de juegos |
| [`spotifast`](modules/spotifast/) | Seis paletas, Frost Auto, minirreproductor Teto 0401 y tres visualizadores MilkDrop |
| [`kitty`](modules/kitty/) | Tema Fuji, Bash, Fish y compatibilidad opcional con Starship |
| [`hdmi`](modules/hdmi/) | Fondo para la TV en `HDMI-A-1` y servicio de usuario |
| [`gtk`](modules/gtk/) | Colores y decoraciones para GTK 3 y 4 |
| [`rustyfiles`](modules/rustyfiles/) | Distribución, iconos y apariencia del explorador |

El instalador añade `audio` al elegir `lucid`. Tanto `hdmi` como `hyprland` incluyen `lucid`. Si ya usas Lucid, puedes instalar `teto` por separado.

## Galería personal

Busca **Kasane Teto** en el lanzador, selecciona una ilustración y pulsa **Activar modo Teto**. Para volver al fondo anterior, elige **Restaurar escritorio**. También puedes alternar el tema, avanzar al siguiente fondo o salir desde la terminal.

```bash
python3 ~/.local/share/tuf-kasane-teto/teto.py toggle
python3 ~/.local/share/tuf-kasane-teto/teto.py next
python3 ~/.local/share/tuf-kasane-teto/teto.py off
```

<details>
<summary><strong>Importar tres fondos externos y cuatro videos opcionales</strong></summary>

El repositorio incluye nueve ilustraciones. Los otros siete recursos se guardan en `privado/`, fuera de Git. El selector oculta los archivos ausentes y conserva la numeración del catálogo. Consulta las [fuentes y los créditos](docs/creditos.md).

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
python3 tests/test_frost.py -v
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
