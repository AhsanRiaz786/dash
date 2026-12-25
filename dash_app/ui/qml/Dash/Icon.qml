import QtQuick

// One icon. When it becomes another one, it closes and the new one springs open.
Image {
    id: root
    property string name: ""
    property int size: 18
    property color color: Theme.c.ink
    property bool fill: name === "square"      // solid, for what is kept or running, and for stop
    property bool chosen: false    // a soft area behind the lines
    property string drawn: ""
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
    source: drawn ? "image://icon/" + drawn + "/" + String(color).slice(-6) + (filled ? "/solid" : chosen ? "/chosen" : "") : ""
    Accessible.ignored: true
}
