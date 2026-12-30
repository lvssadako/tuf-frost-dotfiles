# TUF Frost · Dotfiles

Mi escritorio en Fedora 45 para la ASUS TUF Gaming A16, con Hyprland en Lua y Lucid 1.21.2 sobre QuickShell.

[Instalación](#antes-de-instalar) · [Módulos](#recuperar-el-escritorio) · [Fondos de Teto](#galería-personal) · [Spotifast](#spotifast) · [Restauración](#revertir-y-mantener)

## Vistas previas

### Fuji · Modo global

![Escritorio Fuji con el monte al anochecer, la barra de Lucid y el reproductor abierto sobre el lago](docs/previews/fuji.webp)

### Kasane Teto · Midnight Glass

![Escritorio Kasane Teto con fondo nocturno de Tokio, acentos carmesí y el visualizador del reproductor de Lucid](docs/previews/teto.webp)

Estas vistas muestran los componentes de Lucid en una sesión de prueba de QuickShell. La canción, el nivel de batería y los demás indicadores son de ejemplo. Abre cada imagen para verla a tamaño completo.

<details>
<summary><strong>Centro de control · Fuji y Teto en paralelo</strong></summary>

Los controles de red, brillo, volumen y audio conservan su posición al cambiar de tema.

![Centros de control de Lucid con el monte Fuji a la izquierda y Kasane Teto a la derecha](docs/Lucid-Centros-Vista.png)

</details>

<details>
<summary><strong>Selector de fondos · Las nueve ilustraciones incluidas</strong></summary>

![Captura del selector de Kasane Teto con las nueve ilustraciones disponibles al clonar el repositorio](docs/previews/selector.webp)

Los [fondos adicionales y los videos](#galería-personal) se importan por separado.

</details>

<details>
<summary><strong>Spotifast · Minirreproductor Teto 0401 y visualizador</strong></summary>

![Tres vistas del minirreproductor de Spotifast con distintos fondos de Kasane Teto y visualizadores](docs/Spotifast-Teto-Vista.png)

Consulta las [seis paletas de Spotifast](#spotifast) y la [guía de la ventana principal con efecto cristal](spotifast/README.md).

</details>

## Antes de instalar

Si el escritorio ya funciona, puedes guardar el repositorio sin ejecutar el instalador. El código corresponde al centro de control 1.1 que carga las dos variantes desde `FrostDualCenter.qml`.

Con Python 3.11 o posterior, ejecuta desde la raíz del repositorio como usuario normal.

```bash
./frost doctor
./frost plan -v
```

El primer comando muestra qué herramientas están disponibles. El segundo muestra las diferencias con tu cuenta sin escribir archivos. Si extrajiste el ZIP con una herramienta que quitó los permisos de ejecución, usa `python3 frost` en lugar de `./frost`.

## Recuperar el escritorio

Usa una instalación de Fedora con Hyprland, QuickShell, PipeWire, WirePlumber y los paquetes de Lucid. La [guía de recuperación](docs/recuperacion.md) explica las dependencias, la primera sesión y las funciones específicas de ASUS. La instalación completa incluye el autoinicio de Lucid y los atajos de la laptop.

```bash
./frost install
```

Para aplicar solo una parte, indica los módulos deseados. Por ejemplo, en un equipo que ya tiene Hyprland puedes recuperar los paneles, el selector de Teto y Kitty con el siguiente comando.

```bash
./frost install lucid teto kitty
```

| Módulo | Contenido |
| --- | --- |
| `lucid` | QuickShell, barra, paneles, widgets, reproductor MPRIS, cristal, plantillas Matugen y fondo Fuji |
| `teto` | Selector, tema carmesí, ilustraciones, fondos animados opcionales y restauración del escritorio |
| `hyprland` | Lua, navegación, tecla Super, maximización, controles ASUS, fondos y arranque de sesión |
| `audio` | Ocho perfiles EasyEffects, mezclador, detección de juegos y controles de TUF Frost |
| `spotifast` | Seis paletas, Frost Auto, minirreproductor Teto 0401 y tres visualizadores MilkDrop |
| `kitty` | Fuji, colores, presentación en terminal, Starship opcional y configuración de Bash y Fish |
| `hdmi` | Fondo para la TV en HDMI-A-1 y unidad de usuario |
| `gtk` | Colores, estilo y decoraciones para GTK 3 y 4 |
| `rustyfiles` | Apariencia, disposición e iconos del explorador |

El instalador añade `audio` al elegir `lucid`. Los módulos `hdmi` e `hyprland` incluyen `lucid`. Puedes instalar `teto` por separado si ya tienes Lucid.

## Galería personal

Git contiene nueve ilustraciones. Los otros tres fondos web y los cuatro videos se guardan localmente en `privado/`. Consulta las [fuentes y créditos](docs/creditos.md). El selector oculta los recursos ausentes y mantiene la numeración original.

En la laptop que ya tiene los 16 fondos, ejecuta `./frost media` para copiar las piezas externas desde tu cuenta. Tras clonar en otro equipo, puedes importarlas desde tu copia de `TUF-Teto.zip`. Hazlo antes de instalar el módulo.

```bash
./frost media /ruta/a/TUF-Teto.zip
./frost install teto
```

Busca **Kasane Teto** en el lanzador. También puedes alternar el modo, avanzar o recuperar el escritorio desde la terminal.

```bash
python3 ~/.local/share/tuf-kasane-teto/teto.py toggle
python3 ~/.local/share/tuf-kasane-teto/teto.py next
python3 ~/.local/share/tuf-kasane-teto/teto.py off
```

## Spotifast

![Paletas para Spotifast](docs/Spotifast-Paletas.png)

El módulo de apariencia funciona por separado. Para compilar la ventana principal modificada con fondo y cristal usa la [guía de Spotifast](spotifast/README.md). Se conservan el parche Rust para 0.19.0, los nueve archivos fuente, las pruebas y la corrección de projectM en Fedora.

## Revertir y mantener

Antes de escribir, `./frost install` guarda los archivos que cambiarán en `~/.local/state/tuf-dotfiles/ID/` e imprime el comando de restauración. Usa el identificador exacto. Restaura primero el respaldo más reciente si aplicaste varios cambios.

```bash
./frost restore ID
```

El proceso respeta enlaces simbólicos y se detiene si encuentra cambios posteriores. Lee la [guía de recuperación](docs/recuperacion.md) antes de restaurar una sesión en uso. Para incorporar nuevas rutas, añádelas a Git con `git add` y ejecuta `python3 scripts/index.py` para regenerar `files.txt`.

```bash
python3 tests/test_frost.py -v
bash tests/lucid.sh
python3 spotifast/compilar.py --prueba
```

## Privacidad y autoría

Las preferencias de Lucid, Spotifast, TUF Frost y RustyFiles se guardan como selecciones de ajustes. No se incluyen cuentas, credenciales, historiales, coordenadas, recordatorios, cachés, ejecutables de Spotifast ni copias de seguridad. Evita subir `privado/` o el contenido completo de tu carpeta personal.

[Lucid](modules/lucid/.config/quickshell/LICENSE) y [Spotifast](spotifast/LICENSE) conservan sus licencias MIT. Las fuentes incluyen sus avisos OFL. Las ilustraciones y los temas de aficionado conservan sus propias condiciones de uso.
