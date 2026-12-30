import QtQuick
import Quickshell
import Quickshell.Io
import Quickshell.Wayland
import Quickshell.Hyprland

ShellRoot {
    id: root
    property bool teto:false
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
        onLoaded:root.teto=text().trim()==="tuf-kasane-teto"
        onLoadFailed:root.teto=false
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
        readonly property real factor:Math.min(1.2,Math.max(.78,Math.min(screen.width/1586,screen.height/992)))
        anchors {top:true; right:true}
        margins.top:full?22:63
        margins.right:22
        exclusionMode:ExclusionMode.Ignore
        WlrLayershell.layer:WlrLayer.Overlay
        WlrLayershell.namespace:"tuf-frost-performance"
        WlrLayershell.keyboardFocus:WlrKeyboardFocus.None
        mask:Region {width:0;height:0}
        color:"transparent"
        implicitWidth:Math.ceil(316*factor)
        implicitHeight:Math.ceil(369*factor)
        Stats {
            teto:root.teto; dataPoint:root.metrics
            transformOrigin:Item.TopLeft; scale:overlay.factor
        }
    }
}
