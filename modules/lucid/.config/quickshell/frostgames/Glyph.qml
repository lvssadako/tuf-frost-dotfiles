import QtQuick
import QtQuick.Shapes
import "Symbols.js" as Symbols

Item {
    id: icon
    property string name
    property color color: "white"
    property int size: 24
    property bool filled: false
    readonly property var paths: Symbols.p[name] || []
    implicitWidth: size
    implicitHeight: size
    Shape {
        width: 24; height: 24
        transform: Scale { xScale: icon.size / 24; yScale: icon.size / 24 }
        ShapePath {
            strokeWidth: 0
            strokeColor: "transparent"
            fillColor: icon.color
            PathSvg { path: icon.paths[icon.filled ? 1 : 0] || icon.paths[0] || "" }
        }
    }
}
