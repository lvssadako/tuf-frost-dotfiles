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
import "./lucidwidgets"
ShellRoot {
    Window {
        visible:true; width:430; height:860
        System { id: cc; focusGrabs:false }
        GamesWidget { id: games; width:420; height:230; host:({wvariant:"shelf",uid:"",hovered:false,opt:()=>undefined,bodyRadius:16,onThisScreen:true}) }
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

# Biblioteca y ficha en ambos temas con una instalación simulada.
mkdir -p "$HOME/.local/share/Steam/steamapps"
echo '"AppState" { "appid" "11" "name" "Juego de prueba" "StateFlags" "4" }' > "$HOME/.local/share/Steam/steamapps/appmanifest_11.acf"
echo matugen > "$HOME/.cache/current_theme"
mkdir -p "$HOME/.config/heroic/store_cache"
echo '{"library":[{"app_name":"sample","title":"Epic test","runner":"legendary"}]}' > "$HOME/.config/heroic/store_cache/legendary_library.json"
cat > "$tmp/actions" <<'QML'
        FileView { id: activeTheme; path:Quickshell.env("HOME")+"/.cache/current_theme" }
        Timer { interval:800; running:true; onTriggered:{
            console.warn("LIBRARY",ui.teto,grid.count)
            console.warn("COLUMNS",grid.columns,grid.cellHeight*3<=grid.height)
            ui.changeColumns(-20)
            console.warn("MINIMUM",grid.columns)
            ui.changeColumns(4)
            console.warn("GLOBAL",rail.slim,ui.actionLabel(ui.games.find(g=>g.id==="11")))
            ui.toggleRail()
            console.warn("FOLD",rail.slim,grid.columns)
            ui.toggleRail()
            grid.currentIndex=ui.shown.findIndex(g=>g.id==="11")
            grid.currentItem.contextRequested(Qt.point(ui.width-5,ui.height-10))
            console.warn("MENU",ui.menuOpen,contextMenu.target?.id)
            contextMenu.pick(1)
            activeTheme.setText("tuf-kasane-teto")
        }}
        Timer { interval:1300; running:true; onTriggered:{
            console.warn("DETAIL",ui.teto,ui.game?.name,ui.game?.installed,grid.columns)
            console.warn("TETO_RAIL",rail.slim)
            ui.dialog="game"
        }}
        Timer { interval:1600; running:true; onTriggered:{
            ui.choose(6)
            console.warn("EPIC_BANNER",ui.featured?.id,ui.actionLabel(ui.featured))
            contextMenu.show(ui.featured,Qt.point(100,200))
            contextMenu.pick(3)
            console.warn("COLLECTION",ui.dialog,ui.shelfGame?.id)
            ui.closeStep()
            ui.open("epic:sample")
        }}
        Timer { interval:1900; running:true; onTriggered:{
            console.warn("EPIC",ui.shown.length,ui.game?.platform,ui.game?.name)
            Qt.quit()
        }}
QML
grep -q 'visibility: Window.Maximized' "$Q/frostgames/shell.qml"
if grep -Eq 'showFullScreen|Window.FullScreen' "$Q/frostgames/"*.qml; then exit 1; fi
sed -i -e 's/visibility: Window.Maximized/visibility: Window.Windowed/' -e '/id: win/r '"$tmp"'/actions' "$Q/frostgames/shell.qml"
timeout 10 qs -p "$Q/frostgames/shell.qml" --no-color > "$tmp/games.log" 2>&1 || { cat "$tmp/games.log"; exit 1; }
grep -E 'LIBRARY|COLUMNS|MINIMUM|DETAIL|EPIC|GLOBAL|FOLD|MENU|TETO_RAIL|COLLECTION' "$tmp/games.log" || true
if grep -Eq 'Failed to load configuration|ReferenceError:|TypeError:|is not a type|Binding loop detected|Unable to assign|Cannot assign' "$tmp/games.log" ||
   ! grep -q 'LIBRARY false 2' "$tmp/games.log" ||
   ! grep -q 'EPIC 1 epic Epic test' "$tmp/games.log" ||
   ! grep -q 'GLOBAL false Jugar' "$tmp/games.log" ||
   ! grep -q 'FOLD true 9' "$tmp/games.log" ||
   ! grep -q 'MENU true 11' "$tmp/games.log" ||
   ! grep -q 'TETO_RAIL true' "$tmp/games.log" ||
   ! grep -q 'EPIC_BANNER epic:sample Instalar' "$tmp/games.log" ||
   ! grep -q 'COLLECTION shelf epic:sample' "$tmp/games.log" ||
   ! grep -q 'COLUMNS 8 true' "$tmp/games.log" ||
   ! grep -q 'MINIMUM 5' "$tmp/games.log" ||
   ! grep -q '^coverColumns=9$' "$XDG_STATE_HOME/tuf-frost/gaming/view.ini" ||
   ! grep -q 'DETAIL true Juego de prueba true 9' "$tmp/games.log"; then cat "$tmp/games.log"; exit 1; fi
