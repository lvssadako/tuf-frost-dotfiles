import QtQuick

// The frame and icons only repaint on theme changes. Only the trace follows
// the sampler. The whole surface, including the portrait, is click-through.
Item {
    id: card
    property bool teto: false
    property var profile:null
    property var dataPoint: ({})
    readonly property var m: dataPoint
    readonly property color accent: profile ? profile.accent : teto ? "#ff668f" : "#38defa"
    readonly property color divider: Qt.alpha(accent, 0.54)
    readonly property int inset: teto ? 38 : 2
    width: 960
    height: inset + (teto ? 82 : 74)

    function val(n, unit = "") {
        return Number.isFinite(n) ? String(n) + unit : "—"
    }
    component Label: Text {
        color: "#f7f5fa"
        font.family: "Noto Sans"
        font.pixelSize: 16
        font.weight: Font.DemiBold
        font.features: { "tnum": 1 }
        textFormat: Text.PlainText
        verticalAlignment: Text.AlignVCenter
        horizontalAlignment: Text.AlignHCenter
        fontSizeMode: Text.HorizontalFit
        minimumPixelSize: 10
        maximumLineCount: 1
    }

    // Teto's part of the border follows her shoulders and belt. The portrait
    // can extend upwards without covering the numeric columns.
    Canvas {
        anchors.fill: parent
        property bool portrait: card.teto
        property var palette: card.profile
        onPaletteChanged: requestPaint()
        onPortraitChanged: requestPaint()
        onPaint: {
            const c = getContext("2d")
            c.clearRect(0,0,width,height)
            const y = card.inset
            const ink = c.createLinearGradient(0,y,0,y+72)
            ink.addColorStop(0,palette ? Qt.alpha(palette.surface,0.94).toString() : portrait ? "rgba(39,11,26,0.94)" : "rgba(15,29,48,0.94)")
            ink.addColorStop(1,palette ? Qt.alpha(palette.bg,0.95).toString() : portrait ? "rgba(14,4,14,0.95)" : "rgba(6,14,26,0.95)")
            c.save()
            c.translate(0,y)
            c.beginPath()
            if (portrait) {
                c.moveTo(2,28)
                c.bezierCurveTo(2,7,16,-5,36,-5)
                c.lineTo(68,-5)
                c.bezierCurveTo(83,-5,88,1,102,1)
            } else {
                c.moveTo(2,18)
                c.quadraticCurveTo(2,1,19,1)
            }
            c.lineTo(941,1)
            c.quadraticCurveTo(958,1,958,18)
            c.lineTo(958,54)
            c.quadraticCurveTo(958,71,941,71)
            if (portrait) {
                c.lineTo(105,71)
                c.bezierCurveTo(89,71,88,79,69,79)
                c.lineTo(34,79)
                c.bezierCurveTo(14,79,2,66,2,48)
            } else {
                c.lineTo(19,71)
                c.quadraticCurveTo(2,71,2,54)
            }
            c.closePath()
            c.fillStyle = ink
            c.fill()
            c.lineWidth = portrait ? 1.6 : 1.2
            c.strokeStyle = palette ? palette.accent : portrait ? "#ec648d" : "#83c9e9"
            c.stroke()
            c.restore()
        }
    }

    Image {
        visible: !card.teto
        source: "Fuji.png"
        x: 14; y: card.inset + 17; width: 66; height: 38
        fillMode: Image.PreserveAspectFit
        smooth: true
    }
    Item {
        x: 9; width: 88; height: 116
        clip: true
        visible: card.teto
        Image {
            source: card.profile ? "FrostPortraits.png" : "Teto.png"
            sourceClipRect:card.profile ? Qt.rect(card.profile.slot*256,0,256,384) : Qt.rect(0,0,0,0)
            sourceSize.width:card.profile ? 768 : -1
            sourceSize.height: 384
            width: 84; height: 126; x: 2
            smooth: true; mipmap: true
        }
    }
    Item {
        y: card.inset
        width: parent.width; height: 72
        Repeater {
            model: [220,304,448,592,713,814]
            Rectangle {
                required property int modelData
                x: modelData; y: 12
                width: 1; height: 48
                color: card.divider
            }
        }
        Row {
            x: 88 + (129 - width)/2
            height: 72; spacing: 6
            Label {
                width: Math.min(83, implicitWidth)
                height: 70
                font.pixelSize: 40; font.weight: Font.Black
                color: card.accent
                text: card.val(card.m.fps)
            }
            Label { y: 28; height: 30; font.pixelSize: 18; text: "FPS" }
        }
        Label { x: 224; y: 7; width: 76; height: 22; font.pixelSize: 14; text: "1% LOW" }
        Label { x: 224; y: 28; width: 76; height: 38; font.pixelSize: 26; font.bold: true; text: card.val(card.m.low) }

        Repeater {
            model: ["GPU","CPU"]
            Item {
                id: chip
                required property int index
                required property string modelData
                readonly property bool gpu: index === 0
                x: 305 + index * 144; width: 143; height: 72
                Row {
                    y: 8; height: 25; spacing: 8
                    anchors.horizontalCenter: parent.horizontalCenter
                    Canvas {
                        width: chip.gpu ? 35 : 24; height: 24
                        property color stroke: card.accent
                        onStrokeChanged: requestPaint()
                        onPaint: {
                            const c = getContext("2d")
                            c.clearRect(0,0,width,height)
                            c.strokeStyle = stroke
                            c.lineWidth = 1.5; c.lineJoin = "round"; c.lineCap = "round"
                            function seg(x,y,a,b) {
                                c.beginPath(); c.moveTo(x,y); c.lineTo(a,b); c.stroke()
                            }
                            if (chip.gpu) {
                                c.strokeRect(3,4,30,16)
                                seg(1,3,1,21); seg(6,22,14,22)
                                for (const x of [11,25]) {
                                    c.beginPath(); c.arc(x,12,5.4,0,Math.PI*2); c.stroke()
                                    for (let i=0;i<5;i++)
                                        seg(x,12,x+4*Math.cos(i*1.257),12+4*Math.sin(i*1.257))
                                }
                            } else {
                                c.strokeRect(4,4,16,16); c.strokeRect(8,8,8,8)
                                for (let a=6;a<=18;a+=4) {
                                    seg(a,1,a,4); seg(a,20,a,23); seg(1,a,4,a); seg(20,a,23,a)
                                }
                            }
                        }
                    }
                    Label { height: 24; font.pixelSize: 17; font.bold: true; text: chip.modelData }
                }
                Label {
                    x: 5; width: 133; y: 35; height: 28
                    text: card.val(chip.gpu ? card.m.gpu : card.m.cpu,"%") + "   "
                        + card.val(chip.gpu ? card.m.gpuTemp : card.m.cpuTemp,"°C")
                }
            }
        }
        Label { x: 593; width: 120; y: 8; height: 24; text: "VRAM" }
        Label {
            x: 599; width: 108; y: 35; height: 28
            text: Number.isFinite(card.m.vram) ? card.val(card.m.vram) +
                (Number.isFinite(card.m.capacity) ? " / " + card.val(card.m.capacity) : "") + " GB" : "—"
        }
        Label { x: 714; width: 100; y: 8; height: 24; text: "RAM" }
        Label { x: 719; width: 90; y: 35; height: 28; text: card.val(card.m.ram," GB") }

        Canvas {
            x: 825; y: 16; width: 75; height: 40
            property var values: card.m.graph || []
            property color tint: card.accent
            onValuesChanged: requestPaint()
            onTintChanged: requestPaint()
            onPaint: {
                const c = getContext("2d")
                c.clearRect(0,0,width,height)
                if (values.length < 2) return
                const max = Math.max(16.67,...values)
                c.beginPath()
                for (let i=0;i<values.length;i++) {
                    const x=i*width/(values.length-1), y=height-3-values[i]*(height-6)/max
                    if (i) c.lineTo(x,y)
                    else c.moveTo(x,y)
                }
                c.strokeStyle=tint; c.lineWidth=1.45; c.lineJoin="round"; c.stroke()
                c.lineTo(width,height); c.lineTo(0,height); c.closePath()
                const fade=c.createLinearGradient(0,0,0,height)
                fade.addColorStop(0,Qt.alpha(tint,.54)); fade.addColorStop(1,Qt.alpha(tint,0))
                c.fillStyle=fade; c.fill()
            }
        }
        Label { x: 904; width: 46; height: 72; text: card.val(card.m.ms," ms") }
    }
}
