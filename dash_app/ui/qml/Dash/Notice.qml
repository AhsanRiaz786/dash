import QtQuick

// Something went wrong, or needs attention: what, how to fix it, and one button.
Rectangle {
    id: root
    property var problem: null        // { title, fix, kind }
    property string action: ""
    property string other: ""          // a second, quieter button
    property bool warm: false
    property bool closable: false
    readonly property var icons: ({ offline: "wifi-off", bad_key: "key-round", no_key: "key-round", limit: "clock", timeout: "clock", daily: "clock", busy: "clock", server: "plug", quota: "gauge", model_gone: "cpu", no_model: "cpu", no_models: "download", wait: "clock", document: "file-text", silent: "ear", permission: "lock", info: "info" })
    signal acted()
    signal otherActed()
    signal closed()

    property bool wanted: !!problem
    property var last: null              // what it said, for as long as it folds away
    onProblemChanged: if (problem) last = problem
    readonly property var told: problem ?? last
    property real grown: wanted ? 1 : 0
    Behavior on grown { enabled: Theme.motion; NumberAnimation { duration: root.wanted ? 460 : 240; easing { type: root.wanted ? Easing.OutBack : Easing.OutCubic; overshoot: 0.9 } } }
    readonly property real gap: parent?.spacing ?? 0
    visible: wanted || grown > 0.01
    implicitHeight: (Math.max(words.implicitHeight, button.visible ? button.height : 0) + 26 + gap) * grown - gap
    opacity: Math.min(1, grown * 1.4)
    scale: 0.94 + 0.06 * grown
    enabled: wanted
    clip: grown < 0.99
    radius: Theme.radius
    color: warm ? Theme.c.warmTint : Theme.c.badTint
    border { width: 1; color: Qt.alpha(warm ? Theme.c.warm : Theme.c.bad, 0.35) }
    Accessible.role: Accessible.AlertMessage
    Accessible.name: told ? told.title + " " + told.fix : ""

    Icon {
        id: mark
        x: 15; y: 14; size: 18
        name: root.icons[root.told?.kind ?? ""] ?? "triangle-alert"
        color: root.warm ? Theme.c.warmInk : Theme.c.bad
    }
    Column {
        id: words
        anchors { left: mark.right; leftMargin: 11; right: more.visible ? more.left : button.visible ? button.left : close.visible ? close.left : parent.right; rightMargin: 14; verticalCenter: parent.verticalCenter }
        spacing: 1
        Txt { width: parent.width; text: root.told?.title ?? ""; kind: "strong"; Accessible.ignored: true }
        Even { width: parent.width; text: root.told?.fix ?? ""; kind: "small"; color: Theme.c.soft; visible: text !== ""; Accessible.ignored: true }
        Txt {
            // Opens the feedback page, which is told nothing about what went wrong.
            id: tell
            visible: !root.warm && !Live.on && root.told?.kind !== "document"; topPadding: 3     // a file Dash cannot read is no fault of Dash
            text: "Report this problem"; kind: "small"; color: over.containsMouse || activeFocus ? Theme.c.ink : Theme.c.soft; font.underline: true
            activeFocusOnTab: true
            Accessible.role: Accessible.Link
            Accessible.name: "Report this problem. Opens the feedback page"
            Accessible.onPressAction: root.Window.window.feedback("problem")
            Keys.onReturnPressed: root.Window.window.feedback("problem")
            FocusRing { target: tell; radius: 6 }
            MouseArea { id: over; anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor; onClicked: root.Window.window.feedback("problem") }
            Hint { text: "Opens the feedback page"; shown: over.containsMouse }
        }
    }
    Push { id: more; visible: root.other !== ""; text: root.other; small: true; kind: "ghost"; anchors { right: button.visible ? button.left : parent.right; rightMargin: 4; verticalCenter: parent.verticalCenter } onClicked: root.otherActed() }
    Push {
        id: button
        visible: root.action !== ""
        text: root.action; small: true; next: true
        anchors { right: close.visible ? close.left : parent.right; rightMargin: close.visible ? 4 : 12; verticalCenter: parent.verticalCenter }
        onClicked: root.acted()
    }
    IconPush {
        id: close
        visible: root.closable
        icon: "x"; hint: "Dismiss"; size: 30; iconSize: 15
        anchors { right: parent.right; rightMargin: 9; verticalCenter: parent.verticalCenter }
        onClicked: root.closed()
    }
}
