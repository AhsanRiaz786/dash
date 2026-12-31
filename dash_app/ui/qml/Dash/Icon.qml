import QtQuick

// One icon. When it becomes another one, it closes and the new one springs open.
Image {
    id: root
    property string name: ""
    property int size: 18
    property color color: Theme.c.ink
    // The second tone: the brand's next to plain ink, and otherwise the icon's own colour.
    property color second: name === "star" && !fill ? color : [Theme.c.ink, Theme.c.soft, Theme.c.faint, Theme.c.warmInk, Theme.c.brand].some(one => Qt.colorEqual(one, color)) ? Theme.c.warm : color
    readonly property string address: "image://icon/" + drawn + "/" + String(color).slice(-6) + "/" + String(second).slice(-6)
    property bool fill: false      // full, for a star, a pin or a heart that is chosen
    property string drawn: ""
    property bool empty: false     // something else draws it for now
    property bool filled: false
    readonly property bool moves: Theme.motion && drawn !== "" && name !== "" && visible
    function change() { if (moves) turn.restart(); else { if (turn.running) { turn.stop(); scale = 1 } drawn = name; filled = fill } }
    onNameChanged: change()
    onFillChanged: change()
    Component.onCompleted: change()
    SequentialAnimation {
        id: turn
        NumberAnimation { target: root; property: "scale"; to: 0.35; duration: 80; easing.type: Easing.InCubic }
        ScriptAction { script: { root.drawn = root.name; root.filled = root.fill } }
        NumberAnimation { target: root; property: "scale"; to: 1; duration: 260; easing.type: Easing.OutBack; easing.overshoot: 2 }
    }

    width: size
    height: size
    sourceSize: Qt.size(size * Screen.devicePixelRatio, size * Screen.devicePixelRatio)
    source: drawn && !empty ? address + (filled ? "/solid" : "") : ""
    Accessible.ignored: true
}
