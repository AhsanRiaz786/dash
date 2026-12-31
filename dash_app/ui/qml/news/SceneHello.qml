import QtQuick
import Dash

// Dash asks, the person answers, and it is glad to know the name.
Story {
    id: s
    one: "#22130D"; two: "#9A3F1A"; three: "#FFD0B0"
    lines: [[0, "Dash asks"], [0.32, "You answer"], [0.6, "It gets to know you"]]
    heat: ease(0.34, 0.46) * (1 - ease(0.72, 0.86))
    component Say: Rectangle {
        id: say
        property string text
        property real from: 0
        property bool mine: false
        readonly property real here: s.pop(from)
        width: words.implicitWidth + 36; height: 46; radius: 23
        color: mine ? s.kit.brand : "#FDFBFA"
        border { width: Theme.c.bold && !mine ? 1 : 0; color: Theme.c.line }
        transformOrigin: mine ? Item.BottomRight : Item.BottomLeft
        scale: 0.7 + 0.3 * here; opacity: Math.min(1, here * 1.6); visible: s.t > from
        Txt { id: words; anchors.centerIn: parent; text: say.text; kind: "strong"; font.pixelSize: 16; color: say.mine ? s.kit.overBrand : "#1A1613"; wrapMode: Text.NoWrap }
    }
    Puff { x: 40; y: 126; size: 150; lit: true; looks: false; mode: s.t < 0.06 ? "idle" : s.t < 0.26 ? "answering" : s.t < 0.56 ? "listening" : s.t < 0.86 ? "success" : "idle" }
    Say { x: 206; y: 88; from: 0.06; text: "What should I call you?" }
    Say { x: 460 - width; y: 152; from: 0.34; text: "I'm Sam."; mine: true }
    Say { x: 206; y: 216; from: 0.58; text: "Nice to meet you, Sam!" }
}
