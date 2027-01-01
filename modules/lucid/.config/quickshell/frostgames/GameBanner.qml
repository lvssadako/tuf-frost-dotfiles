import QtQuick

Rectangle {
    id: banner
    required property var app
    readonly property var g: app.featured
    readonly property bool remake: g?.id==="1462040" || /final fantasy vii remake intergrade/i.test(g?.name || "")
    readonly property bool palace: /^silver palace$/i.test(g?.name || "")
    readonly property bool special: !app.profile && (app.teto ? palace : remake)
    readonly property string themeArt: app.teto?"Midnight.png":"Glacier.png"
    readonly property string localArt: g?.platform==="minecraft"?"":app.url(g?.hero || g?.header)
    color:app.bg
    clip:true

    // Los dos paneles ilustrados originales dejan el título y los controles en QML.
    Image {
        id: scene
        height:parent.height
        x:banner.special ? parent.width-width : parent.width*.23
        width:parent.width*(banner.special ? (banner.app.teto ? .77 : .70) : .37)
        source:banner.special?banner.themeArt:banner.localArt
        asynchronous:true
        sourceSize.width:banner.special?-1:1440
        fillMode:banner.special?Image.Stretch:Image.PreserveAspectCrop
        visible:status===Image.Ready
        clip:true
        Rectangle {
            anchors.fill:parent
            gradient:Gradient {
                orientation:Gradient.Horizontal
                GradientStop { position:0; color:banner.app.bg }
                GradientStop { position:banner.special ? .24 : .35; color:"transparent" }
                GradientStop { position:banner.special ? 1 : .64; color:"transparent" }
                GradientStop { position:1; color:banner.special?"transparent":banner.app.bg }
            }
        }
    }
    Image {
        // El extremo derecho conserva la identidad del tema al recorrer la colección.
        visible:!banner.special || scene.status===Image.Error
        anchors.right:parent.right; height:parent.height
        width:parent.width*(scene.visible ? .40 : .76)
        source:!visible?"":banner.app.profile?banner.app.picture:banner.app.teto?"Midnight.png":banner.app.url(banner.app.share+"lucid-centers/Fuji.png")
        sourceClipRect:banner.app.profile ? Qt.rect(0,0,0,0) : banner.app.teto ? (scene.visible?Qt.rect(594,0,638,190):Qt.rect(0,0,1232,190))
                                        : (scene.visible?Qt.rect(718,270,730,280):Qt.rect(0,277,1448,232))
        fillMode:banner.app.profile ? Image.PreserveAspectCrop : Image.Stretch
        sourceSize.width:banner.app.profile ? 1280 : -1
        clip:true
        Rectangle {
            anchors.fill:parent
            gradient:Gradient {
                orientation:Gradient.Horizontal
                GradientStop { position:0; color:banner.app.bg }
                GradientStop { position:.27; color:"transparent" }
            }
        }
    }
    Rectangle {
        anchors.fill:parent
        gradient:Gradient {
            orientation:Gradient.Horizontal
            GradientStop {position:0;color:banner.app.alpha(banner.app.surface,.56)}
            GradientStop {position:.25;color:banner.app.alpha(banner.app.bg,.74)}
            GradientStop {position:.53;color:"transparent"}
        }
    }
    Column {
        x:40; anchors.verticalCenter:parent.verticalCenter; spacing:15
        Item {
            width:banner.width*.46; height:72
            Caption {
                width:parent.width; height:banner.remake?46:parent.height
                text:banner.remake?"FINAL FANTASY VII":banner.g?.name || banner.app.titles[banner.app.page]
                strong:true; px:40; minimumPixelSize:22; fontSizeMode:Text.Fit
                wrapMode:Text.WordWrap; maximumLineCount:banner.remake?1:2
            }
            Caption {
                visible:banner.remake; y:46; height:25
                text:"REMAKE INTERGRADE"; px:17; strong:true; font.letterSpacing:5
            }
        }
        Row {
            visible:!!banner.g; spacing:14
            Action {
                height:43; rounding:22; px:18; strong:true
                width:Math.max(128,implicitWidth+8); paint:app.accent; ink:app.bg
                text:app.actionLabel(banner.g); glyph:app.actionIcon(banner.g); filled:true
                onClicked:app.play(banner.g)
            }
            Action {
                height:43; width:123; rounding:22; px:17; text:"View details"
                paint:"#80101a29"; edge:"#73d1e1f5"
                onClicked:app.open(banner.g.id)
            }
            Action {
                height:43; width:46; rounding:22; glyph:"favorite"; glyphSize:27
                filled:!!banner.g?.favorite; ink:filled?"#ff89aa":"white"
                hint:filled?"Remove from favorites":"Add to favorites"
                onClicked:app.change("favorite","",banner.g)
            }
        }
    }
    Rectangle { width:parent.width; height:1; color:app.rim }
    Rectangle { width:parent.width; height:1; anchors.bottom:parent.bottom; color:app.rim }
}
