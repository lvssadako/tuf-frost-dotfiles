import QtQuick
import Quickshell.Widgets

// The shader used by ClippingRectangle needs the accelerated scene graph.
// Keep the same children visible on software renderers.
Item {
    id: frame
    property real radius: 0
    property color color: "transparent"
    default property alias contents: inside.data
    property Item mask: Loader {
        parent: frame
        anchors.fill: parent
        sourceComponent: GraphicsInfo.api === GraphicsInfo.Software ? fallback : accelerated
    }
    property Component fallback: Component {
        Rectangle { color:frame.color; clip:true }
    }
    property Component accelerated: Component {
        ClippingRectangle { color:frame.color; radius:frame.radius }
    }
    property Item body: Item {
        id: inside
        parent: frame.mask.item?.contentItem ?? frame.mask.item
        anchors.fill: parent
    }
}
