import QtQuick
import Quickshell
import qs
import qs.lucidui
import Quickshell.Io

Item {
    id: bar
    property var host: null
    property bool opened: false
    property string chosen: ""
    property string caption: "Elegir perfil"
    property string failure: ""
    property bool saving: false
    readonly property bool live: !!host && host.expanded && !host.inSubView
    readonly property bool activeMic: !!host && !host.micMuted
    readonly property int unit: Theme.dp(62)
    readonly property int gap: Theme.dp(8)
    readonly property var catalog: [
        ["mix","Juego + música","headphones"],["game","Juegos","sports_esports"],
        ["film","Cine","movie"],["music","Música","music_note"],
        ["night","Noche","bedtime"],["flat","Sin efectos","volume_up"]
    ]
    implicitHeight: unit + (opened ? gap + options.height : 0)
    height: implicitHeight
    onLiveChanged: {
        if (live) bar.request("status")
        else bar.opened = false
    }
    function request(id) {
        if (job.running) return
        failure = ""
        saving = id !== "status"
        job.command = ["python3", Quickshell.env("HOME") + "/.local/share/tuf-frost/panel-audio/control.py", "--accion", id]
        job.running = true
    }
    function receive(text) {
        try {
            const obj = JSON.parse(text)
            if (obj.error) { failure = obj.error; return }
            chosen = obj.key || ""
            caption = obj.name || "Elegir perfil"
            if (saving) opened = false
        } catch (e) { failure = "Comprueba el instalador" }
        finally { saving = false }
    }
    Process {
        id: job
        stdout: StdioCollector {
            onStreamFinished: bar.receive(this.text)
        }
        onExited: (code) => { if (code !== 0) { bar.saving=false; bar.failure="Revisa el estado del panel" } }
    }
    component Tap: Rectangle {
        id: btn
        property string hint
        property color normal: Theme.surfaceHigh
        property color over: Theme.surfaceHighest
        signal fired()
        radius: Theme.shapeLgInc
        color: hit.containsMouse ? over : normal
        opacity: enabled ? (hit.pressed ? 0.79 : 1) : 0.6
        activeFocusOnTab:true
        border.width:activeFocus?2:0
        border.color:Theme.primary
        Keys.onReturnPressed:fired()
        Keys.onEnterPressed:fired()
        Keys.onSpacePressed:fired()
        Accessible.role:Accessible.Button
        Accessible.name:hint
        Accessible.onPressAction:if(enabled)fired()
        MouseArea {
            id:hit
            anchors.fill:parent;hoverEnabled:true
            cursorShape:Qt.PointingHandCursor
            onClicked:btn.fired()
        }
    }
    component Label:Text {
        font.family:Theme.fontFamily
        font.pixelSize:Theme.fontTitle
        color:Theme.text
        textFormat:Text.PlainText
        elide:Text.ElideRight
        verticalAlignment:Text.AlignVCenter
    }
    Tap {
        id:mic
        width:bar.unit;height:bar.unit
        enabled:!!bar.host && !!bar.host.source && !!bar.host.source.audio
        normal:bar.activeMic ? Theme.primary : Theme.surfaceHighest
        over:bar.activeMic ? Theme.accentHover : Theme.bgBright
        hint:bar.activeMic?"Silenciar micrófono":"Activar micrófono"
        onFired:bar.host.tileAct("mic")
        Icon {
            anchors.horizontalCenter:parent.horizontalCenter
            y:Theme.dp(10);size:Theme.dp(22)
            name:bar.activeMic?"mic":"mic_off"
            color:bar.activeMic?Theme.fgPrimary:Theme.text
        }
        Label {
            anchors.horizontalCenter:parent.horizontalCenter
            y:Theme.dp(33);height:Theme.dp(20)
            text:"Mic";font.pixelSize:Theme.fontBody
            font.weight:Font.Medium
            color:bar.activeMic?Theme.fgPrimary:Theme.text
        }
    }
    Tap {
        id:selector
        x:mic.width+bar.gap
        width:Math.max(0,bar.width-x);height:bar.unit
        hint:"Perfil de audio, "+bar.caption
        onFired:{
            bar.opened=!bar.opened
            if (bar.opened) bar.request("status")
        }
        Rectangle {
            x:Theme.dp(10);anchors.verticalCenter:parent.verticalCenter
            width:Theme.dp(40);height:width;radius:width/2
            color:Theme.alpha(Theme.primary,.15)
            Icon {anchors.centerIn:parent;name:"graphic_eq";color:Theme.primary;size:Theme.dp(23)}
        }
        Label {
            x:Theme.dp(61);width:parent.width-x-Theme.dp(34)
            y:Theme.dp(9);height:Theme.dp(19)
            font.pixelSize:Theme.fontBody;color:Theme.subtext
            text:"Perfil de audio"
        }
        Label {
            x:Theme.dp(61);width:parent.width-x-Theme.dp(34)
            y:Theme.dp(27);height:Theme.dp(26)
            font.pixelSize:Theme.fontHeadline; font.weight:Font.DemiBold
            text:bar.failure || (bar.saving?"Aplicando…":bar.caption)
        }
        Icon {
            anchors.right:parent.right;anchors.rightMargin:Theme.dp(10)
            anchors.verticalCenter:parent.verticalCenter
            name:"expand_more";size:Theme.dp(21);color:Theme.subtext
            rotation:bar.opened?180:0
        }
    }
    Grid {
        id:options
        visible:bar.opened
        y:bar.unit+bar.gap
        columns:2; spacing:Theme.dp(6)
        Repeater {
            model:bar.catalog
            Tap {
                id:pick
                required property var modelData
                readonly property bool selected:bar.chosen===modelData[0]
                hint:modelData[1]
                width:Math.floor((bar.width-options.spacing)/2);height:Theme.dp(39)
                radius:Theme.dp(14)
                normal:pick.selected?Theme.primary:Theme.surfaceHigh
                over:pick.selected?Theme.accentHover:Theme.surfaceHighest
                enabled:!job.running
                onFired:bar.request(modelData[0])
                Icon {
                    x:Theme.dp(12);size:Theme.dp(18)
                    anchors.verticalCenter:parent.verticalCenter
                    color:pick.selected?Theme.fgPrimary:Theme.primary
                    name:pick.selected?"check":pick.modelData[2]
                }
                Label {
                    x:Theme.dp(37);width:parent.width-x-Theme.dp(6);height:parent.height
                    font.pixelSize:Theme.fontTitle; font.weight:Font.Medium
                    color:pick.selected?Theme.fgPrimary:Theme.text
                    text:pick.modelData[1]
                }
            }
        }
    }
}
