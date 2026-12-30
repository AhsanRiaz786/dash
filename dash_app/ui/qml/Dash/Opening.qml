import QtQuick
import QtQuick.Shapes

// The first moment: the puff runs along its trail while the pages get ready, dashes off, and the sheet is pulled up.
// A press or a key ends it at once.
Item {
    id: root
    property real far: 0.08           // how much of the way is done
    property real gone: 0             // 0 covers the window, 1 is out of sight
    property bool off: false
    readonly property color ink: "#2B130A"
    readonly property real size: Math.max(92, Math.min(150, width * 0.12))
    readonly property real tall: Math.max(76, Math.min(150, width * 0.125))      // the name
    signal lifting()
    signal done()

    function leave() { if (off) return; off = true; run.stop(); far = 1; root.lifting(); away.start() }
    Component.onCompleted: { forceActiveFocus(); run.start() }
    Keys.onPressed: event => { event.accepted = true; leave() }
    MouseArea { anchors.fill: parent; hoverEnabled: true; onPressed: root.leave() }
    SequentialAnimation {
        id: run
        PauseAnimation { duration: 90 }
        NumberAnimation { target: root; property: "far"; to: 1; duration: 1080; easing { type: Easing.BezierSpline; bezierCurve: [0.3, 0.1, 0.25, 1, 1, 1] } }
        PauseAnimation { duration: 220 }
        ScriptAction { script: root.leave() }
    }
    SequentialAnimation {
        id: away
        PauseAnimation { duration: 130 }
        NumberAnimation { target: root; property: "gone"; to: 1; duration: 640; easing { type: Easing.BezierSpline; bezierCurve: [0.7, 0, 0.2, 1, 1, 1] } }
        ScriptAction { script: root.done() }
    }
    Shape {
        // The sheet, with a lower edge that hangs in the middle.
        id: sheet
        readonly property real hang: Math.min(150, root.height * 0.2)
        width: root.width; height: root.height + hang
        y: -root.gone * (height + 4)
        preferredRendererType: Shape.CurveRenderer
        ShapePath {
            strokeWidth: -1
            fillGradient: RadialGradient {
                centerX: sheet.width / 2; centerY: root.height * 0.44; focalX: centerX; focalY: centerY; centerRadius: Math.max(root.width, root.height) * 0.56
                GradientStop { position: 0; color: "#FFF3E8" } GradientStop { position: 0.38; color: "#FFDDC2" } GradientStop { position: 0.7; color: "#FFC6A0" } GradientStop { position: 1; color: "#FFB585" }
            }
            startX: 0; startY: 0
            PathLine { x: sheet.width; y: 0 }
            PathLine { x: sheet.width; y: root.height }
            PathQuad { x: 0; y: root.height; controlX: sheet.width / 2; controlY: root.height + sheet.hang * 2 }
        }
    }
    Column {
        id: middle
        anchors.centerIn: parent
        anchors.verticalCenterOffset: -root.height * 0.02
        spacing: Math.max(10, root.height * 0.02)
        Row {
            anchors.horizontalCenter: parent.horizontalCenter
            opacity: root.off ? 0 : 1
            Behavior on opacity { NumberAnimation { duration: 180 } }
            Repeater {
                model: ["D", "a", "s", "h"]
                Text {
                    id: letter
                    required property string modelData
                    required property int index
                    property real up: 0
                    text: modelData; color: root.ink; Accessible.ignored: true
                    font { family: Theme.display; weight: Font.DemiBold; pixelSize: root.tall; letterSpacing: -0.05 * root.tall }
                    opacity: Math.min(1, up * 2)
                    transform: Translate { y: (1 - letter.up) * 46 }
                    SequentialAnimation on up { PauseAnimation { duration: letter.index * 60 } NumberAnimation { to: 1; duration: 560; easing { type: Easing.OutBack; overshoot: 1.4 } } }
                }
            }
        }
        Item {
            id: way
            anchors.horizontalCenter: parent.horizontalCenter
            width: Math.min(460, root.width * 0.5); height: root.size
            Rectangle {
                anchors.verticalCenter: parent.verticalCenter
                width: parent.width; height: 20; radius: 10; color: "#8CFFFFFF"
                opacity: root.off ? 0 : 1
                Behavior on opacity { NumberAnimation { duration: 180 } }
                Rectangle {
                    width: Math.max(20, parent.width * root.far); height: 20; radius: 10
                    gradient: Gradient { orientation: Gradient.Horizontal; GradientStop { position: 0; color: "#FF8F57" } GradientStop { position: 1; color: "#FF5D1C" } }
                }
            }
            Puff {
                id: runner
                property real step: 0
                size: root.size; looks: false
                mode: root.far > 0.97 ? "success" : "idle"
                x: way.width * root.far - size * 0.56 + (root.off ? leap : 0)
                property real leap: 0
                transform: [Translate { y: runner.step * -9 + 4 }, Rotation { origin { x: runner.size * 0.58; y: runner.size / 2 } angle: 3 - runner.step * 7 }]
                SequentialAnimation on step { running: !root.off; loops: Animation.Infinite; NumberAnimation { to: 1; duration: 240; easing.type: Easing.InOutSine } NumberAnimation { to: 0; duration: 240; easing.type: Easing.InOutSine } }
                NumberAnimation on leap { running: root.off; to: root.width; duration: 430; easing { type: Easing.InBack; overshoot: 1.2 } }
            }
        }
    }
}
