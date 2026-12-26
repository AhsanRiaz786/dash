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
    property string doing: "working"  // the kind of work it waits for, or nothing when something else shows it
    property bool small: false
    property var pal: Theme.c
    property alias hovered: mouse.containsMouse
    readonly property bool down: mouse.pressed && enabled || keyDown
    property bool keyDown: false
    signal clicked()

    readonly property var fills: ({ main: pal.brand, warm: pal.plump ? pal.brand : pal.call, bad: pal.badTint, plain: pal.raised, ghost: "transparent" })
    readonly property color ink: off ? pal.faint : kind === "main" || kind === "warm" && pal.plump ? pal.overBrand : kind === "warm" ? "#2B1204" : kind === "bad" ? pal.bad : pal.ink

    readonly property bool off: !enabled && kind !== "ghost"
    implicitWidth: row.implicitWidth + (small ? 32 : 40) + (busy && wait ? Math.max(0, full.advanceWidth - label.implicitWidth) : 0)
    TextMetrics { id: full; text: root.text; font: label.font }
    implicitHeight: small ? 36 : 40
    opacity: enabled || off ? 1 : 0.6
    activeFocusOnTab: true
    readonly property real round: height / 2
    scale: down && !pal.plump ? 0.96 : 1
    // A plump button is squeezed flat and springs back.
    property real squeeze: down && pal.plump ? 1 : 0
    Behavior on squeeze { enabled: Theme.motion; Spring { lively: true } }
    transform: Scale { origin { x: root.width / 2; y: root.height / 2 } xScale: 1 + root.squeeze * 0.03; yScale: 1 - root.squeeze * 0.1 }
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

    FocusRing { target: root; anchors.margins: -4; radius: height / 2; pal: root.pal }
    Slow { id: slow; on: root.busy }
    Rectangle {
        id: face
        anchors.fill: parent
        radius: root.round
        color: root.off ? "transparent" : root.fills[root.kind]
        border.width: root.kind === "plain" || root.off ? 1 : 0
        border.color: root.pal.line
        Rectangle {
            anchors.fill: parent
            radius: parent.radius
            color: root.kind === "main" || root.kind === "warm" ? "#FFFFFF" : root.pal.plump ? root.pal.warm : root.pal.ink
            opacity: root.down ? 0.12 : root.hovered && root.enabled ? 0.065 : 0
            Behavior on opacity { NumberAnimation { duration: Theme.ms(140) } }
        }
        Rectangle {
            visible: !root.off && (root.kind === "main" || root.kind === "warm" || root.kind === "plain")
            x: root.round; y: 1; width: parent.width - x * 2; height: 1      // it ends where the corners begin
            color: root.kind === "plain" ? root.pal.topLight : "#FFFFFF"
            opacity: root.kind === "plain" ? 0.9 : 0.28
        }
    }
    Row {
        id: row
        anchors.centerIn: parent
        spacing: 8
        Item {
            visible: root.icon !== "" || slow.past && root.busy && root.doing !== ""
            width: 17; height: 17
            anchors.verticalCenter: parent.verticalCenter
            readonly property bool ball: slow.past && root.busy && root.doing !== ""
            LiveIcon { visible: opacity > 0; opacity: parent.ball ? 0 : root.busy ? 0.55 : 1; name: root.icon; size: 17; color: root.ink; lively: root.hovered && root.enabled; Behavior on opacity { NumberAnimation { duration: Theme.ms(180) } } }
            Orb { anchors.centerIn: parent; opacity: parent.ball ? 1 : 0; visible: opacity > 0; on: parent.ball; doing: root.doing || "working"; ink: root.ink; Behavior on opacity { NumberAnimation { duration: Theme.ms(220) } } }
        }
        Txt {
            id: label
            text: root.busy && root.wait ? root.wait : root.text; kind: "strong"; font.weight: Font.Medium; color: root.ink; wrapMode: Text.NoWrap
            font.pixelSize: root.small ? 13 : 14
            anchors.verticalCenter: parent.verticalCenter
        }
        LiveIcon { visible: root.next; name: "chevron-right"; size: 15; color: root.ink; lively: root.hovered && root.enabled; anchors.verticalCenter: parent.verticalCenter }
    }
    MouseArea {
        id: mouse
        anchors.fill: parent
        hoverEnabled: true
        cursorShape: Qt.PointingHandCursor
        onClicked: root.press()
    }
}
