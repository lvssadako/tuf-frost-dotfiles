import QtQuick
import QtQuick.Controls.Basic as C
import Quickshell.Widgets

Item {
    id:tile
    required property var modelData
    required property var app
    required property bool highlighted
    signal selectGame()
    signal contextRequested(point position)
    signal activate()
    readonly property bool hot:highlighted
    readonly property real badgeScale:row?1:Math.min(1,Math.max(.68,art.width/204))
    readonly property real inset:row?5:Math.max(4,Math.round((width-(height-16)*.97-8)/2))
    readonly property bool row:app.listMode
    readonly property string file:row?(modelData.header || modelData.hero || modelData.capsule):(modelData.capsule || modelData.header || modelData.hero)
    Accessible.role:Accessible.Button
    Accessible.name:modelData.name
    Accessible.onPressAction:activate()
    Rectangle {
        anchors.fill:parent;anchors.margins:4;anchors.leftMargin:tile.inset;anchors.rightMargin:tile.inset;radius:11
        color:hot?tile.app.alpha(app.accent,.12):"transparent"
        border.color:hot?app.accent:"transparent";border.width:hot?3:0
        Behavior on border.color { ColorAnimation {duration:110} }
    }
    Rounded {
        id:art
        x:tile.inset+4;y:8;radius:8;width:row?160:parent.width-2*x;height:parent.height-16
        color:app.surface
        Image {
            id:poster;visible:tile.modelData.platform!=="minecraft"
            anchors.fill:parent
            source:app.url(tile.file)
            asynchronous:true
            sourceSize.width:row?360:(tile.width<=170?384:554)
            fillMode:Image.PreserveAspectCrop
            scale:pointer.containsMouse && !tile.app.menuOpen?1.035:1
            Behavior on scale { NumberAnimation {duration:180} }
        }
        Rectangle {
            anchors.fill:parent;visible:tile.modelData.platform!=="minecraft" && (poster.status!==Image.Ready || (!tile.row && !tile.modelData.capsule))
            gradient:Gradient {
                GradientStop {position:0;color:tile.app.alpha(tile.app.selected,.35)}
                GradientStop {position:1;color:tile.app.bg}
            }
            Caption {
                width:parent.width-26;anchors.centerIn:parent
                text:tile.modelData.name;horizontalAlignment:Text.AlignHCenter
                strong:true;px:tile.row?15:Math.round(23*tile.badgeScale);wrapMode:Text.WordWrap;maximumLineCount:4
            }
        }
        Rectangle {
            anchors.fill:parent
            visible:tile.modelData.platform==="minecraft"
            gradient:Gradient {
                GradientStop { position:0; color:tile.app.profile?tile.app.selected:tile.app.teto?"#542238":"#244478" }
                GradientStop { position:1; color:tile.app.bg }
            }
            Image {
                width:Math.min(parent.width*.58,parent.height*.65);height:width
                anchors.centerIn:parent;anchors.verticalCenterOffset:tile.row?0:-parent.height*.105
                source:parent.visible?tile.app.url(tile.file):"";fillMode:Image.PreserveAspectFit
            }
            Caption {
                visible:!tile.row;y:parent.height*.635;width:parent.width;height:parent.height*.14
                horizontalAlignment:Text.AlignHCenter;strong:true;text:"Minecraft";px:Math.round(parent.width*.153)
            }
            Caption {
                visible:!tile.row;y:parent.height*.77;width:parent.width;height:parent.height*.085
                horizontalAlignment:Text.AlignHCenter;color:tile.app.accent;text:"JAVA EDITION";font.letterSpacing:1;px:Math.round(parent.width*.077)
            }
        }
        Rectangle {
            visible:!tile.row && (tile.modelData.installed || !!tile.modelData.offline)
            width:25; height:25; radius:13
            anchors.right:parent.right; anchors.bottom:parent.bottom; anchors.margins:6
            color:"#dd08101d"; border.width:1.5
            border.color:tile.modelData.installed?tile.app.accent:"#ffcd82"
            Glyph {
                anchors.centerIn:parent; size:20; color:parent.border.color
                name:tile.modelData.installed?"check":"hard_drive"
            }
        }
        Rectangle {
            visible:!!tile.modelData.favorite
            width:26; height:26; radius:13; color:"#cd09101f"
            anchors.right:parent.right; anchors.top:parent.top; anchors.margins:6
            Glyph {anchors.centerIn:parent;size:17;name:"favorite";filled:true;color:"#ff88a4"}
        }
    }
    Item {
        visible:row; x:192;width:parent.width-x-26;height:parent.height
        Caption {width:parent.width-240;y:16;text:tile.modelData.name;strong:true;px:23}
        Caption {width:parent.width-240;y:53;text:tile.app.duration(tile.modelData)+"   ·   "+(tile.modelData.platform==="minecraft"?"Fabric":tile.modelData.platform==="epic"?"Epic Games":"Steam");color:tile.app.muted;px:16}
        Caption {anchors.right:parent.right;anchors.rightMargin:42;height:parent.height;text:tile.modelData.installed?"Installed":tile.modelData.offline?"Offline":tile.modelData.cached?"Steam cache":tile.modelData.unavailable?"Check in Heroic":tile.modelData.platform==="epic"?"On Epic Games":"In history";color:tile.app.muted}
        Glyph {anchors.right:parent.right;anchors.verticalCenter:parent.verticalCenter;name:"chevron_right"}
    }
    MouseArea {
        id:pointer;anchors.fill:parent;hoverEnabled:true;cursorShape:Qt.PointingHandCursor
        acceptedButtons:Qt.LeftButton | Qt.RightButton
        onClicked:mouse=>{
            if(mouse.button===Qt.RightButton)
                tile.contextRequested(mapToItem(tile.app,mouse.x,mouse.y))
            else tile.selectGame()
        }
        onDoubleClicked:mouse=>{if(mouse.button===Qt.LeftButton)tile.activate()}
    }
}
