import QtQuick
import QtQuick.Shapes
import Quickshell
import Quickshell.Bluetooth
import Quickshell.Hyprland
import Quickshell.Io
import Quickshell.Networking
import Quickshell.Services.Pipewire
import Quickshell.Services.UPower
import Quickshell.Widgets
import qs
import qs.lucidcc
import qs.lucidui

Item {
    id: center
    required property var root
    implicitHeight: dashboard.contentHeight
    function toTop() { dashboard.contentY = 0 }
    component Caption: Text {
        color: root.paper
        font.family: Theme.fontFamily
        font.pixelSize: Theme.dp(15)
        textFormat: Text.PlainText
        elide: Text.ElideRight
        verticalAlignment: Text.AlignVCenter
    }
    component TapArea: Rectangle {
        id: targetBox
        property string label: ""
        property string glyph: ""
        property color ink: root.paper
        property color paint: "transparent"
        property int symbolSize: Theme.dp(23)
        signal tap()
        signal alternate()
        width: Theme.dp(38); height: width; radius: Theme.dp(12)
        color: pointerArea.containsMouse ? Qt.tint(paint, "#1effffff") : paint
        border.width: activeFocus ? 2 : 0
        border.color: root.paper
        opacity: !enabled ? 0.44 : pointerArea.pressed ? 0.72 : 1
        Behavior on color { ColorAnimation { duration: Theme.barMs(110) } }
        activeFocusOnTab: true
        Accessible.role: Accessible.Button
        Accessible.name: label
        Accessible.onPressAction: if (enabled) tap()
        Keys.onSpacePressed: tap()
        Keys.onReturnPressed: tap()
        Icon { anchors.centerIn: parent; visible: name !== ""; name: targetBox.glyph; size: targetBox.symbolSize; color: targetBox.ink }
        MouseArea {
            id: pointerArea
            anchors.fill: parent
            hoverEnabled: true
            cursorShape: Qt.PointingHandCursor
            acceptedButtons: Qt.LeftButton | Qt.RightButton
            onClicked: e => e.button === Qt.RightButton ? targetBox.alternate() : targetBox.tap()
        }
    }
    component Level: Item {
        id: level
        required property string kind
        readonly property bool volume: kind === "volume"
        readonly property bool micLevel: kind === "mic"
        readonly property string label: micLevel ? "Nivel del micrófono" : volume ? "Volumen" : "Brillo"
        readonly property int value: drag.pressed ? drag.live : root.sliderValue(kind)
        width: parent.width
        height: Theme.dp(46)
        enabled: micLevel ? !!(root.source && root.source.audio) : volume ? !!(root.sink && root.sink.audio) : root.maxBrightness > 0
        opacity: enabled ? 1 : 0.45
        TapArea {
            id: levelIcon
            anchors.verticalCenter: parent.verticalCenter
            glyph: root.sliderIcon(level.kind)
            label: level.micLevel ? "Silenciar o activar el micrófono" : level.volume ? "Silenciar o activar el sonido" : "Luz nocturna"
            onTap: (level.volume || level.micLevel) ? root.sliderIconClick(level.kind) : root.showView("nightlight")
            onAlternate: if (!level.micLevel) root.showView(level.volume ? "output" : "nightlight")
        }
        Caption {
            id: pct
            anchors.right: parent.right
            anchors.rightMargin: Theme.dp(3)
            height: parent.height; width: Theme.dp(51)
            horizontalAlignment: Text.AlignRight
            text: level.enabled ? level.value + "%" : "—"
            font.weight: Font.DemiBold
        }
        MouseArea {
            id: drag
            anchors { left: levelIcon.right; right: pct.left; leftMargin: Theme.dp(17); rightMargin: Theme.dp(10) }
            height: parent.height
            property int live: 0
            function moveTo(v) {
                live = Math.round(Math.max(0, Math.min(100, v)))
                if (level.micLevel) {
                    if (root.source && root.source.audio) root.source.audio.volume = live / 100
                } else root.sliderMove(level.kind, live)
            }
            preventStealing: true
            cursorShape: Qt.PointingHandCursor
            activeFocusOnTab: true
            Accessible.role: Accessible.Slider
            Accessible.name: level.label + " " + level.value + "%"
            Accessible.onIncreaseAction: moveTo(level.value + 5)
            Accessible.onDecreaseAction: moveTo(level.value - 5)
            Keys.onLeftPressed: moveTo(level.value - 5)
            Keys.onRightPressed: moveTo(level.value + 5)
            onPressed: e => moveTo(100*e.x/Math.max(1,width))
            onPositionChanged: e => { if (pressed) moveTo(100*e.x/Math.max(1,width)) }
            onWheel: e => { moveTo(level.value + Math.sign(e.angleDelta.y)*3); e.accepted = true }
            Rectangle {
                anchors.verticalCenter: parent.verticalCenter
                height: Theme.dp(6); radius: height/2; width: parent.width; color: "#36ffffff"
                Rectangle {
                    id: progress
                    width: parent.width*Math.min(1, Math.max(0, level.value/100))
                    height: parent.height; radius: height/2
                    color: root.sliderMuted(level.kind) && !drag.pressed ? "#8991a9" : root.inkAccent
                }
                Rectangle {
                    anchors.verticalCenter: parent.verticalCenter
                    x: progress.width - width/2
                    width: Theme.dp(drag.pressed ? 19 : 16); height: width; radius: width/2
                    color: progress.color; border.width: drag.activeFocus ? 2 : 1; border.color: drag.activeFocus ? root.paper : "#45ffffff"
                }
            }
        }
    }

    Rectangle {
        id: glassBase
        anchors.fill: parent
        visible: !root.showMore
        color: Theme.alpha(root.panelInk,0.86)
        topLeftRadius: Prefs.barBottom ? root.popupItem.bottomLeftRadius : root.popupItem.topLeftRadius
        topRightRadius: Prefs.barBottom ? root.popupItem.bottomRightRadius : root.popupItem.topRightRadius
        bottomLeftRadius: Prefs.barBottom ? root.popupItem.topLeftRadius : root.popupItem.bottomLeftRadius
        bottomRightRadius: Prefs.barBottom ? root.popupItem.topRightRadius : root.popupItem.bottomRightRadius
        border.width: 1; border.color: Theme.alpha(root.inkAccent,0.38)
    }
    Flickable {
        id: dashboard
        anchors.fill: parent
        visible: !root.showMore
        clip: true
        contentWidth: width
        contentHeight: hero.height + bodyColumn.implicitHeight + root.sp4
        boundsBehavior: Flickable.StopAtBounds
        flickableDirection: Flickable.VerticalFlick
        onContentHeightChanged: if (!dragging) contentY = Math.max(0,Math.min(contentY,contentHeight-height))
        Item {
            id: hero
            width: parent.width
            height: Math.round(root.panelWidth*0.48)
            Loader {
                anchors.fill: parent
                active: root.expanded
                sourceComponent: Canvas {
                    id: scenery
                    readonly property string folder: "file://" + Quickshell.env("HOME") + "/.local/share/tuf-frost/lucid-centers/"
                    readonly property url picture: Theme.frost ? Theme.characterArt : folder + (Theme.tetoMode ? "Teto.png" : "Fuji.png")
                    readonly property real tl: glassBase.topLeftRadius
                    readonly property real tr: glassBase.topRightRadius
                    onTlChanged: requestPaint()
                    onTrChanged: requestPaint()
                    onWidthChanged: requestPaint()
                    onHeightChanged: requestPaint()
                    onPictureChanged: { if (isImageLoaded(picture)) requestPaint(); else loadImage(picture) }
                    Component.onCompleted: if (!isImageLoaded(picture)) loadImage(picture)
                    onImageLoaded: requestPaint()
                    onPaint: {
                        if (width < 1 || height < 1) return
                        const c = getContext("2d")
                        c.clearRect(0,0,width,height)
                        if (!isImageLoaded(picture)) return
                        c.save()
                        c.beginPath()
                        c.moveTo(0,height); c.lineTo(0,tl); c.quadraticCurveTo(0,0,tl,0)
                        c.lineTo(width-tr,0); c.quadraticCurveTo(width,0,width,tr)
                        c.lineTo(width,height); c.closePath(); c.clip()
                        const h = width*(Theme.characterMode ? 992/1586 : 0.75)
                        c.drawImage(picture,0,(height-h)*(Theme.frost ? 0.43 : Theme.tetoMode ? 0.11 : 0.03),width,h)
                        const shade = c.createLinearGradient(0,0,width,0)
                        shade.addColorStop(0,"rgba(8,8,25,0.67)")
                        shade.addColorStop(0.58,"rgba(8,8,25,0.03)")
                        shade.addColorStop(1,"rgba(8,8,25,0.08)")
                        c.fillStyle = shade; c.fillRect(0,0,width,height)
                        const fade = c.createLinearGradient(0,0,0,height)
                        const rgb = Theme.frost ? Theme.frost.rgb : Theme.tetoMode ? "33,15,35" : "13,21,48"
                        fade.addColorStop(0,"rgba(8,8,24,0.33)")
                        fade.addColorStop(0.41,"rgba(8,8,24,0)")
                        fade.addColorStop(0.65,"rgba("+rgb+",0)")
                        fade.addColorStop(1,"rgba("+rgb+",1)")
                        c.fillStyle = fade; c.fillRect(0,0,width,height)
                        c.restore()
                    }
                }
            }
            Caption {
                x: Theme.dp(24); y: Theme.dp(29)
                text: "Controles"; font.pixelSize: Theme.dp(26); font.weight: Font.Bold
            }
            Row {
                anchors.right: parent.right; anchors.rightMargin: Theme.dp(15); y: Theme.dp(24)
                spacing: Theme.dp(5)
                TapArea { paint: "#49070c21"; glyph: "settings"; label: "Ajustes"; onTap: root.headerAct("settings") }
                TapArea { paint: "#49070c21"; glyph: "power_settings_new"; label: "Energía y sesión"; onTap: root.headerAct("power") }
            }
            TapArea {
                x: Theme.dp(17); y: Theme.dp(62)
                width: Math.min(parent.width - x*2,energyRow.implicitWidth + Theme.dp(16)); height: Theme.dp(34)
                label: "Batería y perfil de energía"
                onTap: root.showView("profile")
                Row {
                    id: energyRow
                    anchors.verticalCenter: parent.verticalCenter; x: Theme.dp(7); spacing: Theme.dp(8)
                    Icon {
                        anchors.verticalCenter: parent.verticalCenter
                        name: root.batteryPresent ? (root.batteryCharging ? "battery_charging_full" : "battery_5_bar") : Power.symbol(Power.profile)
                        size: Theme.dp(21); color: root.paper; rotation: root.batteryPresent ? 90 : 0
                    }
                    Caption {
                        anchors.verticalCenter: parent.verticalCenter
                        text: (root.batteryPresent ? root.batteryPercent + "%  ·  " : "") +
                              (Power.profile === PowerProfile.Balanced ? "Equilibrado" : Power.profile === PowerProfile.Performance ? "Rendimiento" : "Ahorro")
                        font.weight: Font.Medium
                    }
                }
            }
        }
        Column {
            id: bodyColumn
            y: hero.height
            x: root.panelPad; width: root.contentWidth
            spacing: Theme.dp(15)
            Row {
                width: parent.width; spacing: Theme.dp(10)
                Repeater {
                    model: ["wifi", "bluetooth"]
                    Rectangle {
                        id: radio
                        required property string modelData
                        readonly property bool wifi: modelData === "wifi"
                        readonly property bool selected: wifi ? Networking.wifiEnabled : root.btEnabled
                        readonly property color tint: selected ? root.onAccent : root.paper
                        width: (parent.width-parent.spacing)/2; height: Theme.dp(68); radius: Theme.dp(16)
                        color: selected ? root.inkAccent : "#1dffffff"
                        border.width: 1; border.color: "#20ffffff"
                        Behavior on color { ColorAnimation { duration: Theme.barMs(160) } }
                        TapArea {
                            id: toggle
                            anchors.verticalCenter: parent.verticalCenter; x: Theme.dp(4)
                            width: Theme.dp(42); height: width
                            glyph: radio.wifi ? "wifi" : "bluetooth"; symbolSize: Theme.dp(28); ink: radio.tint
                            label: (radio.selected ? "Desactivar " : "Activar ") + (radio.wifi ? "Wi-Fi" : "Bluetooth")
                            onTap: root.tileAct(radio.modelData)
                            onAlternate: root.showView(radio.modelData)
                        }
                        TapArea {
                            anchors.left: toggle.right; anchors.right: parent.right; height: parent.height
                            label: radio.wifi ? "Redes" : "Dispositivos Bluetooth"
                            onTap: root.showView(radio.modelData)
                            onAlternate: root.tileAct(radio.modelData)
                            Caption {
                                x: Theme.dp(2); height: parent.height; width: parent.width - Theme.dp(31)
                                text: radio.wifi ? "Wi-Fi" : "Bluetooth"; color: radio.tint
                                font.pixelSize: Theme.dp(18); font.weight: Font.Bold
                                fontSizeMode: Text.HorizontalFit; minimumPixelSize: Theme.dp(12)
                            }
                            Icon { anchors.right: parent.right; anchors.rightMargin: Theme.dp(8); anchors.verticalCenter: parent.verticalCenter; name: "chevron_right"; size: Theme.dp(20); color: radio.tint }
                        }
                    }
                }
            }
            Column {
                width: parent.width; spacing: Theme.dp(12)
                Level { kind: "brightness"; visible: root.maxBrightness > 0 }
                Level { kind: "volume" }
            }
            Row {
                width: parent.width
                Repeater {
                    model: [["dnd","Silencio","dark_mode"],["mic","Micrófono",root.micMuted ? "mic_off" : "mic"],["capture","Captura","photo_camera"],["more","Más","grid_view"]]
                    Item {
                        id: quick
                        required property var modelData
                        readonly property string key: modelData[0]
                        readonly property bool checked: key === "dnd" ? root.dndOn : key === "mic" && !root.micMuted
                        width: parent.width/4; height: Theme.dp(86)
                        TapArea {
                            anchors.horizontalCenter: parent.horizontalCenter
                            width: Math.min(parent.width-Theme.dp(8),Theme.dp(69)); height: Theme.dp(59); radius: Theme.dp(16)
                            label: quick.key === "dnd" ? "No molestar" : quick.modelData[1]
                            glyph: quick.modelData[2]; symbolSize: Theme.dp(25)
                            ink: quick.checked ? root.onAccent : root.paper
                            paint: quick.checked ? root.inkAccent : "#19ffffff"
                            border.width: 1; border.color: activeFocus ? root.paper : "#1affffff"
                            enabled: quick.key !== "mic" || !!(root.source && root.source.audio)
                            onTap: quick.key === "more" ? root.changePage(true) : root.tileAct(quick.key)
                        }
                        Caption {
                            anchors.bottom: parent.bottom; width: parent.width
                            horizontalAlignment: Text.AlignHCenter
                            text: quick.modelData[1]; font.pixelSize: Theme.dp(14)
                        }
                    }
                }
            }
            // Show the expanded rows even on a short display.
            Connections {
                target: bar
                function onPageChanged() {
                    if (bar.live) fitProfiles.restart()
                }
            }
            Timer {
                id: fitProfiles
                interval: Theme.barMs(230)
                onTriggered: {
                    if (!bar.live || dashboard.dragging) return
                    const overflow = Math.max(0,dashboard.contentHeight-dashboard.height)
                    const top = bodyColumn.y + bar.y - root.sp3
                    reveal.to = bar.page < 0 ? 0 : Math.min(overflow,Math.max(0,top))
                    reveal.restart()
                }
            }
            NumberAnimation {
                id: reveal
                target: dashboard; property: "contentY"
                duration: Theme.barMs(180); easing.type: Easing.OutCubic
            }
            Rectangle { width: parent.width; height: 1; color: "#35ffffff" }
                Item {
                    id:bar
                    property var host:root
                    width:parent.width
                    property int page:-1
                    property int first:0
                    property bool showGain: false
                    readonly property var d:FrostState.snapshot
                    readonly property var cfg:d.cfg||({})
                    readonly property bool live:!!host && host.expanded && !host.inSubView && !host.showMore
                    readonly property bool movie:["here","tv","local"].includes(d.mode)
                    readonly property bool mic:!!host&&!host.micMuted
                    readonly property var inputs:d.mixer||[]
                    readonly property int gap:Theme.dp(7)
                    readonly property int half:Math.floor((width-gap)/2)
                    readonly property int third:Math.floor((width-gap*2)/3)
                    readonly property var profiles:[["mix","Juego + música","headphones"],["game","Juegos","sports_esports"],["speech","Series · laptop","movie"],["film","Cine","videocam"],["music","Música","music_note"],["phones","Audífonos","headphones"],["night","Noche","nightlight"],["flat","Sin efectos","volume_up"]]
                    function send(k,v){FrostState.send(k,v)}
                    function toggle(i){page=page===i?-1:i}
                    onLiveChanged: if (!live) { page=-1; showGain=false }
                    Timer {interval:6400;running:bar.live;repeat:true;triggeredOnStart:true;onTriggered:bar.send("panel","1")}
                    implicitHeight:body.implicitHeight
                    height:implicitHeight
                    component Txt: Text {
                        textFormat:Text.PlainText;elide:Text.ElideRight;verticalAlignment:Text.AlignVCenter
                        font.family:Theme.fontFamily;font.pixelSize:Theme.fontTitle;color:root.paper
                    }
                    component Chip:Rectangle {
                        id:b
                        property string title:""
                        property string icon:""
                        property bool chosen:false

                        property bool small:false
                        signal tap()
                        height:Theme.dp(38);radius:Theme.dp(14)
                        color:chosen?(mouse.containsMouse?Qt.lighter(root.inkAccent,1.09):root.inkAccent):(mouse.containsMouse?"#38ffffff":"#16ffffff")
                        opacity:enabled?(mouse.pressed ? 0.75 : 1):.46
                        Behavior on color{ColorAnimation{duration:Theme.barMs(135)}}
                        activeFocusOnTab:true
                        Accessible.role:Accessible.Button;Accessible.name:title
                        Accessible.onPressAction:if(enabled)tap()
                        Keys.onReturnPressed:tap()
                        Keys.onSpacePressed:tap()
                        border.width:activeFocus?2:0;border.color:root.inkAccent
                        Icon {
                            x:Theme.dp(11);anchors.verticalCenter:parent.verticalCenter;size:Theme.dp(18)
                            visible:b.icon!=="";name:b.icon;color:b.chosen?root.onAccent:root.inkAccent
                        }
                        Txt{
                            x:b.icon?Theme.dp(35):Theme.dp(4);height:parent.height
                            width:Math.max(0,parent.width-x-Theme.dp(b.icon?8:4))
                            text:b.title;horizontalAlignment:b.icon?Text.AlignLeft:Text.AlignHCenter
                            color:b.chosen?root.onAccent:root.paper;font.weight:Font.Medium
                            font.pixelSize:b.small?Theme.fontBody:Theme.fontTitle
                        }
                        MouseArea{id:mouse;anchors.fill:parent;hoverEnabled:true;cursorShape:Qt.PointingHandCursor;onClicked:b.tap()}
                    }
                    component Info: Rectangle {
                        property string lead:""
                        property string valueText:""
                        width:bar.width;height:Theme.dp(36);radius:Theme.dp(13);color:"#16ffffff"
                        Txt{x:Theme.dp(12);width:parent.width*.4;height:parent.height;text:parent.lead;color:"#dcdcec"}
                        Txt{anchors.right:parent.right;anchors.rightMargin:Theme.dp(12);width:parent.width*.55;height:parent.height;text:parent.valueText;horizontalAlignment:Text.AlignRight;font.weight:Font.Medium}
                    }
                    component Switcher:Chip {
                        property string option:""
                        width:bar.half;chosen:!!bar.cfg[option]
                        icon:chosen?"check":"tune";onTap:bar.send("toggle",option)
                    }
                    Column {
                        id:body;width:parent.width;spacing:bar.gap
                        Rectangle {
                            id: micBox
                            visible: !!bar.d.voice
                            width: parent.width
                            height: Theme.dp(44) + (bar.showGain ? micGain.height : 0)
                            color: "#12ffffff"; radius: Theme.dp(14)
                            readonly property string stateKey: FrostState.ready ? (bar.d.voice || "") : "offline"
                            readonly property string detail: {
                                if (stateKey === "bypass") return "Omisión global"
                                if (stateKey === "offline") return "Sin conexión"
                                if (stateKey === "custom") return "Personalizado"
                                if (!root.source || !root.source.audio) return "Sin entrada"
                                return root.micMuted ? "Silenciado" : root.micPercent + " %"
                            }
                            TapArea {
                                width: parent.width - micModes.width - Theme.dp(5); height: Theme.dp(44)
                                label: "Nivel de micrófono · " + micBox.detail
                                onTap: bar.showGain = !bar.showGain
                                Icon { x: Theme.dp(10); anchors.verticalCenter: parent.verticalCenter; name: root.micMuted ? "mic_off" : "mic"; size: Theme.dp(20); color: root.inkAccent }
                                Column {
                                    x: Theme.dp(36); width: Math.max(0,parent.width - x - Theme.dp(21)); anchors.verticalCenter: parent.verticalCenter
                                    Caption { width: parent.width; text: "Micrófono"; font.pixelSize: Theme.dp(13); font.weight: Font.DemiBold }
                                    Caption { width: parent.width; text: micBox.detail; font.pixelSize: Theme.dp(11); color: "#cfffffff" }
                                }
                                Icon { anchors.right: parent.right; anchors.verticalCenter: parent.verticalCenter; name: bar.showGain ? "expand_less" : "expand_more"; size: Theme.dp(18); color: root.paper }
                            }
                            Row {
                                id: micModes
                                anchors.right: parent.right; anchors.rightMargin: Theme.dp(5)
                                y: Theme.dp(5); spacing: Theme.dp(4)
                                Repeater {
                                    model: [["direct","Directo"],["clean","Voz A16"]]
                                    Chip {
                                        required property var modelData
                                        title: modelData[1]; chosen: micBox.stateKey === modelData[0]
                                        width: Math.floor(micBox.width * .243); height: Theme.dp(34)
                                        small: true
                                        enabled: FrostState.ready && micBox.stateKey !== "bypass"
                                        Accessible.checkable: true
                                        Accessible.checked: chosen
                                        onTap: bar.send("voice",modelData[0])
                                    }
                                }
                            }
                            Level { id: micGain; y: Theme.dp(44); visible: bar.showGain; kind: "mic" }
                        }
                        TapArea {
                            id: chooseProfile
                            width: parent.width; height: Theme.dp(48)
                            label: "Perfiles de audio y mezclador"
                            onTap: bar.page = bar.page < 0 ? 0 : -1
                            onAlternate: root.showView("output")
                            Icon { x: Theme.dp(9); anchors.verticalCenter: parent.verticalCenter; name: "headphones"; size: Theme.dp(25); color: root.paper }
                            Caption {
                                x: Theme.dp(50); width: parent.width - x - Theme.dp(40); height: parent.height
                                font.pixelSize: Theme.dp(18); font.weight: Font.DemiBold
                                text: FrostState.ready ? (bar.d.audio || "Elegir perfil") : "Perfiles de audio"
                            }
                            Icon {
                                anchors.right: parent.right; anchors.rightMargin: Theme.dp(8); anchors.verticalCenter: parent.verticalCenter
                                name: "expand_more"; size: Theme.dp(22); color: root.paper; rotation: bar.page >= 0 ? 180 : 0
                                Behavior on rotation { NumberAnimation { duration: Theme.barMs(150) } }
                            }
                        }
                        Rectangle {
                            width: parent.width; height: Theme.dp(42); radius: Theme.dp(13)
                            color: "#15ffffff"; border.width: 1; border.color: "#1bffffff"
                            Row {
                                anchors.fill: parent; anchors.margins: Theme.dp(4)
                                Repeater {
                                    model: ["Normal", "Juego", "Cine"]
                                    TapArea {
                                        id: modeBox
                                        required property string modelData
                                        required property int index
                                        readonly property bool selected: FrostState.ready && (bar.movie ? index === 2 : bar.d.mode === "game" ? index === 1 : index === 0)
                                        width: parent.width/3; height: parent.height; radius: Theme.dp(10)
                                        label: modelData
                                        enabled: FrostState.ready && (!bar.d.session || index === 2)
                                        paint: selected ? Theme.alpha(root.inkAccent,0.44) : "transparent"
                                        onTap: {
                                            if (index === 2) {
                                                if (!bar.movie) bar.send("mode","here")
                                                bar.page = bar.page === 1 ? -1 : 1
                                            } else {
                                                if (!selected) bar.send("mode", index === 1 ? "game" : "back")
                                                bar.page = -1
                                            }
                                        }
                                        Caption { anchors.centerIn: parent; text: modeBox.modelData; font.weight: modeBox.selected ? Font.Bold : Font.Medium }
                                    }
                                }
                            }
                        }
                        Chip {
                            visible: bar.page === 0
                            width: parent.width; icon: "volume_up"
                            title: "Salida · " + (bar.d.destination || "Dispositivos")
                            onTap: root.showView("output")
                        }
                        Txt {
                            width:parent.width;visible:text!=="";wrapMode:Text.Wrap;maximumLineCount:3;color:root.inkAccent
                            font.pixelSize:Theme.fontBody;text:bar.d.warn||""
                        }
                        Row {
                            visible:bar.page>=0;width:parent.width;spacing:Theme.dp(3)
                            Repeater{
                                model:["Audio","Video","Mezcla","Equipo","Auto"]
                                Chip{
                                    required property int index
                                    required property string modelData
                                    width:Math.floor((bar.width-Theme.dp(12))/5);height:Theme.dp(31)
                                    title:modelData;chosen:bar.page===index;small:true
                                    onTap:bar.toggle(index)
                                }
                            }
                        }
                        Grid {
                            visible:bar.page===0;columns:2;spacing:bar.gap
                            Repeater{
                                model:bar.profiles
                                Chip {
                                    required property var modelData
                                    width:bar.half;chosen:bar.d.profile===modelData[0]
                                    icon:chosen?"check":modelData[2];title:modelData[1]
                                    onTap:{bar.send("audio",modelData[0]);bar.page=-1}
                                }
                            }
                        }
                        Column {
                            width:parent.width;visible:bar.page===1;spacing:bar.gap
                            Info{lead:"Streaming";valueText:bar.movie?(bar.d.destination+(bar.d.codec&&bar.d.destination==="HDMI"?" · "+bar.d.codec:"")):"Elige dónde escuchar"}
                            Row {
                                spacing:bar.gap
                                Chip{width:bar.half;title:"Laptop";icon:"desktop_windows";chosen:bar.d.mode==="local";enabled:!!bar.d.local;onTap:bar.send("mode","local")}
                                Chip{width:bar.half;title:"TV por HDMI";icon:"tv";chosen:bar.d.mode==="tv";enabled:!!bar.d.tv;onTap:bar.send("mode","tv")}
                            }
                            Row {
                                spacing:bar.gap
                                Chip{width:bar.half;title:"Salida actual";icon:"headphones";chosen:bar.d.mode==="here";onTap:bar.send("mode","here")}
                                Chip{width:bar.half;title:"Abrir película";icon:"folder";enabled:!bar.d.session;onTap:bar.send("file",bar.movie?bar.d.mode:"here")}
                            }
                            Row {
                                spacing:bar.gap
                                Switcher{title:"Ajustar Hz · mpv";option:"cadence"}
                                Chip{width:bar.half;title:"Salir de video";icon:"close";enabled:bar.movie&&!bar.d.session;onTap:bar.send("mode","back")}
                            }
                            Txt{width:parent.width;wrapMode:Text.Wrap;color:"#dcdcec";font.pixelSize:Theme.fontBody
                                text:bar.d.session?"Cierra mpv para regresar al modo anterior.":bar.d.mode==="tv"?"El sonido de la TV depende del formato que envíe la app.":"Laptop usa las bocinas internas. Para audífonos, elige Salida actual."}
                        }
                        Column {
                            visible:bar.page===2;width:parent.width;spacing:bar.gap
                            Info{lead:"Volumen";valueText:bar.inputs.length?"Por aplicación":"Sin reproducción"}
                            Repeater {
                                model:bar.inputs.slice(bar.first,bar.first+4)
                                Rectangle {
                                    id:track
                                    required property var modelData
                                    width:bar.width;height:Theme.dp(34);radius:Theme.dp(13);color:"#16ffffff";clip:true
                                    property int percent:drag.pressed?Math.round(100*Math.min(1,Math.max(0,drag.mouseX/width))):modelData.vol
                                    Rectangle{height:parent.height;width:Math.min(1,track.percent/100)*parent.width;radius:parent.radius;color:Theme.alpha(root.inkAccent,.3)}
                                    Txt{x:Theme.dp(12);width:parent.width-Theme.dp(85);height:parent.height;text:track.modelData.name}
                                    Txt{anchors.right:parent.right;anchors.rightMargin:Theme.dp(12);height:parent.height;text:track.percent+" %"}
                                    MouseArea{id:drag;anchors.fill:parent;cursorShape:Qt.PointingHandCursor
                                        onReleased:e=>bar.send("volume",track.modelData.id+":"+track.modelData.serial+":"+Math.round(100*Math.min(1,Math.max(0,e.x/width))))}
                                }
                            }
                            Row{spacing:bar.gap
                                Switcher{option:"remember";title:"Guardar volumen"}
                                Chip{width:bar.half;title:bar.inputs.length>4?"Más aplicaciones":"Perfiles de audio";icon:"chevron_right"
                                     onTap:if(bar.inputs.length>4)bar.first=(bar.first+4>=bar.inputs.length?0:bar.first+4);else bar.page=0}
                            }
                        }
                        Column {
                            width:parent.width;visible:bar.page===3;spacing:bar.gap
                            Info{lead:"GPU";valueText:bar.d.gpu||"Sin lectura"}
                            Info{lead:"Batería";valueText:(bar.d.connected?"Conectada":"En batería")+(bar.d.charge?" · límite "+bar.d.charge+" %":"")}
                            Row {spacing:bar.gap
                                Repeater {model:[["power-saver","Silencioso"],["balanced","Equilibrado"],["performance","Rendimiento"]]
                                    Chip{required property var modelData;width:bar.third;small:true
                                         title:modelData[1];chosen:bar.d.power===modelData[0];onTap:bar.send("power",modelData[0])}
                                }
                            }
                            Row{spacing:bar.gap
                                Switcher{title:"Clase silenciosa";option:"quiet"}
                                Switcher{title:"60 / 144 Hz";option:"hz"}
                            }
                            Row{spacing:bar.gap
                                Chip{width:bar.half;title:"Respaldar";icon:"shield";onTap:bar.send("backup","1")}
                                Switcher{title:"Isla dinámica";option:"island"}
                            }
                        }
                        Column {
                            visible:bar.page===4;width:parent.width;spacing:bar.gap
                            Info{lead:"Modo activo";valueText:bar.d.title||"Escritorio"}
                            Row{spacing:bar.gap
                                Chip{width:bar.half;chosen:bar.d.choice==="auto";title:"Automático";icon:"auto_awesome";onTap:bar.send("mode","auto")}
                                Chip{width:bar.half;chosen:bar.d.choice==="off";title:"Manual";icon:"tune";onTap:bar.send("mode","off")}
                            }
                            Grid{columns:2;spacing:bar.gap
                                Switcher{title:"Juegos";option:"gaming"}
                                Switcher{title:"Series y cine";option:"films"}
                                Switcher{title:"Apps de música";option:"apps"}
                                Switcher{title:"Guardar volumen";option:"remember"}
                            }
                            Txt{width:parent.width;wrapMode:Text.Wrap;color:"#dcdcec";font.pixelSize:Theme.fontBody
                                text:"En automático, los juegos tienen prioridad sobre el video y la música."}
                        }
                    }
                }

            Rectangle {
                width: parent.width; height: Theme.dp(94); radius: Theme.dp(18)
                color: "#14ffffff"; border.color: "#24ffffff"; border.width: 1
                visible: root.mediaUp
                TapArea {
                    anchors.left: parent.left; anchors.right: transport.left; height: parent.height
                    label: "Abrir reproductor"
                    onTap: root.mediaOpen()
                    Item {
                        id: sleeve
                        width: Theme.dp(66); height: width; clip: true
                        x: Theme.dp(13); anchors.verticalCenter: parent.verticalCenter
                        Rectangle { anchors.fill: parent; color: "#24ffffff"; radius: Theme.dp(12) }
                        ClippingRectangle { id: roundedCover; anchors.fill: parent; color: "transparent"; radius: Theme.dp(12); visible: GraphicsInfo.api !== GraphicsInfo.Software }
                        Icon { anchors.centerIn: parent; name: "music_note"; color: root.paper; visible: cover.status !== Image.Ready }
                        Image { id: cover; parent: roundedCover.visible ? roundedCover : sleeve; anchors.fill: parent; source: root.mediaUp ? root.mediaArt : ""; fillMode: Image.PreserveAspectCrop; asynchronous: true; sourceSize.width: 196 }
                    }
                    Column {
                        anchors.left: sleeve.right; anchors.leftMargin: Theme.dp(12); anchors.right: parent.right
                        anchors.verticalCenter: parent.verticalCenter; spacing: Theme.dp(4)
                        Caption { width: parent.width; text: root.mediaTitle; font.pixelSize: Theme.dp(16); font.weight: Font.Bold }
                        Caption { width: parent.width; text: root.mediaArtist; color: "#d0d0e4"; visible: text !== "" }
                    }
                }
                Row {
                    id: transport
                    anchors.right: parent.right; anchors.rightMargin: Theme.dp(10); anchors.verticalCenter: parent.verticalCenter
                    spacing: Theme.dp(3)
                    TapArea { anchors.verticalCenter: parent.verticalCenter; glyph: "skip_previous"; label: "Anterior"; enabled: !!root.mprisPlayer && root.mprisPlayer.canGoPrevious; onTap: root.mediaPrev() }
                    TapArea { width: Theme.dp(44); radius: width/2; glyph: root.mediaPlaying ? "pause" : "play_arrow"; label: root.mediaPlaying ? "Pausar" : "Reproducir"; paint: root.inkAccent; ink: root.onAccent; enabled: !!root.mprisPlayer && root.mprisPlayer.canTogglePlaying; onTap: root.mediaToggle() }
                    TapArea { anchors.verticalCenter: parent.verticalCenter; glyph: "skip_next"; label: "Siguiente"; enabled: !!root.mprisPlayer && root.mprisPlayer.canGoNext; onTap: root.mediaNext() }
                }
            }
        }
    }

}
