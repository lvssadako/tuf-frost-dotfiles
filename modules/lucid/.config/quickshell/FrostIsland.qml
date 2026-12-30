import QtQuick
import Quickshell
import Quickshell.Wayland
import Quickshell.Services.Mpris
import Quickshell.Services.UPower
import qs.lucidui

PanelWindow {
    id:island
    readonly property var info: FrostState.snapshot
    readonly property bool allowed: FrostState.ready && info.cfg && info.cfg.island && !Lockscreen.locked
    property string message:""
    property string symbol:""
    property bool armed:false
    readonly property var player:Mpris.players.values.find(p=>p.isPlaying) || null
    readonly property string songName:player ? player.trackTitle||"" : ""
    readonly property bool unplugged:UPower.onBattery
    readonly property string mode:info.title||""
    readonly property int count:Notifs.count
    function show(icon,label) {
        if(!allowed||!armed||!label)return
        symbol=icon;message=label;life.restart()
    }
    onSongNameChanged:if(!FrostState.busy)show("music_note",songName)
    onModeChanged:show("tune",mode)
    onUnpluggedChanged:show("battery_full",(unplugged?"En batería":"Conectada")+"  ·  "+Math.round((UPower.displayDevice?.percentage||0)*100)+" %")
    onCountChanged:if(count>0&&!Notifs.silenced&&!FrostState.busy)show("auto_awesome",count===1?"Una notificación":count+" notificaciones")
    Timer{interval:5000;running:true;onTriggered:island.armed=true}
    Timer{id:life;interval:2600}
    visible:allowed && (life.running||pill.opacity>0.01)
    anchors.top:true
    margins.top:Theme.dp(8)
    exclusionMode:ExclusionMode.Normal
    exclusiveZone:0
    mask:Region{}
    WlrLayershell.layer:WlrLayer.Overlay
    WlrLayershell.keyboardFocus:WlrKeyboardFocus.None
    implicitWidth:Theme.dp(342);implicitHeight:Theme.dp(52)
    color:"transparent"
    Rectangle {
        id:pill;anchors.centerIn:parent
        radius:height/2;height:Theme.dp(42)
        width:life.running?Math.min(parent.width,txt.implicitWidth+Theme.dp(66)):Theme.dp(52)
        color:Theme.surfaceHigh;border.color:Theme.alpha(Theme.primary,.24);clip:true
        opacity:life.running?1:0
        Behavior on width{NumberAnimation{duration:270;easing.type:Easing.OutCubic}}
        Behavior on opacity{NumberAnimation{duration:160}}
        Icon{x:Theme.dp(15);size:Theme.dp(20);anchors.verticalCenter:parent.verticalCenter;name:island.symbol;color:Theme.primary}
        Text{id:txt;x:Theme.dp(45);anchors.verticalCenter:parent.verticalCenter;width:Math.max(0,parent.width-x-Theme.dp(14))
            text:island.message;textFormat:Text.PlainText;elide:Text.ElideRight;color:Theme.text;font.family:Theme.fontFamily;font.pixelSize:Theme.fontTitle}
    }
}
