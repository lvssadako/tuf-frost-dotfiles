pragma ComponentBehavior: Bound
import QtQuick
import QtQuick.Window
import Quickshell
import Quickshell.Io

ShellRoot {
    id: root
    FileView {
        id: source
        path: Quickshell.env("FROST_MODES")
        blockLoading: true
    }
    readonly property var data: JSON.parse(source.text())
    readonly property var profiles: data.profiles
    property var state: data.state
    property int selected: Math.max(0, profiles.findIndex(p => p.key === state.mode))
    readonly property var profile: profiles[selected]
    property bool archive: false
    property bool videos: false
    property var posters: ({})
    property string notice: ""
    property bool failed: false
    property bool busy: false
    readonly property color accent: profile.color
    readonly property var items: profile.items.filter(r => archive ? r.archive : (!r.archive && r.live === videos))
    property int page: 0
    readonly property int pages: Math.max(1, Math.ceil(items.length / 5))
    function flip(delta) {
        page = (page + delta + pages) % pages
    }
    function reveal() {
        if (state.mode === profile.key) {
            let row = profile.items.find(r => r.n === state.current)
            if (row) {
                archive = row.archive
                videos = row.live
                if (state.poster) posters = Object.assign({}, posters, {[profile.key+row.n]:state.poster})
                page = Math.max(0, Math.floor(items.indexOf(row) / 5))
            }
        }
    }
    Component.onCompleted: reveal()
    readonly property bool spanish: (Quickshell.env("LC_ALL") || Quickshell.env("LC_MESSAGES") || Quickshell.env("LANG")).startsWith("es")
    function tr(es, en) {return spanish ? es : en}
    function execute(cmd) {
        if (busy) return
        busy = true
        failed = false
        notice = ""
        worker.command = ["/usr/bin/python3", data.script, cmd]
        worker.running = true
    }
    function choose(i) {
        if (busy) return
        selected = i
        archive = false
        videos = false
        page = 0
        if (state.mode !== profile.key) execute(profile.key)
    }
    function pick(row) {
        if (row.live && !data.live) {
            failed = true
            notice = tr("Activa los fondos animados en Lucid.", "Enable live wallpapers in Lucid.")
        } else {
            execute(profile.key + ":" + row.name)
        }
    }
    Process {
        id: worker
        stdout: StdioCollector {
            onStreamFinished: if (text.trim()) {
                root.state = JSON.parse(text)
                root.reveal()
                root.notice = root.state.active ? root.tr("Aplicado", "Applied") : root.tr("Escritorio restaurado", "Desktop restored")
            }
        }
        stderr: StdioCollector {
            onStreamFinished: if (text.trim()) {
                root.failed = true
                root.notice = text.trim()
            }
        }
        onExited: (code, status) => {
            root.busy = false
            if (code !== 0) {
                root.failed = true
                if (!root.notice) root.notice = root.tr("No se pudo aplicar.", "Could not apply the mode.")
            }
        }
    }
    component Label: Text {
        color: "#f3f3f5"
        font.family: "Adwaita Sans"
        font.pixelSize: 15
        verticalAlignment: Text.AlignVCenter
        textFormat: Text.PlainText
        maximumLineCount: 1
        elide: Text.ElideRight
    }
    component Button: Rectangle {
        id: btn
        property string label
        property bool active: false
        signal tap()
        height: 36
        width: txt.implicitWidth + 30
        radius: 9
        opacity: enabled ? 1 : 0.46
        color: active ? root.accent : hit.containsMouse ? "#3a3d45" : "#2b2d34"
        Label {
            id: txt
            anchors.centerIn: parent
            text: btn.label
            color: btn.active ? "#101417" : "#eaebee"
            font.pixelSize: 14
            font.weight: Font.Medium
        }
        MouseArea {
            id: hit
            anchors.fill: parent
            hoverEnabled: true
            cursorShape: Qt.PointingHandCursor
            onClicked: btn.tap()
        }
    }
    component Crop: Item {
        id: frame
        property string url
        property real focalPoint: 0.5
        clip: true
        Image {
            source: frame.url
            sourceSize.width: 780
            width: implicitHeight ? Math.max(frame.width, frame.height * implicitWidth / implicitHeight) : frame.width
            height: implicitWidth ? width * implicitHeight / implicitWidth : frame.height
            x: Math.round(Math.min(0, Math.max(frame.width - width, frame.width / 2 - width * frame.focalPoint)))
            y: Math.round((frame.height - height) / 2)
            smooth: true
        }
    }
    Window {
        id: w
        width: Math.min(1024, Screen.width * 0.94)
        height: Math.min(634, Screen.height * 0.9)
        minimumWidth: 590
        minimumHeight: 378
        visible: true
        title: "Frost Modes"
        color: "#18191e"
        onClosing: e => { if (root.busy) e.accepted = false; else Qt.quit() }
        Shortcut {sequence: "Escape"; enabled: !root.busy; onActivated: Qt.quit()}
        Shortcut {sequence: "Left"; onActivated: root.choose((root.selected + 3) % 4)}
        Shortcut {sequence: "Right"; onActivated: root.choose((root.selected + 1) % 4)}
        Shortcut {sequence: "PgUp"; onActivated: root.flip(-1)}
        Shortcut {sequence: "PgDown"; onActivated: root.flip(1)}
        Shortcut {sequence: "Return"; onActivated: root.choose(root.selected)}
        Shortcut {sequence: "0"; enabled: root.state.restore; onActivated: root.execute("off")}
        Item {
            id: canvas
            anchors.centerIn: parent
            width: 1024
            height: 634
            scale: Math.min(w.width / width, w.height / height)
            Rectangle {anchors.fill: parent; color: "#18191e"}
            Image {x: 30; y: 25; width: 42; height: 42; source: "modes.svg"}
            Label {x: 86; y: 23; height: 44; text: "Frost Modes"; font.pixelSize: 28; font.weight: Font.Bold}
            Button {
                anchors.right: parent.right
                anchors.rightMargin: 30
                y: 28
                label: root.tr("Restaurar escritorio", "Restore desktop")
                enabled: root.state.restore && !root.busy
                onTap: root.execute("off")
            }
            Row {
                x: 290; y: 28; spacing: 8
                Button { label: root.tr("Imágenes","Stills"); active: !root.videos && !root.archive
                    onTap: { root.archive=false; root.videos=false; root.page=0 } }
                Button { label: root.tr("Animados","Live"); active: root.videos && !root.archive
                    onTap: { root.archive=false; root.videos=true; root.page=0 } }
            }
            Row {
                x: 30; y: 94; spacing: 16
                Repeater {
                    model: root.profiles
                    Rectangle {
                        id: card
                        required property int index
                        required property var modelData
                        readonly property bool active: root.state.mode === modelData.key
                        width: 229; height: 297; radius: 14
                        border.width: 2
                        border.color: active ? modelData.color : hover.containsMouse ? "#646872" : "#33353c"
                        color: hover.containsMouse ? "#303139" : "#23252b"
                        Crop {
                            x: 6; y: 7; width: 217; height: 212
                            url: card.modelData.cover
                            focalPoint: [0.705, 0.325, 0.33, 0.265][card.index]
                        }
                        Rectangle {
                            x: 16; y: 17; width: 27; height: 27; radius: 7
                            color: "#ce161820"
                            Label {anchors.centerIn: parent; text: card.index + 1; font.weight: Font.Medium; font.pixelSize: 13}
                        }
                        Rectangle {
                            x: 179; y: 17; width: 32; height: 32; radius: 16
                            color: card.modelData.color
                            visible: card.active
                            Label {anchors.centerIn: parent; text: "✓"; font.pixelSize: 19; font.weight: Font.Bold; color: "#15161a"}
                        }
                        Label {x: 16; y: 231; text: card.modelData.name; font.pixelSize: 19; font.weight: Font.DemiBold}
                        Rectangle {x: 17; y: 268; width: 10; height: 10; radius: 5; color: card.modelData.color}
                        Label {x: 35; y: 262; height: 22; text: card.modelData.tone; font.pixelSize: 14; color: "#bbbdc6"}
                        MouseArea {
                            id: hover
                            anchors.fill: parent
                            cursorShape: Qt.PointingHandCursor
                            hoverEnabled: true
                            onClicked: root.choose(card.index)
                        }
                        Shortcut {sequence: String(card.index + 1); onActivated: root.choose(card.index)}
                    }
                }
            }
            Label {
                x: 30; y: 410; height: 36
                font.pixelSize: 19; font.weight: Font.DemiBold
                text: root.profile.name
            }
            Label {
                x: 213; y: 410; height: 36; color: "#b3b6c1"
                text: root.archive ? root.tr("Archivos locales", "Local files") :
                    root.items.filter(i=>i.web).length + " " + root.tr("de internet", "web") + "   ·   " + root.items.filter(i=>!i.web).length + " " + root.tr("generados", "generated")
            }
            Row {
                anchors.right: parent.right; anchors.rightMargin: 30; y: 410; spacing: 10
                Button {visible: root.pages > 1; label: "‹"; onTap: root.flip(-1)}
                Label {visible: root.pages > 1; height: 36; text: (root.page+1) + " / " + root.pages}
                Button {visible: root.pages > 1; label: "›"; onTap: root.flip(1)}
                Button {
                    visible: root.profile.items.some(i=>i.archive)
                    label: root.archive ? root.tr("Colección", "Collection") : root.tr("Mis fondos", "My wallpapers")
                    onTap: {root.archive = !root.archive; root.page = 0}
                }
                Button {
                    label: root.tr("Abrir carpeta", "Open folder")
                    onTap: Qt.openUrlExternally(root.profile.folder)
                }
            }
            ListView {
                id: strip
                x: 30; y: 459; width: 964; height: 111
                orientation: ListView.Horizontal
                model: root.items.slice(root.page*5, root.page*5+5)
                spacing: 11; clip: true
                boundsBehavior: Flickable.StopAtBounds
                Timer {id: pauseWheel; interval: 240}
                WheelHandler {
                    onWheel: e => {
                        if (!pauseWheel.running && root.pages > 1) {
                            root.flip((e.angleDelta.y || e.angleDelta.x) < 0 ? 1 : -1)
                            pauseWheel.start()
                        }
                        e.accepted = true
                    }
                }
                delegate: Rectangle {
                    id: tile
                    required property var modelData
                    width: 184; height: 111; radius: 8
                    property bool chosen: root.state.mode===root.profile.key && root.state.current===modelData.n
                    border.width: 2
                    border.color: chosen ? root.accent : point.containsMouse ? "#c3c5d0" : "#363841"
                    color: "#202127"
                    Crop {x: 4; y: 4; width: 176; height: 103; url: root.posters[root.profile.key+tile.modelData.n] || tile.modelData.url}
                    Label {
                        visible: tile.modelData.ready === false && !root.posters[root.profile.key+tile.modelData.n]
                        x: 12; y: 12; width: 158; height: 34; color: root.accent
                        text: root.tr("↓  Descargar HD", "↓  Download HD")
                    }
                    Rectangle {
                        x: 4; y: 47; width: 176; height: 60
                        gradient: Gradient {
                            GradientStop {position: 0; color: "#0011151a"}
                            GradientStop {position: 1; color: "#eb101116"}
                        }
                    }
                    Label {
                        x: 12; y: 78; width: 160; height: 25; font.weight: Font.Medium; font.pixelSize: 13
                        text: (tile.modelData.live ? "▶  " : "") + tile.modelData.title
                    }
                    MouseArea {
                        id: point; anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor
                        acceptedButtons: Qt.LeftButton | Qt.RightButton
                        onClicked: mouse => {
                            if (mouse.button === Qt.LeftButton) root.pick(tile.modelData)
                            else if (tile.modelData.source) Qt.openUrlExternally(tile.modelData.source)
                        }
                        onContainsMouseChanged: {
                            if (!root.busy && !root.failed && tile.modelData.web)
                                root.notice = containsMouse ? tile.modelData.credit + "   ·   " +
                                    root.tr("Clic derecho para ver la fuente", "Right-click for source") : ""
                        }
                    }
                }
            }
            Label {
                x: 30; y: 584; width: 958; height: 30; font.pixelSize: 14
                color: root.failed ? "#ffb09e" : root.notice ? root.accent : "#a6a9b3"
                text: root.busy ? root.tr("Preparando fondo…", "Preparing wallpaper…") : root.notice ||
                      root.tr("1–4   Cambiar modo      ·      0   Restaurar escritorio      ·      Esc   Cerrar",
                              "1–4   Switch mode      ·      0   Restore desktop      ·      Esc   Close")
            }
        }
    }
}
