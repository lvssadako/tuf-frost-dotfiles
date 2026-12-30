import QtQuick

Rectangle {
    id: rail
    required property var app
    readonly property bool slim: app.collapsed
    width: slim ? 82 : Math.min(288,app.width*.18)
    height: parent.height
    gradient: Gradient {
        GradientStop { position:0; color:rail.app.surface }
        GradientStop { position:1; color:rail.app.bg }
    }
    Rectangle { width:1; height:parent.height; anchors.right:parent.right; color:app.rim }
    Image {
        x:slim?12:23; y:14; width:58; height:58; sourceSize.width:128; source:"logo.png"
    }
    Caption { visible:!slim; x:86; y:14; height:58; text:"TUF Frost"; px:23; strong:true }
    Action {
        visible:!slim; x:parent.width-55; y:21; width:42; height:44
        glyph:"chevron_left"; hint:"Plegar barra lateral"; onClicked:app.toggleRail()
    }
    component Entry: Action {
        required property string label
        property int pageId: -1
        readonly property bool chosen: pageId===rail.app.page
        width:parent.width; height:50; alignLeft:!rail.slim; px:19
        glyphSize:25; rounding:12
        text:rail.slim?"":label
        hint:rail.slim?label:""
        strong:chosen
        paint:chosen?rail.app.selected:"transparent"
        edge:chosen?rail.app.accent:"transparent"
        onClicked:if(pageId>=0)rail.app.choose(pageId)
    }
    Column {
        x:16; width:parent.width-32; y:104; spacing:11
        Repeater {
            model:["Biblioteca","Recientes","Favoritos","Colecciones"]
            Entry {
                required property int index
                required property string modelData
                pageId:index; label:modelData
                glyph:["grid_view","history","favorite","folder"][index]
            }
        }
        Item { width:1; height:7 }
        Rectangle { width:parent.width-8; x:4; height:1; color:app.rim }
        Caption {
            visible:!slim; text:"PLATAFORMAS"; x:14; px:14
            font.letterSpacing:2; color:app.muted; height:38
        }
        Repeater {
            model:["Steam","Epic Games"]
            Entry {
                required property int index
                required property string modelData
                readonly property var stats:rail.app.counts[index]
                pageId:5+index; label:modelData
                glyph:index===0?"sports_esports":"grid_view"
                hint:label+" · "+stats[0]+(stats[0]===1?" instalado":" instalados")+" · "+stats[1]+" locales"
                Caption {
                    visible:!rail.slim; anchors.right:parent.right; anchors.rightMargin:15
                    height:parent.height; px:16; color:rail.app.muted
                    text:rail.app.ready?parent.stats[1]:"…"
                }
            }
        }
        Entry {
            visible:app.games.some(g=>g.cached); pageId:4; label:"Explorar caché"; glyph:"search"
            hint:"Explorar caché · Steam confirma la disponibilidad."
        }
        Entry {
            visible:app.missing.length>0; glyph:"hard_drive"
            label:app.mountable.length===1?"Montar "+app.mountable[0]:app.missing.length===1?app.missing[0]:"Sin conexión"
            px:16; hint:app.missing.join(", "); ink:app.mountable.length?app.accent:app.muted
            onClicked:app.dialog="disks"
        }
    }
    Entry { x:16; y:parent.height-80; width:parent.width-32; label:"Ajustes"; glyph:"settings"; onClicked:app.dialog="settings" }
}
