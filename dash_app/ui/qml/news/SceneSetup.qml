import QtQuick
import Dash

// Paste a key, press the button, and it works.
Story {
    id: s
    one: "#A63A0E"; two: "#EA5F22"; three: "#FFC9A8"
    path: [[0.05, 450, 282], [0.20, 160, 176], [0.30, 160, 176], [0.46, 372, 176], [0.62, 372, 176], [0.80, 440, 284]]
    presses: [[0.22, 0.27], [0.49, 0.54]]
    lines: [[0, "Paste your key here"], [0.36, "Then press Test and save"], [0.60, "It works, and it's saved"]]
    heat: ease(0.5, 0.6) * (1 - ease(0.76, 0.92))
    readonly property int dots: Math.round(ramp(0.25, 0.37) * 16)
    Story.Slab {
        x: 50; y: 116; width: 420; height: 122; radius: 24
        Rectangle {
            x: 20; y: 34; width: 262; height: 54; radius: 15; color: "#EFEAE7"
            border { width: s.t > 0.22 && s.t < 0.52 ? 2.5 : 0; color: s.kit.brand }
            Row { x: 18; anchors.verticalCenter: parent.verticalCenter; spacing: 6; Repeater { model: 16; Rectangle { required property int index; width: 8; height: 8; radius: 4; color: "#1A1613"; scale: index < s.dots ? 1 : 0; Behavior on scale { NumberAnimation { duration: Theme.ms(140); easing.type: Easing.OutBack } } } } }
        }
        Rectangle {
            x: 296; y: 34; width: 104; height: 54; radius: 15
            color: s.pop(0.6) > 0.02 ? s.done : s.kit.brand
            Behavior on color { ColorAnimation { duration: Theme.ms(200) } }
            scale: s.t >= 0.49 && s.t < 0.54 ? 0.94 : 1 + 0.06 * s.swing(0.6)
            Behavior on scale { NumberAnimation { duration: 110 } }
            Txt { anchors.centerIn: parent; text: "Test"; kind: "heading"; color: "white"; wrapMode: Text.NoWrap; opacity: 1 - s.ramp(0.535, 0.55) }
            Orb { anchors.centerIn: parent; doing: "connecting"; ink: "#FFFFFF"; scale: 1.5; opacity: s.t > 0.55 && s.t < 0.6 ? 1 : 0; visible: s.live; on: opacity > 0 }
            Icon { anchors.centerIn: parent; name: "check"; size: 28; color: "#FFFFFF"; scale: s.pop(0.6) }
        }
    }
    Puff { x: 366; y: 44 + 40 * (1 - s.pop(0.58)); opacity: s.ease(0.57, 0.6); size: 88; looks: false; rim: !Theme.c.bold; mode: "success" }
}
