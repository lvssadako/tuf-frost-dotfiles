# Spotifast Frost para Fedora

Basado en [Spotifast v0.19.0](https://github.com/crmne/spotifast/commit/1ae9b885c04631aafaa3009867d90456f141658a). La variante agrega fondo e intensidad, desenfoque y cristal en la biblioteca. La apariencia de la barra de Lucid se controla desde QuickShell.

![Minirreproductor y visualizador de Spotifast](../docs/Spotifast-Teto-Vista.png)

## Apariencia

Desde la raíz ejecuta `./frost install spotifast` con Spotifast cerrado. La versión modificada sigue el modo activo de Lucid y selecciona la paleta y el minirreproductor correspondientes. Miku, Asuka y Rei añaden tres escenas cada una. En el minirreproductor puedes elegir la skin WMZ y cambiar entre Pulso, Órbita y Sakura. Se conservan los otros presets que ya tengas. Ctrl + M alterna la biblioteca y el reproductor compacto.

## Variante de la ventana principal

Los archivos están en `source/src/`, con los hashes esperados en `manifest.json`. La compilación usa las imágenes 01, 02, 03 y 09 de Teto y los nueve WebP de los otros modos. Las imágenes 02 y 03 se leen desde la galería instalada o desde `privado/`. Si estás migrando, importa tu archivo TUF-Teto.zip tal como indica el [README principal](../README.md). Las pruebas de geometría no necesitan los fondos.

```bash
python3 spotifast/compilar.py --prueba
python3 spotifast/compilar.py --fuente
python3 spotifast/compilar.py --fedora
```

El primer comando necesita rustc. El segundo obtiene la revisión exacta y aplica los archivos. El tercero compila e instala una copia en `~/.local/share/spotifast-teto-main/spotifast`, junto con su entrada de menú. La opción `--fedora` ofrece instalar dependencias de desarrollo mediante DNF y sudo. Usa `python3 spotifast/compilar.py` si ya tienes las dependencias. Se requiere Rust 1.98 o posterior, Cargo, CMake, Clang y las bibliotecas de desarrollo indicadas por el programa. La descarga de código y dependencias necesita red si no están almacenados localmente.

El árbol de compilación se prepara en `~/.cache/spotifast-teto-build/v0.19.0`. Si CMake instala `libprojectM-4.a` en `out/lib64`, el script crea el enlace relativo esperado en `out/lib` dentro de la compilación y reintenta. Puedes añadir `--completo` para ejecutar las pruebas integradas. `teto.patch` es la alternativa para inspeccionar o aplicar los cambios Rust manualmente. No lo apliques sobre el árbol ya preparado.

Cierra Spotifast con Ctrl + Q y abre **Spotifast Frost**. Busca Teto en Ajustes → Apariencia. La copia del sistema permanece instalada. Ambas variantes comparten preferencias y sesión. Puedes retirar la variante con `python3 spotifast/compilar.py --uninstall`.

Se conservan los avisos del [código original](LICENSE) y los [créditos de los fondos](../docs/creditos.md). El binario con las ilustraciones integradas queda para uso personal.
