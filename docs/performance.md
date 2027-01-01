# TUF Frost Performance 1.3

Pulsa **Alt + R** para mostrar el rendimiento en el monitor activo y vuelve a pulsarlo para cerrar el panel. No captura el teclado ni el ratón. La vista Global utiliza Fuji y el modo Teto cambia a rosa y muestra su avatar. Miku, Asuka y Rei usan retratos y acentos propios.

## Instalación

En Fedora x86_64 se necesitan Hyprland con configuración Lua, QuickShell, Python 3, GCC y las cabeceras de glibc. Para obtener los FPS en las aplicaciones Flatpak, usa el instalador específico incluso si ya instalaste los módulos de escritorio. Abre Steam y Heroic por primera vez antes de instalar. Cierra juegos y lanzadores antes de actualizar o restaurar.

Desde el repositorio, construye el paquete con `python3 scripts/package-hud.py /tmp/Lucid-Performance-1.3.zip`. Si ya tienes el ZIP, utiliza su ruta en los comandos siguientes. Ejecútalos sin sudo.

```bash
python3 /tmp/Lucid-Performance-1.3.zip --plan
python3 /tmp/Lucid-Performance-1.3.zip --instalar
python3 /tmp/Lucid-Performance-1.3.zip --diagnostico
python3 /tmp/Lucid-Performance-1.3.zip --restaurar ID
```

El instalador crea un respaldo en `~/.local/state/tuf-dotfiles`. Conserva su ID. Si eliges `--sin-recargar`, recarga Hyprland antes de usar el atajo. Sal de Steam y Heroic por completo y vuelve a iniciarlos. El HUD se abre bajo demanda. Alt + Z y los atajos de MangoHud quedan intactos.

## Cómo se mide

La capa local **VK_LAYER_TUF_frame_clock** se compila al instalar y se registra en el directorio de datos de cada cliente Flatpak detectado. No instala una capa global del sistema, no modifica los archivos del juego ni cambia permisos de Flatpak. La capa registra únicamente tiempos de llamadas de presentación Vulkan exitosas. Conserva hasta 4096 marcas de tiempo en un búfer circular de 32 KiB más un contador en la caché de la aplicación. El proceso lo elimina al salir normalmente. Cerrar el HUD detiene el lector y el dibujo. La capa sigue cronometrando mientras el juego está abierto.

- **FPS y frametime** usan el promedio del último segundo de presentaciones. El gráfico dibuja los últimos 144 intervalos. Los FPS de la aplicación pueden diferir de los que finalmente muestra el monitor.
- **1% LOW** convierte a FPS la media del 1 % de intervalos más lentos de los últimos diez segundos, con al menos 100 intervalos. Una pausa de un segundo reinicia la ventana. Con varias fuentes se prioriza el PID enfocado cuando coincide también dentro de espacios de nombres anidados. Si hay varias fuentes, un foco conocido y ninguna coincidencia, los campos de fotogramas quedan en blanco.
- **GPU y VRAM** provienen de la primera GPU NVIDIA que comunica NVML. **CPU y RAM** usan los datos de Linux y el sensor de temperatura del procesador. Las capacidades de memoria se muestran en unidades de 1024³ bytes. «—» indica ausencia de datos o una muestra todavía insuficiente.
- Los FPS requieren Vulkan de 64 o 32 bits, incluido Proton con DXVK o VKD3D-Proton cuando el contenedor permite cargar la capa. No se miden OpenGL ni procesos que bloqueen las capas. Para un juego incompatible o que restrinja las capas de terceros, desactiva esta capa antes de iniciarlo. Usa `DISABLE_TUF_HUD=1 %command%` como opción de lanzamiento en Steam o la variable `DISABLE_TUF_HUD` con valor `1` en Heroic. Reinicia el juego.

## Verificación

El instalador intenta compilar la segunda capa con multilib o con la biblioteca i386 del runtime Flatpak. Comprueba ambas arquitecturas con `--diagnostico`. La arquitectura del ejecutable de Windows no siempre coincide con la del proceso de Wine que usa Vulkan.

Para comprobar una partida en curso, abre el HUD con Alt + R. Si necesitas identificar la fuente de los FPS, ejecuta `python3 ~/.config/quickshell/frosthud/metrics.py --once` con un solo juego en ejecución. Busca `frameSource`, `framePid`, `fps` y `ms`. El modo de consola no recibe el foco de Hyprland.

En desarrollo, `python3 tests/vulkan_hud.py` prueba dos aplicaciones de 64 bits con superficies Vulkan sin pantalla. Requiere Mesa lavapipe. Usa directorios temporales que reproducen las rutas de Steam y Heroic. Esta prueba no ejecuta los clientes ni sus juegos.
