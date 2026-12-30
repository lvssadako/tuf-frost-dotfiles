import QtQuick
import QtQuick.Controls.Basic as C
import Quickshell.Widgets

Item {
    id: detail
    required property var app
    readonly property var g:app.game || ({})
    readonly property bool epic:g.platform==="epic"
    readonly property var ach:g.achievements || null
    readonly property int gap:24
    readonly property real heroH:Math.max(310,height*0.436)
    function lastDate(t) {
        if (!t) return "Sin registro"
        const date=new Date(t*1000), today=new Date()
        if(date.toDateString()===today.toDateString())return "Hoy"
        today.setDate(today.getDate()-1)
        if(date.toDateString()===today.toDateString())return "Ayer"
        return Qt.formatDate(date,"dd/MM/yyyy")
    }
    function capacity(bytes) {
        if(!bytes) return "Sin datos"
        const unit=bytes>=1e9?1e9:1e6
        return (bytes/unit).toFixed(1).replace(".",",")+(unit===1e9?" GB":" MB")
    }
    Rounded {
        id:hero
        x:gap;y:138;width:parent.width-2*gap;height:heroH;radius:24;color:app.surface
        Image {
            id:heroArt;anchors.fill:parent
            source:app.url(g.hero || g.header || g.capsule)
            fillMode:Image.PreserveAspectCrop
            sourceSize.width:2020;asynchronous:true
        }
        Rectangle {
            anchors.fill:parent
            gradient:Gradient {
                orientation:Gradient.Horizontal
                GradientStop {position:0;color:"#f6081020"}
                GradientStop {position:.24;color:"#da07101f"}
                GradientStop {position:.72;color:"#16071120"}
            }
        }
        Rectangle {
            anchors.fill:parent
            gradient:Gradient {
                GradientStop {position:0.5;color:"transparent"}
                GradientStop {position:1;color:"#94020714"}
            }
        }
        Row {
            x:44;y:31;spacing:10
            Glyph {name:"sports_esports";size:29}
            Caption {text:epic?"Epic Games  ·  Heroic":"Steam";px:22;strong:true}
        }
        Image {
            id:gameLogo
            x:44;y:78;width:parent.width*.45;height:parent.height-236
            source:app.url(g.logo)
            fillMode:Image.PreserveAspectFit;horizontalAlignment:Image.AlignLeft;sourceSize.width:800
            asynchronous:true
        }
        Caption {
            x:gameLogo.x;y:gameLogo.y;width:parent.width*.59;height:gameLogo.height
            visible:gameLogo.status!==Image.Ready
            text:g.name || "";px:54;strong:true;wrapMode:Text.WordWrap;maximumLineCount:2
            fontSizeMode:Text.Fit;minimumPixelSize:29
        }
        Caption {
            x:44;y:parent.height-146;width:parent.width-88
            text:[g.installed?"Instalado":g.offline?"Conecta "+g.offline:g.unavailable?"Revisa la instalación en Heroic":epic?"Biblioteca de Epic Games":g.cached?"Caché local · Disponibilidad por confirmar":"Historial de Steam",g.shelf,g.pending?"Pendiente":""].filter(Boolean).join("   ·   ")
            px:21
        }
        Row {
            x:42;y:parent.height-99;spacing:16
            Action {
                height:62;rounding:31;px:24;strong:true
                width:Math.max(189,implicitWidth+22)
                paint:app.accent;ink:"#0a1020"
                glyph:g.installed?"play_arrow":(g.offline || g.cached || g.unavailable)?"open_in_new":"download"
                glyphSize:32;filled:true
                text:g.installed?"Jugar":epic?(g.unavailable?"Abrir Heroic":"Instalar en Heroic"):(g.offline || g.cached)?"Abrir Steam":"Instalar en Steam"
                onClicked:app.play()
            }
            Action {
                width:62;height:62;rounding:31;glyphSize:30
                glyph:"favorite";filled:!!g.favorite;ink:filled?"#ff89aa":"white"
                paint:"#730b1325";edge:"#779fb6d0";hint:"Favoritos · Ctrl+D"
                onClicked:app.change("favorite")
            }
            Action {
                width:62;height:62;rounding:31;glyph:"more_horiz";glyphSize:30;paint:"#730b1325";edge:"#779fb6d0"
                hint:"Pendientes y colección";onClicked:app.dialog="game"
            }
        }
        Rectangle {anchors.fill:parent;radius:24;color:"transparent";border.color:"#40c7d6fc"}
    }
    Row {
        id:stats
        x:gap;y:hero.y+hero.height;width:hero.width;height:111
        Repeater {
            model:[["schedule","Tiempo de juego",app.duration(g)],["calendar_month","Última sesión",lastDate(g.lastPlayed)],["hard_drive","Almacenamiento",capacity(g.size)]]
            Item {
                required property var modelData
                required property int index
                height:stats.height;width:stats.width/3
                Rectangle {visible:index>0;width:1;height:58;color:app.rim;anchors.verticalCenter:parent.verticalCenter}
                Row {
                    anchors.centerIn:parent;spacing:20
                    Glyph {name:modelData[0];size:44;color:app.accent;anchors.verticalCenter:parent.verticalCenter}
                    Column {
                        width:205;spacing:2
                        Caption {text:modelData[1];px:19;color:app.muted}
                        Caption {text:modelData[2];px:26;strong:true}
                    }
                }
            }
        }
    }
    Rectangle {
        id:trophies
        x:gap;y:stats.y+stats.height;width:(hero.width-gap)*.56
        height:parent.height-y-28;radius:23;color:app.surface;border.color:app.rim
        Row {x:28;y:24;spacing:17
            Glyph {name:epic?"sports_esports":"emoji_events";size:33}
            Caption {text:epic?"Información del juego":"Logros";strong:true;px:26}
        }
        Caption {anchors.right:parent.right;anchors.rightMargin:26;y:26;px:22;strong:true;text:ach?ach.done+" / "+ach.total:""}
        Rectangle {
            id:progress
            x:28;y:77;radius:8;height:13;width:parent.width-56;color:app.rim;visible:!!ach
            Rectangle {height:parent.height;radius:8;width:ach?parent.width*ach.done/ach.total:0;color:app.accent}
        }
        Row {
            x:28;y:112;spacing:13
            Repeater {
                model:ach?ach.items:[]
                Rounded {
                    id:badge
                    required property var modelData
                    width:Math.min((trophies.width-108)/5,trophies.height-137);height:width;radius:14
                    color:app.selected
                    Image {id:pic;anchors.fill:parent;source:app.url(badge.modelData.icon);fillMode:Image.PreserveAspectCrop;opacity:badge.modelData.unlocked?1:.54}
                    Glyph {visible:pic.status!==Image.Ready || !badge.modelData.unlocked;anchors.centerIn:parent;name:badge.modelData.unlocked?"emoji_events":"lock";color:"#e8f2ff";size:34}
                    HoverHandler {id:look}
                    C.ToolTip.visible:look.hovered
                    C.ToolTip.text:badge.modelData.name
                }
            }
        }
        Caption {
            x:28;y:epic?83:108;visible:!ach || !ach.items.length
            lineHeight:1.25;maximumLineCount:4
            text:epic?["Desarrollador · "+(g.developer || "Sin datos"),"Lanzador · Heroic Games Launcher",g.cloud?"Guardado en la nube compatible":""].filter(Boolean).join("\n"):ach?"Insignias sin descargar":"Steam no ha guardado logros locales para este título."
            wrapMode:Text.WordWrap;width:parent.width-56;color:app.muted
        }
    }
    Rectangle {
        x:trophies.x+trophies.width+gap;y:trophies.y;height:trophies.height;width:hero.width-trophies.width-gap
        radius:23;color:app.surface;border.color:app.rim
        Row {x:25;y:24;spacing:13
            Glyph {name:"speed";size:32}
            Caption {text:"Rendimiento";strong:true;px:26}
        }
        Glyph {anchors.right:parent.right;anchors.rightMargin:24;y:26;name:"chevron_right";size:29}
        Column {
            x:24;y:76;width:parent.width-48
            Repeater {
                model:[["Perfil",app.frost.title || "Sin conexión"],["Compatibilidad",g.compatibility || "Steam"]]
                Item {
                    required property var modelData
                    width:parent.width;height:(trophies.height-99)/2
                    Rectangle {width:parent.width;height:1;color:app.rim}
                    Caption {text:modelData[0];px:18;color:app.muted;height:parent.height}
                    Caption {
                        width:parent.width-165;anchors.right:parent.right;height:parent.height
                        horizontalAlignment:Text.AlignRight;px:18;strong:true;text:modelData[1]
                    }
                }
            }
        }
        Action {anchors.fill:parent;rounding:23;hint:"Ver perfil y compatibilidad";onClicked:app.dialog="performance"}
    }
}
