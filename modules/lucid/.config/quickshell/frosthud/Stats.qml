import QtQuick

Rectangle {
    id: card
    property bool teto:false
    property var dataPoint: ({})
    readonly property color accent:teto?"#ff739d":"#1cdeff"
    readonly property color rule:Qt.alpha(accent,.62)
    readonly property color ink:"#f5f7ff"
    readonly property var m:dataPoint
    width:316; height:369; radius:18; antialiasing:true
    border.width:1.25; border.color:teto?"#fb81a0":"#83c9e9"
    gradient:Gradient {
        GradientStop {position:0;color:card.teto?"#f21b0812":"#f00d1927"}
        GradientStop {position:1;color:card.teto?"#ed0b0209":"#ed040b11"}
    }
    function val(n,unit="") {return Number.isFinite(n)?String(n)+unit:"—"}
    component Label: Text {
        color:card.ink; font.family:"Noto Sans"; font.pixelSize:17; font.weight:Font.DemiBold
        textFormat:Text.PlainText
        verticalAlignment:Text.AlignVCenter; fontSizeMode:Text.Fit; minimumPixelSize:12
    }
    component Rule: Rectangle { x:18; width:280; height:1; color:card.rule }
    Image {
        x:16; y:card.teto?2:8; width:61; height:card.teto?49:35
        source:card.teto?"Teto.png":"Fuji.png"
        fillMode:Image.PreserveAspectFit
    }
    Label {x:93;y:12;height:26;text:"TUF FROST";font.letterSpacing:3;font.pixelSize:15;font.bold:true}
    Rectangle {
        x:282;y:16;width:18;height:18;radius:9;color:Qt.alpha(card.accent,.12)
        Rectangle {
            anchors.centerIn:parent;width:10;height:10;radius:5
            color:Number.isFinite(card.m.fps)?card.accent:"#83909c"
        }
    }
    Row {
        x:19;y:49;spacing:8
        Label {
            width:Math.min(130,implicitWidth);height:60
            font.pixelSize:51;font.weight:Font.Black;color:card.accent
            text:card.val(card.m.fps)
        }
        Label {y:25;height:31;text:"FPS";font.pixelSize:18;font.bold:true}
    }
    Rectangle {x:201;y:54;width:1;height:52;color:card.rule}
    Label {x:209;y:49;width:94;height:22;horizontalAlignment:Text.AlignHCenter;text:"1% LOW";font.pixelSize:14;color:"#cdd1dc"}
    Label {x:209;y:70;width:94;height:34;horizontalAlignment:Text.AlignHCenter;text:card.val(card.m.low);font.pixelSize:25;font.bold:true}
    Rule {y:119}
    Repeater {
        model:["GPU","CPU","VRAM","RAM"]
        Item {
            id: line
            required property int index
            required property string modelData
            x:18; y:127+index*36; width:280; height:34
            Canvas {
                x:2;y:5;width:43;height:24
                property color stroke:card.accent
                onStrokeChanged:requestPaint()
                onPaint:{
                    const c=getContext("2d")
                    c.clearRect(0,0,width,height)
                    c.strokeStyle=stroke;c.lineWidth=1.8;c.lineJoin="round";c.lineCap="round"
                    function seg(x,y,X,Y) { c.beginPath();c.moveTo(x,y);c.lineTo(X,Y);c.stroke() }
                    if(line.index===0) {
                        c.strokeRect(3,4,34,16)
                        seg(1,3,1,21);seg(38,9,40,9);seg(38,15,40,15)
                        for(let x of [12,28]){
                            c.beginPath();c.arc(x,12,5.5,0,Math.PI*2);c.stroke()
                            for(let i=0;i<5;i++)seg(x,12,x+5*Math.cos(i*1.257),12+5*Math.sin(i*1.257))
                        }
                    } else if(line.index===1){
                        c.strokeRect(12,4,16,16);c.strokeRect(16,8,8,8)
                        for(let i=0;i<4;i++){
                            const a=14+i*4
                            seg(a,1,a,4);seg(a,20,a,23);seg(9,a-8,12,a-8);seg(28,a-8,31,a-8)
                        }
                    } else {
                        c.strokeRect(2,5,36,13)
                        for(let i=0;i<4;i++)c.strokeRect(5+i*8,8,5,6)
                        for(let i=0;i<9;i++)seg(4+i*4,18,4+i*4,21)
                    }
                }
            }
            Label {x:60;height:34;text:line.modelData;font.pixelSize:16;font.bold:true}
            Label {
                visible:line.index<2;x:128;width:72;height:34
                horizontalAlignment:Text.AlignRight
                text:card.val(line.index===0?card.m.gpu:card.m.cpu,"%")
            }
            Label {
                x:line.index<2?203:114;width:280-x;height:34;horizontalAlignment:Text.AlignRight
                text:line.index<2?card.val(line.index===0?card.m.gpuTemp:card.m.cpuTemp,"°C"):
                     line.index===2?(Number.isFinite(card.m.vram)?card.m.vram+" / "+card.val(card.m.capacity)+" GB":"—"):
                     card.val(card.m.ram," GB")
            }
        }
    }
    Rule {y:280}
    Label {x:18;y:286;height:28;text:"Frametime";font.pixelSize:16}
    Label {x:164;y:286;height:28;width:134;horizontalAlignment:Text.AlignRight;color:card.accent;text:card.val(card.m.ms," ms")}
    Canvas {
        x:18;y:318;width:280;height:38
        property var values:card.m.graph || []
        property color tint:card.accent
        onValuesChanged:requestPaint()
        onTintChanged:requestPaint()
        onPaint:{
            const c=getContext("2d")
            c.clearRect(0,0,width,height)
            if(values.length<2)return
            const max=Math.max(16.67,...values)
            c.beginPath()
            for(let i=0;i<values.length;++i){
                const x=i*width/(values.length-1), y=height-3-values[i]*(height-6)/max
                if(i)c.lineTo(x,y);else c.moveTo(x,y)
            }
            c.strokeStyle=tint;c.lineWidth=1.6;c.stroke()
            c.lineTo(width,height);c.lineTo(0,height);c.closePath()
            const fade=c.createLinearGradient(0,0,0,height)
            fade.addColorStop(0,Qt.alpha(tint,.54));fade.addColorStop(1,Qt.alpha(tint,0))
            c.fillStyle=fade;c.fill()
        }
    }
}
