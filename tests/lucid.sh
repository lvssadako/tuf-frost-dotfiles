#!/usr/bin/env bash
# Ejecución aislada del selector y del centro de control, sin la sesión del usuario.
set -euo pipefail
cd "$(dirname "$0")/.."
tmp=$(mktemp -d)
trap 'rm -rf -- "$tmp"' EXIT
export HOME="$tmp" XDG_RUNTIME_DIR="$tmp/runtime" QT_QPA_PLATFORM=offscreen QT_QUICK_BACKEND=software
export XDG_CONFIG_HOME="$tmp/.config" XDG_CACHE_HOME="$tmp/.cache" XDG_DATA_HOME="$tmp/.local/share" XDG_STATE_HOME="$tmp/.local/state"
export DBUS_SESSION_BUS_ADDRESS=unix:path=/nonexistent
unset HYPRLAND_INSTANCE_SIGNATURE WAYLAND_DISPLAY DISPLAY
mkdir -p "$tmp/runtime" "$tmp/.cache/quickshell"
./frost install lucid teto
Q="$tmp/.config/quickshell"
cp "$tmp/.config/lucid/themes/catppuccin-mocha/quickshell.json" "$tmp/.cache/quickshell/matugen.json"
echo matugen > "$tmp/.cache/current_theme"
echo "$tmp/.local/share/lucid-global/Fuji-Sakura.png" > "$tmp/.cache/current_wallpaper"
echo dark > "$tmp/.cache/current_mode"
# Neutraliza el proceso de audio y los cambios de hardware en la copia de prueba.
cat > "$Q/FrostState.qml" <<'QML'
pragma Singleton
import QtQuick
import Quickshell
Singleton {
    property var snapshot: ({audio:"Música",mode:"normal",profile:"music",power:"balanced"})
    property bool ready:true
    property bool busy:false
    function send(k,v) {}
}
QML
cat > "$Q/test.qml" <<'QML'
import QtQuick
import QtQuick.Window
import Quickshell
import Quickshell.Io
import "./lucidbar"
ShellRoot {
    Window {
        visible:true; width:430; height:860
        System { id: cc; focusGrabs:false }
        FileView { id: theme; path: Quickshell.env("HOME")+"/.cache/current_theme" }
        Timer { interval:250; running:true; onTriggered: cc.expanded=true }
        Timer { interval:1300; running:true; onTriggered:{
            console.warn("FUJI",Theme.tetoMode, cc.showMore,cc.panelHeight)
            theme.setText("tuf-kasane-teto")
        }}
        Timer { interval:2300; running:true; onTriggered:{
            console.warn("TETO",Theme.tetoMode,cc.showMore,cc.panelHeight)
            cc.changePage(true)
        }}
        Timer { interval:3000; running:true; onTriggered:{
            console.warn("MORE",cc.showMore)
            Qt.quit()
        }}
    }
}
QML
timeout 15 qs -p "$Q/test.qml" --no-color > "$tmp/panel.log" 2>&1 || { cat "$tmp/panel.log"; exit 1; }
# En el selector se añade un cierre automático únicamente para la prueba.
T="$tmp/.local/share/tuf-kasane-teto"
sed -i '/^    id: root$/a\    Timer {interval:900;running:true;onTriggered:{console.warn("GALLERY",root.entries.length);Qt.quit()}}' "$T/Selector.qml"
timeout 10 python3 "$T/teto.py" > "$tmp/teto.log" 2>&1 || { cat "$tmp/teto.log";exit 1; }
cat "$tmp/panel.log" "$tmp/teto.log" > "$tmp/log"
grep -E 'FUJI|TETO|MORE|GALLERY' "$tmp/log" || true
if grep -Eq 'Failed to load configuration|ReferenceError:|TypeError:|is not a type|Binding loop detected|Unable to assign|Cannot assign' "$tmp/log" ||
   ! grep -Eq 'FUJI false false [5-8][0-9]{2}' "$tmp/log" ||
   ! grep -Eq 'TETO true false [5-8][0-9]{2}' "$tmp/log" ||
   ! grep -q 'MORE true' "$tmp/log" ||
   ! grep -Eq 'GALLERY (9|16)' "$tmp/log"; then cat "$tmp/log"; exit 1; fi
