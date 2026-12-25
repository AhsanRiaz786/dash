import QtQuick
import QtQuick.Effects

// The button. Kinds: main, plain, ghost, bad, warm.
Item {
    id: root

    property string text: ""
    property string icon: ""
    property string kind: "plain"
    property bool next: false
    property bool busy: false
    property string wait: ""          // the words while it is busy; the button keeps its width
    property bool small: false
    property var pal: Theme.c
    property alias hovered: mouse.containsMouse
    readonly property bool down: mouse.pressed && enabled || keyDown
    property bool keyDown: false
    signal clicked()

    readonly property var fills: ({ main: pal.brand, warm: pal.warm, bad: pal.badTint, plain: pal.raised, ghost: "transparent" })
    readonly property color ink: off ? pal.faint : kind === "main" ? pal.overBrand : kind === "warm" ? "#2B1204" : kind === "bad" ? pal.bad : pal.ink

    readonly property bool off: !enabled && kind !== "ghost"
    implicitWidth: row.implicitWidth + (small ? 24 : 34) + (busy && wait ? Math.max(0, full.advanceWidth - label.implicitWidth) : 0)
    TextMetrics { id: full; text: root.text; font: label.font }
    implicitHeight: small ? 32 : 40
    opacity: enabled || off ? 1 : 0.6
    activeFocusOnTab: true
    scale: down ? 0.965 : 1
    Behavior on scale {
        enabled: Theme.motion
        NumberAnimation { duration: root.down ? 90 : 320; easing.type: root.down ? Easing.OutQuad : Easing.OutBack; easing.overshoot: 2.2 }
    }

    Accessible.role: Accessible.Button
    Accessible.name: text
    Accessible.onPressAction: root.press()

    function press() { if (enabled && !busy) clicked() }
    Keys.onPressed: event => {
        if (event.key === Qt.Key_Space || event.key === Qt.Key_Return || event.key === Qt.Key_Enter) {
            keyDown = true; event.accepted = true
        }
    }
    Keys.onReleased: event => {
        if (keyDown && !event.isAutoRepeat) { keyDown = false; event.accepted = true; press() }
    }

    FocusRing { target: root; radius: 11 }
    Rectangle {
        id: face
        anchors.fill: parent
        radius: 11
        color: root.off ? root.pal.sunk : root.fills[root.kind]
        border.width: root.kind === "plain" || root.off ? 1 : 0
        border.color: root.pal.line
        Rectangle {
            anchors.fill: parent
            radius: parent.radius
            color: root.kind === "main" || root.kind === "warm" ? "#FFFFFF" : root.pal.ink
            opacity: root.down ? 0.12 : root.hovered && root.enabled ? 0.065 : 0
            Behavior on opacity { NumberAnimation { duration: Theme.ms(140) } }
        }
        Rectangle {
            visible: !root.off && (root.kind === "main" || root.kind === "warm" || root.kind === "plain")
            x: 10; y: 1; width: parent.width - 20; height: 1
            color: root.kind === "plain" ? root.pal.topLight : "#FFFFFF"
            opacity: root.kind === "plain" ? 0.9 : 0.28
        }
    }
    Row {
        id: row
        anchors.centerIn: parent
        spacing: 8
        Item {
            visible: root.busy || root.icon !== ""
            width: 17; height: 17
            anchors.verticalCenter: parent.verticalCenter
            Icon {
                visible: !root.busy
                name: root.icon; size: 17; color: root.ink
                scale: root.hovered && root.enabled && !root.down ? 1.12 : 1
                rotation: root.hovered && root.enabled && !root.next ? -5 : 0
                Behavior on scale { NumberAnimation { duration: Theme.ms(260); easing.type: Easing.OutBack } }
                Behavior on rotation { NumberAnimation { duration: Theme.ms(260); easing.type: Easing.OutBack } }
            }
            Working { anchors.centerIn: parent; visible: root.busy; color: root.ink }
        }
        Txt {
            id: label
            text: root.busy && root.wait ? root.wait : root.text; kind: "strong"; color: root.ink; wrapMode: Text.NoWrap
            font.pixelSize: root.small ? 13 : 14
            anchors.verticalCenter: parent.verticalCenter
        }
        Icon {
            visible: root.next
            name: "chevron-right"; size: 16; color: root.ink; weight: 2.2
            anchors.verticalCenter: parent.verticalCenter
            transform: Translate {
                x: root.hovered && root.enabled ? 3 : 0
                Behavior on x { NumberAnimation { duration: Theme.ms(260); easing.type: Easing.OutBack } }
            }
        }
    }
    MouseArea {
        id: mouse
        anchors.fill: parent
        hoverEnabled: true
        cursorShape: Qt.PointingHandCursor
        onClicked: root.press()
    }
}
