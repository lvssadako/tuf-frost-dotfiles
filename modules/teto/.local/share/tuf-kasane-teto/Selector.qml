import QtQuick
import QtQuick.Window
import Quickshell
import Quickshell.Io
import Quickshell.Widgets

ShellRoot {
    id: root
    readonly property var catalog: JSON.parse(Quickshell.env("TETO_CATALOG"))
    property var info: JSON.parse(Quickshell.env("TETO_INITIAL"))
    readonly property string app: Quickshell.env("TETO_APP")
    property int filter: 0
    property string error: ""
    property string result: ""
    readonly property var entries: {
        const order = [9,10,11,12,13,14,15,8,0,1,2,3,4,5,6,7]
        return order.filter(i => catalog[i].available !== false).filter(i => root.filter === 0 || (root.filter === 1 ? i >= 8 : root.filter === 2 ? !catalog[i].time : !!catalog[i].time))
    }
    function run(arg) {
        if (process.running) return
        error = ""; result = ""
        process.command = ["/usr/bin/python3", app + "/teto.py", arg]
        process.running = true
    }
    Process {
        id: process
        stdout: StdioCollector {
            onStreamFinished: if (text.trim()) {
                root.info = JSON.parse(text)
                root.result = root.info.active ? "Fondo aplicado" : "Escritorio restaurado"
            }
        }
        stderr: StdioCollector {
            onStreamFinished: if (text.trim()) root.error = text.trim()
        }
    }
    component Label: Text {
        font.family: "Noto Sans"
        font.pixelSize: 14
        color: "#fff4f6"
        elide: Text.ElideRight
        textFormat: Text.PlainText
    }
    component Btn: Rectangle {
        id: b
        required property string caption
        property bool primary: false
        property bool selected: false
        signal pressed()
        height: primary ? 44 : 36
        width: t.implicitWidth + (primary ? 40 : 28)
        radius: 11
        color: primary ? (hit.containsMouse ? "#ff9cb1":"#ff7792") : selected ? "#562437" : hit.containsMouse ? "#392032" : "#241725"
        border.color: activeFocus ? "#fff6fe" : selected ? "#aa516d" : primary ? "transparent" : "#483143"
        opacity: enabled ? 1 : 0.46
        activeFocusOnTab: true
        Label { id:t; text:b.caption; anchors.centerIn:parent; font.pixelSize:b.primary?14:13; font.weight:Font.DemiBold; color:b.primary?"#350c1b":b.selected?"#ffafbd":"#f5dfe7" }
        MouseArea {id:hit;anchors.fill:parent;hoverEnabled:true;cursorShape:Qt.PointingHandCursor;onClicked:b.pressed()}
        Keys.onSpacePressed: pressed()
        Keys.onReturnPressed: pressed()
    }
    Window {
        id: win
        visible: true
        title: "Kasane Teto · Galería"
        width: Math.min(1090, Screen.width-54)
        height: Math.min(795, Screen.height-66)
        minimumWidth: 690
        minimumHeight: 500
        color: "#160f19"
        onClosing: Qt.quit()
        Shortcut {sequence:"Escape"; onActivated:Qt.quit()}
        Shortcut {sequence:"Ctrl+Return"; onActivated:apply.pressed()}
        Image {width:parent.width;height:132;source:"file://"+Quickshell.env("HOME")+"/Pictures/wallpapers/tuf-kasane-teto/10-Midnight.png";sourceSize.width:1152;fillMode:Image.PreserveAspectCrop;opacity:0.62}
        Rectangle {
            width:parent.width;height:132
            gradient: Gradient {
                GradientStop {position:0;color:"#54160f19"}
                GradientStop {position:1;color:"#160f19"}
            }
        }
        Label {x:28;y:17;text:"Kasane Teto";font.pixelSize:27;font.weight:Font.Bold}
        Label {x:30;y:57;text:root.catalog.filter(f => f.available !== false).length + " FONDOS   /   LUCID";font.pixelSize:11;color:"#ffabbf";font.letterSpacing:2;font.weight:Font.DemiBold}
        Btn {anchors.right:parent.right;anchors.rightMargin:28;y:27;caption:"Restaurar escritorio";enabled:root.info.restore && !process.running;onPressed:root.run("off")}
        Row {
            x:28;y:94;spacing:9
            Repeater {
                model:["Todos","Nuevos","Ilustraciones","Animados"]
                delegate: Btn {
                    required property int index
                    required property string modelData
                    caption:modelData
                    enabled:index !== 3 || root.catalog.some(f => f.time && f.available !== false)
                    selected:root.filter===index
                    onPressed:{
                        root.filter=index
                        grid.currentIndex=0
                        grid.positionViewAtBeginning()
                        grid.forceActiveFocus()
                    }
                }
            }
        }
        GridView {
            id:grid
            x:24; y:147
            width:parent.width-48
            height:parent.height-y-83
            clip:true; focus:true
            boundsBehavior:Flickable.StopAtBounds
            model:root.entries
            cellWidth:Math.floor(width / (width>=910?4:3))
            cellHeight:Math.round((cellWidth-18)*0.60)+61
            readonly property int choice: currentIndex >= 0 && currentIndex < root.entries.length ? root.entries[currentIndex] : -1
            onCurrentIndexChanged: {root.result=""; root.error=""}
            Component.onCompleted: {
                currentIndex=Math.max(0,root.entries.indexOf(root.info.current))
                positionViewAtIndex(currentIndex, GridView.Contain)
            }
            Keys.onReturnPressed: apply.pressed()
            Keys.onEnterPressed: apply.pressed()
            delegate: Item {
                id: card
                required property int index
                required property int modelData
                readonly property var dataItem: root.catalog[modelData]
                readonly property bool chosen: GridView.isCurrentItem
                width:grid.cellWidth
                height:grid.cellHeight
                Rectangle {
                    id:frame
                    anchors.horizontalCenter:parent.horizontalCenter
                    width:parent.width-12;height:parent.height-57
                    radius:15
                    color:"#281927"
                    border.width:2
                    border.color:card.chosen ? "#ff809b" : hover.containsMouse ? "#95506c" : "#372336"
                    Rectangle { clip:true;
                        anchors.fill:parent;anchors.margins:4;radius:11;color:"#291827"
                        Image {
                            anchors.fill:parent
                            source:card.modelData<8 ? "mini/"+(card.modelData+1)+".jpg" : "file://"+Quickshell.env("HOME")+"/Pictures/wallpapers/tuf-kasane-teto/"+card.dataItem.file
                            fillMode:Image.PreserveAspectCrop
                            asynchronous:true
                            sourceSize.width:510
                            smooth:true
                        }
                    }
                    Rectangle {
                        visible:!!card.dataItem.time
                        anchors.right:parent.right;anchors.bottom:parent.bottom;anchors.margins:12
                        width:58;height:23;radius:8;color:"#d0160e1a"
                        Label { anchors.centerIn:parent;text:"▶  "+(card.dataItem.time||"");font.pixelSize:11;font.weight:Font.DemiBold }
                    }
                    Rectangle {
                        visible:root.info.current===card.modelData
                        x:12;y:12;radius:8;width:57;height:23;color:"#ffa4b9"
                        Label {anchors.centerIn:parent;text:"Activo";color:"#310a18";font.pixelSize:11;font.weight:Font.Bold}
                    }
                }
                Label {x:11;y:frame.height+5;width:parent.width-20;text:card.dataItem.title;font.pixelSize:14;font.weight:Font.DemiBold;color:card.chosen?"#ff8ca5":"#fff1f5"}
                Label {x:11;y:frame.height+25;width:parent.width-20;text:card.dataItem.by;font.pixelSize:11;color:"#c7a8ba"}
                MouseArea {
                    id:hover;anchors.fill:parent;hoverEnabled:true;cursorShape:Qt.PointingHandCursor
                    onClicked:{grid.currentIndex=card.index;grid.forceActiveFocus()}
                    onDoubleClicked:root.run(String(card.modelData+1))
                }
            }
        }
        Rectangle {
            anchors.right:parent.right;anchors.rightMargin:10
            y:grid.y+grid.visibleArea.yPosition*grid.height
            width:4;height:grid.visibleArea.heightRatio*grid.height
            visible:grid.contentHeight>grid.height;radius:2;color:"#865469"
        }
        Rectangle {
            anchors.bottom:parent.bottom
            width:parent.width;height:82;color:"#251626"
            Rectangle {width:parent.width;height:1;color:"#553247"}
            Label {x:30;y:16;width:apply.x-46;text:grid.choice>=0 ? root.catalog[grid.choice].title : "";font.pixelSize:16;font.weight:Font.DemiBold}
            Label {x:30;y:43;width:apply.x-46;text:process.running?"Aplicando…":root.error||root.result||"Usa las flechas para elegir y Enter para aplicar.";font.pixelSize:12;color:root.error?"#ff9c9e":"#dec0d0";wrapMode:Text.Wrap;maximumLineCount:2}
            Btn {
                id:apply
                anchors.right:parent.right;anchors.rightMargin:28;anchors.verticalCenter:parent.verticalCenter
                caption:root.info.active?"Aplicar fondo":"Activar modo Teto"
                primary:true
                enabled:!process.running && grid.choice>=0
                onPressed:if(enabled) root.run(String(grid.choice+1))
            }
        }
    }
}
