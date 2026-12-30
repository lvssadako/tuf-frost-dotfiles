import QtQuick
import QtQuick.Effects

FocusScope {
    id: menu
    required property var app
    required property Item backdrop
    property string targetId:""
    readonly property var target: app.games.find(g=>g.id===targetId) || null
    property point origin
    property int current:0
    visible:!!target && !!targetId
    anchors.fill:parent
    function show(g,point) {
        origin=point
        current=0
        targetId=g.id
        forceActiveFocus()
    }
    function close() {
        targetId=""
        app.focusGrid()
    }
    function pick(i) {
        const item=target
        close()
        if(!item) return
        switch(i) {
        case 0: app.play(item); break
        case 1: app.open(item.id); break
        case 2: app.change("favorite","",item); break
        case 3: app.editShelf(item.id); break
        case 4: app.change("pending","",item); break
        }
    }
    Keys.onPressed:e=>{
        if(e.key===Qt.Key_Escape)close()
        else if(e.key===Qt.Key_Up || e.key===Qt.Key_Backtab)current=(current+4)%5
        else if(e.key===Qt.Key_Down || e.key===Qt.Key_Tab)current=(current+1)%5
        else if(e.key===Qt.Key_Return || e.key===Qt.Key_Enter || e.key===Qt.Key_Space)pick(current)
        e.accepted=true
    }
    MouseArea {
        anchors.fill:parent; acceptedButtons:Qt.AllButtons
        onPressed:menu.close()
        onWheel:wheel=>wheel.accepted=true
    }
    // Captura únicamente la región detrás del menú mientras está abierto.
    Loader {
        id:glass
        x:card.x; y:card.y; width:card.width; height:card.height
        active:menu.visible && GraphicsInfo.api!==GraphicsInfo.Software
        sourceComponent:Component {
            Rounded {
                radius:card.radius
                ShaderEffectSource {
                    id:background
                    width:card.width; height:card.height
                    sourceItem:menu.backdrop
                    sourceRect:Qt.rect(card.x-menu.backdrop.x,card.y-menu.backdrop.y,width,height)
                    live:false; visible:false
                    onSourceRectChanged:scheduleUpdate()
                }
                MultiEffect {
                    anchors.fill:parent; source:background; autoPaddingEnabled:false
                    blurEnabled:true; blur:.87; blurMax:24
                }
            }
        }
    }
    Rectangle {
        id: card
        x:Math.min(menu.width-width-10,Math.max(10,menu.origin.x))
        y:Math.min(menu.height-height-10,Math.max(10,menu.origin.y))
        width:245; height:items.implicitHeight+16; radius:17
        border.color:app.alpha(app.accent,.78)
        gradient:Gradient {
            GradientStop { position:0; color:menu.app.alpha(menu.app.surface,glass.active ? .83 : .975) }
            GradientStop { position:1; color:menu.app.alpha(menu.app.bg,glass.active ? .91 : .97) }
        }
        MouseArea { anchors.fill:parent; acceptedButtons:Qt.AllButtons; onWheel:e=>e.accepted=true }
        Column {
            id:items; x:8; y:8; width:parent.width-16; spacing:2
            Repeater {
                model:5
                Item {
                    required property int index
                    width:items.width; height:index===2?53:39
                    Rectangle { visible:index===2; x:8; y:6; width:parent.width-16; height:1; color:menu.app.rim }
                    Action {
                        anchors.bottom:parent.bottom; width:parent.width; height:39
                        alignLeft:true; rounding:10; px:15; glyphSize:21
                        focusPolicy:Qt.NoFocus
                        glyph:[menu.app.actionIcon(menu.target),"info","favorite","folder","bookmark"][index]
                        text:[menu.app.actionLabel(menu.target),"Ver ficha",
                              menu.target?.favorite?"Quitar de favoritos":"Añadir a favoritos",
                              menu.target?.shelf?"Cambiar colección":"Añadir a colección",
                              menu.target?.pending?"Quitar de pendientes":"Marcar pendiente"][index]
                        strong:menu.current===index
                        paint:strong?menu.app.selected:"transparent"
                        onHoveredChanged:if(hovered)menu.current=index
                        onClicked:menu.pick(index)
                    }
                }
            }
        }
    }
}
