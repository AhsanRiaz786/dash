import QtQuick
import Dash

// Two that can write along: this computer, and a service on the internet. The line drops, and the computer goes on.
Story {
    id: s
    one: "#24140E"; two: "#B0481C"; three: "#FFB58C"
    path: [[0.05, 470, 292], [0.18, 364, 208], [0.28, 364, 208], [0.44, 480, 288]]
    presses: [[0.20, 0.25]]
    lines: [[0, "Choose who writes along"], [0.28, "A service knows more languages"], [0.58, "The line drops"], [0.72, "This computer goes on"]]
    heat: 0.6 * ease(0.25, 0.4) * (1 - ease(0.55, 0.62)) + 0.5 * ease(0.72, 0.82)
    readonly property real cut: ease(0.57, 0.61)
    readonly property real far: s.t < 0.22 ? 0 : ease(0.22, 0.30) * (1 - ease(0.70, 0.78))     // 0 is this computer, 1 the service
    function between(a, b, part) { const from = Qt.color(a), to = Qt.color(b); return Qt.rgba(from.r + (to.r - from.r) * part, from.g + (to.g - from.g) * part, from.b + (to.b - from.b) * part, 1) }
    Repeater {
        model: [{ icon: "laptop", name: "This computer" }, { icon: "audio-lines", name: "Speech service" }]
        Story.Slab {
            id: one
            required property var modelData
            required property int index
            readonly property real on: index ? s.far : 1 - s.far
            x: 58 + index * 208; y: 92; width: 196; height: 176; radius: 26
            scale: (0.96 + 0.04 * on) * (index && s.held ? 0.97 : 1)
            color: s.between("#FDFBFA", s.kit.brand, on)
            Rectangle { anchors.horizontalCenter: parent.horizontalCenter; y: 26; width: 58; height: 58; radius: 29; color: one.on > 0.5 ? Qt.alpha("#FFFFFF", 0.24) : "#F6E7DD"
                Icon { anchors.centerIn: parent; name: one.index && s.cut > 0.5 ? "wifi-off" : one.modelData.icon; size: 27; color: one.on > 0.5 ? s.kit.overBrand : s.kit.brand } }
            Txt { anchors.horizontalCenter: parent.horizontalCenter; y: 98; text: one.modelData.name; kind: "strong"; font.pixelSize: 16; color: one.on > 0.5 ? s.kit.overBrand : "#1A1613"; wrapMode: Text.NoWrap }
            Row {
                anchors.horizontalCenter: parent.horizontalCenter; y: 134; height: 24; spacing: 4
                Repeater {
                    model: 11
                    Rectangle {
                        required property int index
                        readonly property real loud: one.on * (one.index ? 1 - s.cut : 1)
                        anchors.verticalCenter: parent.verticalCenter
                        width: 4; radius: 2; color: one.on > 0.5 ? s.kit.overBrand : "#DCCFC6"
                        height: 4 + 19 * loud * (1 - Math.abs(index - 5) / 7) * (0.5 + 0.5 * Math.sin(s.t * 60 + index * 1.8))
                    }
                }
            }
        }
    }
}
