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
    property string hint: ""          // shown when the pointer rests on it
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
    function strong(colour) { return !!colour && (Qt.colorEqual(colour, pal.brand) || Qt.colorEqual(colour, pal.call)) }      // a full ground
    function over(colour) { return !!colour && (Qt.colorEqual(colour, pal.overBrand) || Qt.colorEqual(colour, "#2B1204")) }     // words that stand on it
    implicitWidth: row.implicitWidth + (small ? 32 : 40) + (busy && wait ? Math.max(0, full.advanceWidth - label.implicitWidth) : 0)
    // New words make it wider or narrower in one movement, and what stands beside it glides along.
    property bool settled: false
    function settle() { settled = true }      // by its name, so nothing is called when the button is gone by then
    Component.onCompleted: Qt.callLater(root.settle)
    Behavior on implicitWidth { enabled: root.settled && root.visible && Theme.motion; NumberAnimation { duration: 210; easing.type: Easing.OutCubic } }
    TextMetrics { id: full; text: root.text; font: label.font }
    implicitHeight: small ? 36 : 40
    opacity: enabled || off ? 1 : 0.6
    activeFocusOnTab: true
    readonly property real round: height / 2
    scale: down && !pal.soft_ ? 0.96 : 1
    // A plump button is squeezed flat and springs back.
    property real squeeze: down && pal.soft_ ? 1 : 0
    Behavior on squeeze { enabled: Theme.motion; Spring { lively: true } }
    // A glass one leans towards the pointer and stretches a little on the way, like a drop.
    readonly property bool leans: pal.glass && Theme.motion && enabled && mouse.containsMouse
    property real pullX: leans ? (mouse.mouseX / width - 0.5) * 2 : 0
    property real pullY: leans ? (mouse.mouseY / height - 0.5) * 2 : 0
    Behavior on pullX { enabled: Theme.motion && root.pal.glass; Spring { lively: true; epsilon: 0.004 } }
    Behavior on pullY { enabled: Theme.motion && root.pal.glass; Spring { lively: true; epsilon: 0.004 } }
    transform: [
        Scale { origin { x: root.width / 2; y: root.height / 2 } xScale: 1 + root.squeeze * 0.03 + Math.abs(root.pullX) * 0.025 - Math.abs(root.pullY) * 0.01; yScale: 1 - root.squeeze * 0.1 + Math.abs(root.pullY) * 0.05 - Math.abs(root.pullX) * 0.015 },
        Translate { x: root.pullX * 3; y: root.pullY * 2 }
    ]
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
        color: root.off || root.pal.glass && root.kind === "plain" ? Qt.alpha(root.fills[root.kind], 0) : root.fills[root.kind]
        Glass { active: root.pal.glass && root.kind === "plain" && !root.off; pal: root.pal; radius: root.round; color: root.pal.raised; much: 0.55; lens: 13 }
        // The colour comes before the words turn light, and leaves after they are dark again, so they can always be read.
        Behavior on color { id: ground; enabled: root.settled; SequentialAnimation { PauseAnimation { duration: root.strong(ground.targetValue) ? 0 : Theme.ms(40) } ColorAnimation { duration: Theme.ms(140) } } }
        border.width: root.pal.glass && root.kind === "plain" ? 0 : 1
        border.color: root.kind === "plain" || root.off ? root.pal.line : root.fills[root.kind]
        Behavior on border.color { enabled: root.settled; ColorAnimation { duration: Theme.ms(140) } }
        Rectangle {
            anchors.fill: parent
            radius: parent.radius
            color: root.kind === "main" || root.kind === "warm" ? "#FFFFFF" : root.pal.plump ? root.pal.warm : root.pal.ink
            opacity: root.down ? 0.12 : root.hovered && root.enabled ? 0.065 : 0
            Behavior on opacity { NumberAnimation { duration: Theme.ms(140) } }
        }
        Rectangle {
            visible: !root.off && (root.kind === "main" || root.kind === "warm" || root.kind === "plain")
            // A line of light along the top. It fades out where the corners begin.
            id: shine
            readonly property color light: root.kind === "plain" ? root.pal.topLight : "#FFFFFF"
            x: root.round * 0.6; y: 1; width: parent.width - x * 2; height: 1
            gradient: Gradient {
                orientation: Gradient.Horizontal
                GradientStop { position: 0; color: Qt.alpha(shine.light, 0) }
                GradientStop { position: 0.2; color: shine.light }
                GradientStop { position: 0.8; color: shine.light }
                GradientStop { position: 1; color: Qt.alpha(shine.light, 0) }
            }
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
            LiveIcon { visible: opacity > 0; opacity: parent.ball ? 0 : root.busy ? 0.55 : 1; name: root.icon; size: 17; color: label.color; lively: root.hovered && root.enabled; Behavior on opacity { NumberAnimation { duration: Theme.ms(180) } } }
            Orb { anchors.centerIn: parent; opacity: parent.ball ? 1 : 0; visible: opacity > 0; on: parent.ball; doing: root.doing || "working"; ink: root.ink; Behavior on opacity { NumberAnimation { duration: Theme.ms(220) } } }
        }
        Item {
            implicitWidth: label.implicitWidth; implicitHeight: label.implicitHeight; anchors.verticalCenter: parent.verticalCenter
            Txt {
                id: label
                opacity: roll.playing ? 0 : 1
                text: root.busy && root.wait ? root.wait : root.text; kind: "strong"; font.weight: Font.Medium; color: root.ink; wrapMode: Text.NoWrap
                Behavior on color { id: words; enabled: root.settled; SequentialAnimation { PauseAnimation { duration: root.over(words.targetValue) ? Theme.ms(90) : 0 } ColorAnimation { duration: Theme.ms(40) } } }
                font.pixelSize: root.small ? 13 : 14
            }
            Roll { id: roll; of: label; lively: root.hovered && root.enabled && !root.busy }
        }
        LiveIcon { visible: root.next; name: "chevron-right"; size: 15; color: label.color; lively: root.hovered && root.enabled; anchors.verticalCenter: parent.verticalCenter }
    }
    MouseArea {
        id: mouse
        anchors.fill: parent
        hoverEnabled: true
        cursorShape: Qt.PointingHandCursor
        onClicked: root.press()
    }
    Hint { text: root.hint; shown: mouse.containsMouse && !mouse.pressed && root.enabled && !root.busy; pal: root.pal }
}
