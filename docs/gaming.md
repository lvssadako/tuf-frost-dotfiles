# Biblioteca de juegos de Lucid

Abre **TUF Frost Gaming** desde el buscador o con **Super + G**. El icono de cuadrícula del widget de juegos abre la biblioteca. Un clic en la portada o en una fila cambia el juego seleccionado. El doble clic abre la ficha. El clic derecho permite iniciar un juego instalado desde el widget. **Super + Alt + G** sigue abriendo Steam.

La ventana usa QuickShell y sigue el tema de Lucid. El encabezado muestra Fuji en el modo global y Kasane Teto en el modo Teto. Las portadas y los fondos de cada juego proceden de la caché de Steam o Heroic. También puedes usar imágenes personalizadas de Steam en `config/grid`.

## Lucid Gaming 1.5

En Global, la barra lateral se abre con nombres y recuentos. En Teto empieza plegada. El botón **☰** junto al título permite cambiarla y recuerda la posición de cada tema por separado. Los recuentos indican los títulos locales de cada plataforma. Pasa el cursor por el botón de Steam o Epic para ver cuántos están instalados.

El banner sigue la selección por ratón o teclado. **Jugar** inicia un título instalado y **Ver ficha** abre sus detalles. Si el juego requiere instalación o falta una unidad, la acción cambia para dirigir al cliente correspondiente. Los juegos de la caché se comprueban en Steam.

Los dos banners ilustrados corresponden a FINAL FANTASY VII REMAKE INTERGRADE en Global y Silver Palace en Teto. Al abrir la biblioteca se selecciona el del tema si aparece en la primera fila. Los otros títulos combinan el arte panorámico local con Fuji o Teto. Si falta la imagen del juego, queda el fondo temático.

## Actualización de una instalación existente

Desde la raíz del repositorio puedes crear un instalador específico para Lucid con Python 3.11 o posterior.

```bash
python3 scripts/package-gaming.py /tmp/Lucid-Gaming.zip
python3 /tmp/Lucid-Gaming.zip --plan
python3 /tmp/Lucid-Gaming.zip --instalar
```

Ejecuta los comandos en la sesión de escritorio sin sudo. El instalador comprueba el widget, conserva las imágenes existentes, añade el atajo al archivo Lua si está disponible y guarda un respaldo en `~/.local/state/tuf-dotfiles`. Anota el ID que imprime. Para instalar sin abrir la ventana ni recargar Hyprland, añade `--sin-abrir`.

Si la sesión no actualiza el widget de inmediato, puedes abrir la biblioteca con `python3 ~/.config/quickshell/frostgames/launcher.py`. El widget se actualizará al volver a iniciar Lucid.

Para revertir, cierra la biblioteca y usa el ID de ese respaldo con el mismo paquete.

```bash
python3 /tmp/Lucid-Gaming.zip --restaurar ID
```

También puedes instalar el módulo completo con `./frost install lucid`. El atajo forma parte de `hyprland`. Revisa el plan antes de instalar módulos completos en un escritorio personalizado.

## Barra de Lucid

La biblioteca se abre maximizada y utiliza el espacio que Hyprland deja libre debajo de la barra. Al cambiar de ventana con Alt + Tab o Alt + Mayús + Tab, TUF Frost mantiene la maximización entre ventanas en mosaico del mismo escritorio. Una ventana a pantalla completa puede ocultar la barra mientras está en primer plano. Al cambiar de aplicación, la siguiente ventana deja de heredar la pantalla completa.

La actualización 1.3 modifica esas reglas de Hyprland solo si reconoce las dos secciones originales de TUF Frost. Conserva las asignaciones personalizadas. Para salir de la pantalla completa activada con Super + F, pulsa la misma combinación.

## Navegación

La cuadrícula empieza con ocho columnas. Lucid guarda el número que elijas para los modos global y Teto en `~/.local/state/tuf-frost/gaming/view.ini` (o en `$XDG_STATE_HOME`). El máximo se ajusta al ancho disponible.

| Acción | Control |
| --- | --- |
| Buscar | Ctrl + F |
| Seleccionar | Clic o flechas |
| Abrir la ficha | Doble clic, Entrar o **Ver ficha** |
| Abrir el menú de un juego | Clic derecho o Mayús + F10 |
| Elegir una acción del menú | Flechas y Entrar. Esc lo cierra. |
| Ajustar portadas | **+** añade columnas y reduce las portadas. **−** quita columnas y las amplía. |
| Cambiar de cuadrícula a lista | Botones de vista |
| Cambiar orden | Pulsa el criterio actual para recorrer recientes, nombre, tiempo y tamaño |
| Favorito | Corazón, menú contextual o Ctrl + D |
| Asignar una colección o marcar pendiente | Clic derecho en la portada o menú de tres puntos en la ficha |
| Quitar una colección | Guarda el nombre vacío |
| Actualizar tras conectar un disco | F5 |
| Maximizar o restaurar la biblioteca | Ctrl + Mayús + M |
| Volver o cerrar | Esc |

**Recientes** muestra hasta 20 títulos. La sección **Rendimiento** muestra la configuración de compatibilidad que Steam conserva localmente. Si el servicio del centro de control está activo, permite elegir Juego o Automático para todo el escritorio.

## Epic Games con Heroic

**Biblioteca** combina las dos plataformas. Selecciona **Epic Games** en la barra lateral para ver solo esos juegos. **Instalados** muestra los de Epic cuando su ejecutable está disponible. Conecta y monta las unidades externas para que aparezcan.

Lucid lee la biblioteca local de Heroic Flatpak o nativo, las instalaciones de Legendary y el historial de Heroic. Excluye los complementos y distingue títulos que estén en ambas tiendas. Si faltan juegos, actualiza la biblioteca de Epic en Heroic y pulsa **F5** en Lucid.

**Jugar** pide a Heroic que inicie el juego con su configuración habitual. Para títulos que aún no están instalados, **Instalar en Heroic** abre la confirmación del cliente. Si el registro de instalación ya existe pero falta el ejecutable, revisa la ruta desde Heroic.

Los tiempos y las portadas dependen de la caché. Las fichas de Epic muestran información del juego en lugar de logros de Steam. Las preferencias locales de Epic se guardan en `epic.sqlite3` para el usuario del sistema, separadas de las de Steam. Lucid no necesita leer credenciales.

## Qué se lee y dónde se guarda

- El lector de Steam usa la primera instalación local detectada de Steam nativo o Flatpak. Combina los manifiestos de instalación, los registros de unidades desconectadas y el historial de la última cuenta activa. El historial puede incluir aplicaciones y juegos prestados.
- **Explorar caché** muestra aparte otros juegos con metadatos de paquetes e imágenes guardados en el equipo. Pueden pertenecer a otra cuenta o a una promoción. La lista local puede diferir del catálogo en línea. Steam confirma el acceso.
- **Jugar** solicita el inicio a Steam. **Instalar en Steam** abre su flujo de instalación. Si Steam apunta a una unidad USB sin montar y su etiqueta es única, pulsa **Montar** en la barra lateral y confirma la unidad. Lucid usa `udisksctl` y actualiza la lista. También puedes montarla desde el explorador y pulsar F5. La ventana también vuelve a leer el catálogo al recuperar el foco y cada minuto mientras está activa.
- El tamaño, los logros, las insignias y las ilustraciones dependen de los archivos locales. Abre Steam para actualizar datos faltantes. El lector omite registros incompletos y admite la caché segmentada de appinfo v42.
- El lector no modifica Steam, no requiere una clave web y no exporta la biblioteca. Los favoritos, los pendientes y la colección de cada juego de Steam se guardan por cuenta en `~/.local/state/tuf-frost/gaming/`. Siguen ahí tras restaurar la configuración.

## Pruebas

```bash
python3 -B -m unittest discover -s tests
bash tests/lucid.sh
```

Las pruebas de lanzamiento sustituyen Steam y Heroic por procesos simulados. Las pruebas visuales usan una cuenta temporal y el renderizado por software de Qt.
