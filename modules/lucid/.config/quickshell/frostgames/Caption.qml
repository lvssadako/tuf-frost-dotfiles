import QtQuick
Text {
    property int px: 20
    property bool strong: false
    textFormat: Text.PlainText
    font.family: "Noto Sans"
    font.pixelSize: px
    font.weight: strong ? Font.Bold : Font.Medium
    color: "#f6f7ff"
    elide: Text.ElideRight
    verticalAlignment: Text.AlignVCenter
}
