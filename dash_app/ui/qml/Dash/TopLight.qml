import QtQuick

// The soft light along the top edge of a card. It fades out before the corners.
Rectangle {
    id: root
    property color light: Theme.c.topLight
    property real corner: Theme.radius
    x: corner * 0.6; y: 1; width: parent.width - x * 2; height: 1
    gradient: Gradient {
        orientation: Gradient.Horizontal
        GradientStop { position: 0; color: Qt.alpha(root.light, 0) }
        GradientStop { position: Math.min(0.3, 26 / Math.max(1, root.width)); color: root.light }
        GradientStop { position: 1 - Math.min(0.3, 26 / Math.max(1, root.width)); color: root.light }
        GradientStop { position: 1; color: Qt.alpha(root.light, 0) }
    }
}
