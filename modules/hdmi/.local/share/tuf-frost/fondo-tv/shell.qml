// TUF Frost | Fondo TV v1.4
import QtQuick
import Quickshell
import Quickshell.Io
import Quickshell.Wayland

ShellRoot {
    id: root
    readonly property var initial: ({"image": "file://" + Quickshell.env("HOME") + "/.local/share/lucid-global/Fuji-Sakura.png", "video": "", "origin":"Fuji", "pinned":false, "revision":""})
    Variants {
        model: Quickshell.screens.filter(s => s.name === "HDMI-A-1")
        delegate: PanelWindow {
            id: frame
            required property var modelData
            screen: modelData
            WlrLayershell.namespace: "tuf-fondo-hdmi"
            WlrLayershell.layer: WlrLayer.Bottom
            exclusionMode: ExclusionMode.Ignore
            anchors { top: true; bottom: true; left: true; right: true }
            mask: Region {}
            color: "#11263c"
            property var scene: root.initial
            property bool received: false
            property bool moviePlaying: player.item ? player.item.playingNow : false

            function updateScene(data) {
                if (!data.trim()) return
                const next = JSON.parse(data)
                if (next.image === scene.image && next.revision !== scene.revision)
                    picture.source = ""
                scene = next
                received = true
                if (picture.source.toString() !== scene.image)
                    picture.source = scene.image
                check.restart()
            }
            Process {
                id: observer
                command: ["/usr/bin/python3", "-u", "@@HOME@@/.local/share/tuf-frost/fondo-tv/inicio.py", "--seguir"]
                running: true
                stdout: SplitParser { onRead: data => frame.updateScene(data) }
                onExited: retry.restart()
            }
            Timer {
                id: retry
                interval: 3000
                onTriggered: if (!observer.running) observer.running = true
            }
            Timer {
                id: check
                interval: 600
                running: true
                onTriggered: console.info(frame.report())
            }
            function report() {
                let state = !received ? "WAIT" : moviePlaying ? "VIDEO" :
                    picture.status === Image.Ready ? "READY" :
                    picture.status === Image.Loading ? "LOADING" :
                    picture.status === Image.Error ? "ERROR" : "EMPTY"
                return "TUF_TV|" + JSON.stringify({
                    status: state, source: moviePlaying ? scene.video : picture.source.toString(),
                    zoom: moviePlaying ? 1 : picture.scale, tracking: observer.running && received,
                    pinned: scene.pinned, origin: scene.origin, video: scene.video,
                    width: picture.width, height: picture.height
                })
            }
            IpcHandler {
                target: "tufFondoTv"
                function estado(): string { return frame.report() }
            }
            Item {
                anchors.fill: parent
                clip: true
                Image {
                    id: picture
                    anchors.fill: parent
                    fillMode: Image.PreserveAspectCrop
                    asynchronous: true
                    cache: false
                    smooth: true
                    autoTransform: true
                    source: root.initial.image
                    // Mantener el ajuste de la versión 1.2 sin ampliar las bandas del diseño.
                    scale: 1
                    onStatusChanged: check.restart()
                }
                Loader {
                    id: player
                    anchors.fill: parent
                    active: frame.scene.video !== ""
                    source: "FondoVideo.qml"
                    onLoaded: item.movieUrl = Qt.binding(function() { return frame.scene.video })
                }
            }
        }
    }
}
