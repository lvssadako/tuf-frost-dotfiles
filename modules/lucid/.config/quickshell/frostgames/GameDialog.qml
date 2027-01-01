import QtQuick
import QtQuick.Controls.Basic as C
import Quickshell

FocusScope {
    id:panel
    required property var app
    readonly property string kind:app.dialog
    readonly property var g:app.game || app.shelfGame || ({})
    readonly property bool live:!!app.frost.time && Date.now()/1000-app.frost.time<25
    function close() {app.dialog=""}
    anchors.fill:parent
    focus:true
    Component.onCompleted:forceActiveFocus()
    Keys.onPressed: e=>{ if(e.key===Qt.Key_Escape)panel.close(); e.accepted=true }
    Rectangle {anchors.fill:parent;color:"#a000030d";MouseArea {anchors.fill:parent;onClicked:panel.close();onWheel:wheel=>wheel.accepted=true}}
    Rectangle {
        anchors.centerIn:parent;width:650;height:fields.implicitHeight+68
        color:app.surface;radius:24;border.color:app.rim
        MouseArea {anchors.fill:parent;onWheel:wheel=>wheel.accepted=true}
        Column {
            id:fields
            anchors.centerIn:parent;width:580;spacing:18
            Item {
                height:50;width:parent.width
                Caption {
                    height:50;px:28;strong:true;width:parent.width-58
                    text:({game:"Organize game",shelf:"Collection",settings:"Settings",disks:"Game drives",collections:"Collections",performance:"Performance"})[kind] || ""
                }
                Action {anchors.right:parent.right;width:46;glyph:"close";hint:"Close";onClicked:panel.close()}
            }
            Caption {
                width:parent.width;color:app.muted;wrapMode:Text.Wrap;lineHeight:1.19
                text:(kind==="game" || kind==="shelf")?(g.name || ""):kind==="disks"?app.missing.join(", ")+"\n"+(app.mountable.length?"USB drive detected. Mount it to refresh the library.":"Connect or mount the drive and refresh the library."):kind==="settings"?"Lucid theme · "+(app.profile?app.profile.name:app.teto?"Kasane Teto":"Fuji")+"\nSteam, Epic Games and Minecraft use local data. Sync Epic Games in Heroic and press F5. Favorites and collections are saved on this computer.":kind==="performance"?"Compatibility in "+(g.platform==="minecraft"?"Minecraft":g.platform==="epic"?"Heroic":"Steam")+" · "+g.compatibility+"\n"+(panel.live?"Current TUF Frost mode · "+app.frost.title+"\nChanging modes affects the entire desktop.":"TUF Frost Control Center is offline."): "Choose a collection. Use ••• in game details to add games."
            }
            Repeater {
                model:kind==="disks"?app.mountable:[]
                Action {
                    required property string modelData
                    text:"Mount "+modelData;glyph:"hard_drive";paint:app.accent;ink:app.bg;strong:true
                    onClicked:{app.run(["mount",modelData]);panel.close()}
                }
            }
            Action {
                visible:kind==="game";width:parent.width;alignLeft:true
                text:g.pending?"Remove from backlog":"Add to backlog"
                glyph:g.pending?"check":"schedule";paint:app.selected
                onClicked:{app.change("pending");panel.close()}
            }
            C.TextField {
                id:input;visible:kind==="game" || kind==="shelf";
                Component.onCompleted:if(panel.kind==="shelf")forceActiveFocus()
                width:parent.width;height:58
                padding:15;font.pixelSize:20;color:"white";maximumLength:42;placeholderTextColor:app.muted
                text:g.shelf || "";placeholderText:"Collection name · leave blank to remove"
                background:Rectangle {color:app.bg;radius:14;border.color:app.rim}
                onAccepted:{app.change("shelf",text,g);panel.close()}
            }
            Action {
                visible:kind==="game" || kind==="shelf";text:"Save collection";paint:app.accent;ink:app.bg;strong:true
                onClicked:{app.change("shelf",input.text,g);panel.close()}
            }
            ListView {
                visible:kind==="collections";width:parent.width;height:Math.min(385,count*58);clip:true
                model:[""].concat(app.collections)
                delegate:Action {
                    required property string modelData
                    text:modelData || "All";alignLeft:true;width:ListView.view.width;height:56
                    paint:app.collection===modelData?app.selected:"transparent"
                    onClicked:{app.collection=modelData;panel.close()}
                }
            }
            Row {
                visible:kind==="performance" && panel.live;spacing:14
                Repeater {
                    model:[["game","Game mode"],["auto","Automatic"]]
                    Action {
                        required property var modelData
                        text:modelData[1];paint:app.selected
                        onClicked:{
                            Quickshell.execDetached(["python3",app.share+"control-2/frost.py","mode",modelData[0]])
                            panel.close()
                        }
                    }
                }
            }
            Action {
                visible:kind==="performance" || kind==="game";glyph:"open_in_new";text:g.platform==="minecraft"?"Open Launcher":g.platform==="epic"?"Open Heroic":"Open Steam"
                paint:app.selected;onClicked:{app.run(["open",g.id]);panel.close()}
            }
            Action {
                visible:kind==="settings";glyph:"fullscreen";text:"Maximize or restore · Ctrl+Shift+M";paint:app.selected
                onClicked:{panel.Window.window.toggleSize();panel.close()}
            }
            Action {
                visible:kind==="settings" || kind==="disks";glyph:"refresh";text:"Refresh library · F5";paint:app.selected
                onClicked:{app.scan();panel.close()}
            }
        }
    }
}
