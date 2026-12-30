import QtQuick
import qs
import qs.lucidui

Item {
    id:bar
    property var host:null
    property int page:-1
    property int first:0
    readonly property var d:FrostState.snapshot
    readonly property var cfg:d.cfg||({})
    readonly property bool live:!!host && host.expanded && !host.inSubView
    readonly property bool movie:["here","tv","local"].includes(d.mode)
    readonly property bool mic:!!host&&!host.micMuted
    readonly property var inputs:d.mixer||[]
    readonly property int gap:Theme.dp(7)
    readonly property int half:Math.floor((width-gap)/2)
    readonly property int third:Math.floor((width-gap*2)/3)
    readonly property var profiles:[["mix","Juego + música","headphones"],["game","Juegos","sports_esports"],["speech","Series · laptop","movie"],["film","Cine","videocam"],["music","Música","music_note"],["phones","Audífonos","headphones"],["night","Noche","nightlight"],["flat","Sin efectos","volume_up"]]
    function send(k,v){FrostState.send(k,v)}
    function toggle(i){page=page===i?-1:i}
    onLiveChanged:if(!live)page=-1
    Timer {interval:6400;running:bar.live;repeat:true;triggeredOnStart:true;onTriggered:bar.send("panel","1")}
    implicitHeight:body.implicitHeight
    height:implicitHeight
    component Txt: Text {
        textFormat:Text.PlainText;elide:Text.ElideRight;verticalAlignment:Text.AlignVCenter
        font.family:Theme.fontFamily;font.pixelSize:Theme.fontTitle;color:Theme.text
    }
    component Chip:Rectangle {
        id:b
        property string title:""
        property string icon:""
        property bool chosen:false
        
        property bool small:false
        signal tap()
        height:Theme.dp(38);radius:Theme.dp(14)
        color:chosen?(mouse.containsMouse?Theme.accentHover:Theme.primary):(mouse.containsMouse?Theme.surfaceHighest:Theme.surfaceHigh)
        opacity:enabled?(mouse.pressed ? 0.75 : 1):.46
        Behavior on color{ColorAnimation{duration:135}}
        activeFocusOnTab:true
        Accessible.role:Accessible.Button;Accessible.name:title
        Accessible.onPressAction:if(enabled)tap()
        Keys.onReturnPressed:tap()
        Keys.onSpacePressed:tap()
        border.width:activeFocus?2:0;border.color:Theme.primary
        Icon {
            x:Theme.dp(11);anchors.verticalCenter:parent.verticalCenter;size:Theme.dp(18)
            visible:b.icon!=="";name:b.icon;color:b.chosen?Theme.fgPrimary:Theme.primary
        }
        Txt{
            x:b.icon?Theme.dp(35):Theme.dp(4);height:parent.height
            width:Math.max(0,parent.width-x-Theme.dp(b.icon?8:4))
            text:b.title;horizontalAlignment:b.icon?Text.AlignLeft:Text.AlignHCenter
            color:b.chosen?Theme.fgPrimary:Theme.text;font.weight:Font.Medium
            font.pixelSize:b.small?Theme.fontBody:Theme.fontTitle
        }
        MouseArea{id:mouse;anchors.fill:parent;hoverEnabled:true;cursorShape:Qt.PointingHandCursor;onClicked:b.tap()}
    }
    component Info: Rectangle {
        property string lead:""
        property string valueText:""
        width:bar.width;height:Theme.dp(36);radius:Theme.dp(13);color:Theme.alpha(Theme.surfaceHigh,.78)
        Txt{x:Theme.dp(12);width:parent.width*.4;height:parent.height;text:parent.lead;color:Theme.subtext}
        Txt{anchors.right:parent.right;anchors.rightMargin:Theme.dp(12);width:parent.width*.55;height:parent.height;text:parent.valueText;horizontalAlignment:Text.AlignRight;font.weight:Font.Medium}
    }
    component Switcher:Chip {
        property string option:""
        width:bar.half;chosen:!!bar.cfg[option]
        icon:chosen?"check":"tune";onTap:bar.send("toggle",option)
    }
    Column {
        id:body;width:parent.width;spacing:bar.gap
        Row {
            width:parent.width;spacing:bar.gap
            Chip {
                id:m; width:Theme.dp(60);height:width;radius:Theme.shapeLgInc
                enabled:!!bar.host&&!!bar.host.source&&!!bar.host.source.audio
                chosen:bar.mic;Accessible.name:bar.mic?"Silenciar micrófono":"Activar micrófono"
                onTap:bar.host.tileAct("mic")
                Icon{anchors.horizontalCenter:parent.horizontalCenter;y:Theme.dp(9);name:bar.mic?"mic":"mic_off";size:Theme.dp(22);color:bar.mic?Theme.fgPrimary:Theme.text}
                Txt{y:Theme.dp(31);anchors.horizontalCenter:parent.horizontalCenter;height:Theme.dp(21);text:"Mic";font.pixelSize:Theme.fontBody;color:bar.mic?Theme.fgPrimary:Theme.text}
            }
            Chip {
                width:bar.width-m.width-bar.gap;height:m.height;radius:Theme.shapeLgInc
                Accessible.name:"Perfil de audio";onTap:bar.toggle(0)
                Rectangle {
                    x:Theme.dp(10);anchors.verticalCenter:parent.verticalCenter;width:Theme.dp(39);height:width;radius:width/2
                    color:Theme.alpha(Theme.primary,.15)
                    Icon{anchors.centerIn:parent;name:"graphic_eq";size:Theme.dp(23);color:Theme.primary}
                }
                Txt{x:Theme.dp(60);y:Theme.dp(8);width:parent.width-x-Theme.dp(30);height:Theme.dp(19)
                    color:Theme.subtext;font.pixelSize:Theme.fontBody;text:"Audio  ·  "+(bar.d.destination||"Salida")}
                Txt{x:Theme.dp(60);y:Theme.dp(26);width:parent.width-x-Theme.dp(30);height:Theme.dp(25)
                    text:FrostState.ready?(bar.d.audio||"Elegir perfil"):"Conectando…";font.pixelSize:Theme.fontHeadline;font.weight:Font.DemiBold}
                Icon{anchors.right:parent.right;anchors.rightMargin:Theme.dp(10);anchors.verticalCenter:parent.verticalCenter
                    name:"expand_more";size:Theme.dp(20);color:Theme.subtext;rotation:bar.page===0?180:0}
            }
        }
        Row {
            width:parent.width;spacing:bar.gap
            Chip{width:bar.third;title:"Juego";icon:"sports_esports";chosen:bar.d.mode==="game";onTap:bar.send("mode",chosen?"back":"game")}
            Chip{width:bar.third;title:"Streaming";icon:"movie";chosen:bar.movie||bar.page===1;onTap:bar.toggle(1)}
            Chip{width:bar.third;title:"Ajustes";icon:"tune";chosen:bar.page>=2;onTap:bar.page=bar.page>=2?-1:2}
        }
        Txt {
            width:parent.width;visible:text!=="";wrapMode:Text.Wrap;maximumLineCount:3;color:Theme.primary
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
            Txt{width:parent.width;wrapMode:Text.Wrap;color:Theme.subtext;font.pixelSize:Theme.fontBody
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
                    width:bar.width;height:Theme.dp(34);radius:Theme.dp(13);color:Theme.surfaceHigh;clip:true
                    property int percent:drag.pressed?Math.round(100*Math.min(1,Math.max(0,drag.mouseX/width))):modelData.vol
                    Rectangle{height:parent.height;width:Math.min(1,track.percent/100)*parent.width;radius:parent.radius;color:Theme.alpha(Theme.primary,.3)}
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
            Info{lead:"RTX 4050";valueText:bar.d.gpu||"Sin lectura"}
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
            Txt{width:parent.width;wrapMode:Text.Wrap;color:Theme.subtext;font.pixelSize:Theme.fontBody
                text:"En automático, los juegos tienen prioridad sobre el video y la música."}
        }
    }
}
