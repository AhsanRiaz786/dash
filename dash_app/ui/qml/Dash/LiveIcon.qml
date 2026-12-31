import QtQuick

// An icon on something you can press. Its parts make one small move of their own, then settle back.
Icon {
    id: root
    property bool lively: false     // the pointer is on it, or it is held down
    // Its parts take over for as long as they move: the lid lifts, the hand goes round.
    property bool playing: false
    onLivelyChanged: if (lively && Theme.motion && !bars && !filled && Icons.parts(drawn).length) playing = true
    onDrawnChanged: playing = false
    Loader {
        anchors.fill: parent
        active: root.playing
        sourceComponent: Item {
            property int moving: Icons.parts(root.drawn).length
            Repeater {
                model: Icons.parts(root.drawn)
                Image {
                    id: part
                    required property var modelData
                    required property int index
                    readonly property var move: Icons.moves[modelData[2]] ?? [0, {}]
                    readonly property var now: Icons.moment(move[1], clock)
                    readonly property real unit: root.width / 256
                    property real clock: 0
                    anchors.fill: parent
                    source: root.address + "/" + index; sourceSize: root.sourceSize
                    opacity: now.o
                    transform: [
                        Scale { origin { x: (part.modelData[3] ?? 128) * part.unit; y: (part.modelData[4] ?? 128) * part.unit } xScale: part.now.w; yScale: part.now.h },
                        Rotation { origin { x: (part.modelData[3] ?? 128) * part.unit; y: (part.modelData[4] ?? 128) * part.unit } angle: part.now.r },
                        Translate { x: part.now.x * part.unit; y: part.now.y * part.unit }
                    ]
                    SequentialAnimation {
                        running: true
                        PauseAnimation { duration: (part.modelData[5] ?? 0) * 55 }
                        NumberAnimation { target: part; property: "clock"; to: 1; duration: part.move[0] }
                        ScriptAction { script: if (--part.parent.moving <= 0) root.playing = false }
                    }
                }
            }
        }
    }
    // The bars of the sound icon jump one by one, and go on while Dash listens.
    property bool sounding: false
    readonly property bool bars: drawn === "audio-lines" && Theme.motion && (lively || sounding)
    empty: bars || playing
    Repeater {
        model: root.bars ? [[21.3, 106.7, 138.7], [64, 64, 181.3], [106.7, 32, 224], [149.3, 85.3, 160], [192, 53.3, 192], [234.7, 106.7, 138.7]] : 0
        Rectangle {
            id: bar
            required property var modelData
            required property int index
            property real part: 1
            readonly property real unit: root.width / 256
            width: 19 * unit; height: (modelData[2] - modelData[1] + 19) * unit * part; radius: width / 2
            x: modelData[0] * unit - width / 2; y: (modelData[1] + modelData[2]) / 2 * unit - height / 2; color: root.color; antialiasing: true
            SequentialAnimation on part {
                loops: Animation.Infinite
                PauseAnimation { duration: 60 * bar.index }
                NumberAnimation { to: 0.42; duration: 190; easing.type: Easing.InOutSine }
                NumberAnimation { to: 1.12; duration: 210; easing.type: Easing.InOutSine }
                NumberAnimation { to: 1; duration: 150; easing.type: Easing.InOutSine }
                PauseAnimation { duration: 60 * (5 - bar.index) }
            }
        }
    }
}
