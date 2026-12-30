import QtQuick
import QtQuick.Controls.Basic as C

C.AbstractButton {
    id: control
    property color ink: "#f4f5ff"
    property color paint: "transparent"
    property color edge: "transparent"
    property string glyph: ""
    property bool filled: false
    property int glyphSize: 24
    property int px: 20
    property bool strong: false
    property string hint: ""
    property bool alignLeft: false
    property int rounding: 14
    activeFocusOnTab: true
    focusPolicy: Qt.TabFocus
    Accessible.name: text || hint
    hoverEnabled: true
    padding: 0
    implicitHeight: 48
    implicitWidth: label.implicitWidth + (glyph ? glyphSize + (text ? 12 : 0) : 0) + 36
    opacity: enabled ? 1 : 0.5
    C.ToolTip.visible: hovered && hint !== ""
    C.ToolTip.text: hint
    C.ToolTip.delay: 500
    HoverHandler { cursorShape: Qt.PointingHandCursor }
    background: Rectangle {
        radius: control.rounding
        color: control.down ? Qt.tint(control.paint,"#40ffffff") : control.hovered ? Qt.tint(control.paint,"#20ffffff") : control.paint
        border.color: control.visualFocus ? "#ffffff" : control.edge
        border.width: control.visualFocus ? 2 : 1
        Behavior on color { ColorAnimation {duration:110} }
    }
    contentItem: Item {
        Row {
            x: control.alignLeft ? 16 : (parent.width-width)/2
            anchors.verticalCenter: parent.verticalCenter
            spacing: 12
            Glyph {
                visible: !!control.glyph
                name: control.glyph
                filled: control.filled
                size: control.glyphSize
                color: control.ink
                anchors.verticalCenter: parent.verticalCenter
            }
            Caption {
                id: label
                visible: !!text
                text: control.text
                width: Math.min(implicitWidth,Math.max(0,control.width-(control.glyph ? control.glyphSize+12 : 0)-26))
                strong: control.strong; px: control.px
                color: control.ink
                anchors.verticalCenter: parent.verticalCenter
            }
        }
    }
}
