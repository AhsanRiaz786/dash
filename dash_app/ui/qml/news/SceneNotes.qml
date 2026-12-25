import QtQuick
import Dash

// Drop a page in. It bends under the finger, then lies flat.
Story {
    id: s
    one: "#271318"; two: "#A63A4C"; three: "#FFB9A8"
    path: [[0.05, 480, 330], [0.18, 128, 190], [0.26, 128, 190], [0.50, 352, 186], [0.58, 352, 186], [0.76, 470, 300]]
    presses: [[0.20, 0.53]]
    lines: [[0, "Take your résumé"], [0.30, "Drop it into Dash"], [0.62, "Read on this computer"]]
    heat: ease(0.3, 0.5) * (1 - ease(0.7, 0.9)) * 0.8
    readonly property real carry: ease(0.26, 0.50)
    Rectangle {
        x: 272; y: 84; width: 160; height: 204; radius: 24
        color: Qt.rgba(1, 1, 1, 0.10 + 0.10 * s.ease(0.4, 0.5))
        border { width: 2.5; color: Qt.rgba(1, 1, 1, 0.45 + 0.4 * s.ease(0.4, 0.5)) }
        scale: 1 + 0.05 * s.swing(0.53)
    }
    Item {
        id: sheet
        visible: false
        width: 146; height: 188
        layer.enabled: true
        layer.smooth: true
        layer.textureSize: Qt.size(584, 752)
        Rectangle {
            // The empty rim keeps the edge smooth while the sheet bends.
            anchors { fill: parent; margins: 8 }
            radius: 10; color: "#FFFFFF"
            Rectangle { x: 16; y: 16; width: 30; height: 30; radius: 15; color: "#C43E08" }
            Rectangle { x: 56; y: 20; width: 56; height: 8; radius: 4; color: "#1A1613" }
            Rectangle { x: 56; y: 34; width: 38; height: 6; radius: 3; color: "#BDB3AD" }
            Column {
                x: 16; y: 62; spacing: 9
                Repeater { model: [98, 90, 96, 60, 98, 84, 92, 48]; Rectangle { required property int modelData; required property int index; width: modelData; height: 5; radius: 2.5; color: s.t > 0.60 + index * 0.014 ? "#FF6A2B" : "#D8D0CB"; Behavior on color { ColorAnimation { duration: Theme.ms(180) } } } }
            }
        }
    }
    ShaderEffect {
        x: 55 + 224 * s.carry; y: 92 - 40 * Math.sin(Math.PI * s.carry) * 0.6
        width: 146; height: 188
        rotation: -5 * (1 - s.carry) + 7 * Math.sin(Math.PI * s.carry)
        mesh: GridMesh { resolution: Qt.size(26, 34) }
        property var page: sheet
        property real wide: width
        property real tall: height
        property vector2d finger: Qt.vector2d(0.5, 0.52)
        property real press: s.ease(0.2, 0.25) * (1 - s.ramp(0.53, 0.535)) + 0.7 * s.swing(0.535)
        property real curl: 0.6 * Math.sin(Math.PI * s.ramp(0.26, 0.53)) + 0.35 * s.swing(0.535)
        vertexShader: "shaders/paper.vert.qsb"
        fragmentShader: "shaders/paper.frag.qsb"
    }
    Rectangle {
        x: 352 - width / 2; y: 246; width: 92; height: 34; radius: 17; color: "#1B8A55"
        scale: s.pop(0.74)
        Row { anchors.centerIn: parent; spacing: 6; Icon { name: "check"; size: 16; weight: 3; color: "#FFFFFF"; anchors.verticalCenter: parent.verticalCenter } Txt { text: "Ready"; kind: "strong"; color: "white"; wrapMode: Text.NoWrap; anchors.verticalCenter: parent.verticalCenter } }
    }
}
