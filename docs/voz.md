# TUF Frost Voz 1.1 · ASUS A16 FA607NUQ

## Cambios de la versión 1.1
Se corrigió la lectura de la omisión global y se usan nombres de dispositivo en UTF-8. Si la versión 1.0 se detuvo al comprobar la omisión global, ejecuta directamente esta versión. No necesitas desinstalar nada. La instalación conserva el estado global actual. Si la omisión está activa, el perfil queda cargado y los efectos siguen en pausa hasta que la desactives. El comando easyeffects -b 3 consulta su estado.

## Instalación nueva con los dotfiles

Instala los módulos `lucid` y `audio` siguiendo el [README](../README.md#instalación). Guarda los efectos y las exclusiones de entrada que quieras conservar. Crea la marca con `touch ~/.config/tuf-frost/voz-a16.activa` y vuelve a entrar en la sesión. En Lucid, abre Controles y pulsa **Voz A16**. Para quitar el selector, elige **Directo**, borra solo esa marca y vuelve a entrar.

## Actualización de Lucid Centros 1.1

Usa este ZIP únicamente para el centro anterior del A16. Comprueba que sus archivos coincidan antes de modificar nada. Si ya tienes la versión nueva de los dotfiles, usa el procedimiento anterior. Genera el ZIP desde la raíz del repositorio.

```bash
python3 scripts/package-voice.py TUF-Frost-Voz-1.1.zip
```

Ejecuta el ZIP sin extraer desde su carpeta en tu sesión de Fedora, sin sudo. Deja seleccionado el micrófono interno. Cierra cualquier llamada para evitar interrupciones.

    python3 TUF-Frost-Voz-1.1.zip --instalar

El instalador verifica los archivos de Lucid y el controlador del centro, comprueba la fuente física y guarda una copia en ~/.local/state/tuf-frost/voz-1.1. Requiere la versión nativa de EasyEffects, RNNoise y LSP LV2 del equipo. Carga solo la entrada y consulta la salida para verificar que se conserva. Si el centro sigue igual, cierra la sesión gráfica y vuelve a entrar. El controlador arranca EasyEffects al iniciar Lucid y deja que recupere su último estado.

## Uso
- Pulsa el botón grande de micrófono para silenciar o reactivar. Pulsa el texto Micrófono en la nueva fila para desplegar el nivel físico. El deslizador conserva el silencio.
- Directo deja la entrada sin filtros. Voz A16 aplica RNNoise estándar sin puerta de voz, ecualizador con paso alto a 75 Hz, recorte de 1 dB a 260 Hz y realce de 1.25 dB a 3 kHz, compresión 1.8 a 1 a partir de −18 dB y limitador a −2 dB sin refuerzo. Son valores iniciales. No se modifica el refuerzo del hardware.
- La selección indica el último perfil de entrada informado por EasyEffects. Si editas efectos manualmente, el nombre puede seguir igual. Conserva la entrada física predeterminada en Fedora. En la aplicación de llamadas, usa la entrada predeterminada y comprueba su ruta.
- La omisión global de EasyEffects afecta a ambas cadenas. Para oír una salida plana, usa Sin efectos en Audio. Directo solo afecta al micrófono. Si cambias a un micrófono externo, elige Directo primero. El cambio de hardware no selecciona otro perfil automáticamente.
- Si aparece Sin conexión, abre EasyEffects y pulsa de nuevo el perfil. Si hay una exclusión de entrada o efectos personales, guárdalos antes de instalar. Para importar solamente el sonido, extrae los dos JSON e impórtalos en los preajustes de Entrada. Esto no instala el selector.

## Prueba y recuperación
Con una llamada de prueba activa ejecuta el siguiente comando. Consulta la ruta de las aplicaciones que usan la compatibilidad PulseAudio sin grabar ni guardar audio.

    python3 TUF-Frost-Voz-1.1.zip --estado

Busca easyeffects_source en la aplicación. Si recibe la entrada física directamente, revisa su conexión en Entrada → Aplicaciones de EasyEffects. Prueba con auriculares, sin otra supresión ni ganancia automática. Compara Directo y Voz A16 con la misma frase a volumen normal, luego bajo y tecleando. Cambia entre Normal, Juego y Cine. Debe conservarse el perfil de micrófono. Con bocinas comprueba por separado el eco de la llamada.

Para restaurar los archivos anteriores, ejecuta lo siguiente. Se conserva la salida actual. Si antes no había un perfil de entrada, se deja la cadena vacía. EasyEffects puede guardar historial y parámetros de los complementos.

    python3 TUF-Frost-Voz-1.1.zip --restaurar

## Referencias
https://github.com/wwmm/easyeffects/blob/master/README.md
https://github.com/wwmm/easyeffects/blob/master/src/contents/docs/plugins/rnnoise.md
https://github.com/wwmm/easyeffects/blob/master/src/limiter_preset.cpp
