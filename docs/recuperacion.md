# Recuperación en Fedora

## Preparación de la sesión

El repositorio reproduce la configuración de usuario de Fedora 45 en la ASUS TUF A16. La base usada fue Hyprland con soporte Lua y QuickShell 0.3.2. Conserva el código de Lucid 1.21.2. Una instalación limpia requiere los paquetes del escritorio, controladores, sesiones y permisos del sistema por separado. Consulta la [documentación incluida de Lucid](../modules/lucid/.config/quickshell/README.md) para su entorno base.

- **Pantalla y barra.** Hyprland, QuickShell con Qt Multimedia, awww con su daemon, Matugen, jq, FFmpeg, Iconos Breeze y Noto Sans. swaybg permite usar el fondo de respaldo. Los permisos de captura y los portales corresponden a la sesión de Hyprland.
- **Sonido y energía.** PipeWire, WirePlumber, pactl, EasyEffects, brightnessctl y el proveedor de perfiles de energía de Fedora. Las funciones AURA requieren el soporte ASUS del sistema.
- **Aplicaciones.** Kitty, RustyFiles, Spotifast, Zen y Steam. Los atajos de Zen y Steam usan Flatpak. Starship es opcional. El módulo de audio incluye la integración con Discord y queda sujeto a tus preferencias.
- **Equipo.** Los scripts originales usan eDP-1 y HDMI-A-1. Revisa los nombres con `hyprctl monitors` y el panel táctil con `hyprctl devices`. Para evitar forzar la configuración de la TV en otra pantalla, se conserva el modo preferido de Hyprland y se excluye la identificación de monitor guardada en la laptop.

La carpeta `modules/` replica las rutas relativas al directorio personal. Los marcadores `@@HOME@@` se resuelven al instalar. Las utilidades de las teclas ASUS y el inicio de KDE se ubican en `~/.local/share/tuf-frost/`. No copies las plantillas a mano. Las rutas corresponden a las ubicaciones XDG predeterminadas.

## Aplicar sin perder los ajustes locales

1. Cierra Spotifast y RustyFiles para evitar que reescriban sus preferencias. Si Teto está activo, usa **Restaurar escritorio** para volver a Global antes de migrar.
2. Revisa `./frost plan -v`. Los signos `+`, `~` y `-` indican creación, modificación y retirada. Puedes limitar los módulos. Para actualizar todo QuickShell, conviene trabajar desde otra sesión o una terminal virtual y evitar recargas intermedias.
3. Ejecuta `./frost install` y guarda el ID que imprime. Los archivos de código y temas seleccionados se reemplazan. En los JSON de preferencias de Lucid, Spotifast y TUF Frost y en el TOML de RustyFiles solo se actualizan las claves seleccionadas. Las listas de aplicaciones fijadas y atajos sí se reemplazan. El instalador omite archivos idénticos.
4. Inicia sesión en Hyprland. Si únicamente cambiaste los paneles en una sesión abierta, puedes solicitar la recarga con `touch ~/.config/quickshell/shell.qml`. Comprueba el resultado con `qs log -t 12`.
5. En un usuario nuevo elige un fondo global antes de activar Teto. Lucid necesita una imagen y una paleta de referencia para restaurarlas al salir. Puedes usar Fuji desde una terminal de Hyprland.

```bash
bash ~/.config/hypr/scripts/wallpaper/set-wallpaper.sh "$HOME/.local/share/lucid-global/Fuji-Sakura.png" dark
```

Si se interrumpe una instalación, el manifiesto del respaldo indica el estado anterior. Los respaldos permanecen en tu cuenta y pueden contener preferencias personales. Para restaurar, usa `./frost restore ID`. Se comprueba la integridad del respaldo y el estado de los archivos antes de escribir. Si una aplicación ya guardó cambios, compara el archivo indicado con `~/.local/state/tuf-dotfiles/ID/prev/` y conserva tus ajustes nuevos antes de reconciliarlo. No hay una opción de sobrescritura forzada.

## Activaciones opcionales

Las unidades se copian a `~/.config/systemd/user/`. Habilita solo las que quieras utilizar.

```bash
systemctl --user daemon-reload
systemctl --user enable --now tuf-spotifast.path
systemctl --user enable tuf-fondo-hdmi.service
```

Elige **Frost Auto** en Spotifast si quieres que su paleta siga a Lucid. La unidad de TV se inicia en una sesión compatible. Si antes estaban desactivadas y quieres revertir también esas altas, ejecuta `systemctl --user disable --now tuf-spotifast.path tuf-fondo-hdmi.service` antes de restaurar y vuelve a cargar las unidades. Las asociaciones de aplicaciones se cambian aparte con `bash scripts/apps.sh`. El script comprueba que estén instalados Zen y RustyFiles. Las activaciones y las asociaciones no forman parte del respaldo automático.

## Atajos

| Acción | Teclas |
| --- | --- |
| Abrir Kitty | Ctrl + Alt + Enter |
| Mostrar o recuperar escritorio | Super + D |
| Cambiar de ventana | Alt + Tab |
| Maximizar o restaurar | Super + ↑ o ↓ |
| Buscar, explorar y abrir ajustes | Super + S, Super + E y Super + I |
| Capturar una región | Super + Shift + S |
| Abrir el selector de fondo | Super + Alt + B |
| Abrir la [biblioteca de juegos](gaming.md) | Super + G |
| Abrir Zen, RustyFiles, Spotifast o Steam | Super + Alt + Z, E, P o G |
| Brillo de teclado, AURA y perfil | F2/F3, F4 y F5 |
| Brillo de pantalla y monitores | F7/F8 y F9 |

En el panel de Lucid pulsa el icono de Wi-Fi o Bluetooth para alternarlo y el nombre para escoger la red o el dispositivo. **Más** abre el panel detallado. La fila de audio despliega el mezclador y los perfiles. Pulsa la portada para abrir el reproductor.

![Reproductor Fuji](Lucid-Fuji-Vista.png)
