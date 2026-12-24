import QtQuick

// A small screen. Click a corner and the overlay moves there.
Item {
    id: root
    implicitWidth: 168; implicitHeight: 104
    readonly property string corner: Prefs.v.overlay_corner
    Rectangle { anchors.fill: parent; radius: 12; color: Theme.c.sunk; border { width: 1; color: Theme.c.line } }
    Rectangle {
        id: small
        width: 46; height: 28; radius: 7; color: Theme.c.brand
        visible: root.corner !== "custom"
        x: root.corner.endsWith("left") ? 9 : root.width - width - 9
        y: root.corner.startsWith("bottom") ? root.height - height - 9 : 9
        Behavior on x { enabled: Theme.motion; SpringAnimation { spring: 4.4; damping: 0.36; mass: 0.7 } }
        Behavior on y { enabled: Theme.motion; SpringAnimation { spring: 4.4; damping: 0.36; mass: 0.7 } }
        Column { anchors.centerIn: parent; spacing: 4; Repeater { model: [26, 18]; Rectangle { required property int modelData; width: modelData; height: 3; radius: 1.5; color: Theme.c.overBrand; opacity: 0.85 } } }
    }
    Repeater {
        model: ["top-left", "top-right", "bottom-left", "bottom-right"]
        Item {
            id: spot
            required property string modelData
            required property int index
            x: index % 2 ? root.width / 2 : 0; y: index > 1 ? root.height / 2 : 0
            width: root.width / 2; height: root.height / 2
            activeFocusOnTab: true
            Accessible.role: Accessible.RadioButton
            Accessible.name: modelData.replace("-", " ")
            Accessible.checked: root.corner === modelData
            Accessible.onPressAction: Prefs.set("overlay.corner", modelData)
            Keys.onSpacePressed: Prefs.set("overlay.corner", modelData)
            Keys.onReturnPressed: Prefs.set("overlay.corner", modelData)
            FocusRing { target: spot; anchors.margins: 3; radius: 9 }
            Rectangle { visible: over.containsMouse && root.corner !== spot.modelData; width: 46; height: 28; radius: 7; color: "transparent"; border { width: 1.5; color: Theme.c.faint } x: spot.index % 2 ? parent.width - 55 : 9; y: spot.index > 1 ? parent.height - 37 : 9 }
            MouseArea { id: over; anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor; onClicked: Prefs.set("overlay.corner", spot.modelData) }
        }
    }
}
