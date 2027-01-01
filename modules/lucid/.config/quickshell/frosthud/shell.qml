import "FrostProfiles.js" as Profiles
import QtQuick
import Quickshell
import Quickshell.Io
import Quickshell.Wayland
import Quickshell.Hyprland

ShellRoot {
    id: root
    property string mode:""
    readonly property var profile:Profiles.lookup(mode)
    readonly property bool teto:mode==="tuf-kasane-teto" || profile!==null
    property var metrics: ({})
    readonly property int focused: Hyprland.activeToplevel?.lastIpcObject?.pid || 0
    onFocusedChanged:if(reader?.running)reader.write(focused+"\n")
    IpcHandler {
        target:"frostHud"
        function close():void { finish.restart() }
    }
    // Entregar la respuesta IPC antes de cerrar el proceso.
    Timer { id:finish; interval:65; onTriggered:Qt.quit() }
    FileView {
        path:Quickshell.env("HOME")+"/.cache/current_theme"
        watchChanges:true; printErrors:false
        onFileChanged:reload()
        onLoaded:root.mode=text().trim()
        onLoadFailed:root.mode=""
    }
    Process {
        id:reader
        command:["python3","-B",Quickshell.env("HOME")+"/.config/quickshell/frosthud/metrics.py","--stream"]
        stdinEnabled:true; running:true
        onStarted:write(root.focused+"\n")
        stdout:SplitParser {
            onRead:data=>{
                try { root.metrics=JSON.parse(data) }
                catch(e) { root.metrics=({}) }
            }
        }
        onExited:{ root.metrics=({}); restart.start() }
    }
    Timer { id:restart; interval:2500; onTriggered:reader.running=true }
    PanelWindow {
        id: overlay
        screen: Quickshell.screens.find(s=>s.name===Hyprland.focusedMonitor?.name) || Quickshell.screens[0]
        readonly property bool full:!!Hyprland.monitorFor(screen)?.activeWorkspace?.hasFullscreen
        // A top-only layer surface is horizontally centred by the compositor.
        // 75% of the original footprint on the A16. Keep small displays legible.
        readonly property real sizeRatio: 0.75
        readonly property real factor: Math.min((screen.width - 24) / strip.width,
            Math.max(0.72, sizeRatio * Math.min(1.4, screen.width / 1760, screen.height / 1100)))
        anchors { top: true }
        margins.top: (full ? 8 : 62) + (root.teto ? 0 : 8)
        exclusionMode:ExclusionMode.Ignore
        WlrLayershell.layer:WlrLayer.Overlay
        WlrLayershell.namespace:"tuf-frost-performance"
        WlrLayershell.keyboardFocus:WlrKeyboardFocus.None
        mask:Region {width:0;height:0}
        color:"transparent"
        implicitWidth:Math.ceil(strip.width * factor)
        implicitHeight:Math.ceil(strip.height * factor)
        Stats {
            id: strip
            teto:root.teto; profile:root.profile; dataPoint:root.metrics
            transformOrigin:Item.TopLeft; scale:overlay.factor
        }
    }
}
