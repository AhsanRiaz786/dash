import QtQuick
import Dash

// Press the small microphone, talk, and the words stand in the letter.
Story {
    id: s
    one: "#2B140C"; two: "#A23E16"; three: "#FFC09A"
    path: [[0.05, 470, 292], [0.16, 260, 268], [0.24, 260, 268], [0.36, 372, 292], [0.52, 298, 268], [0.60, 298, 268], [0.76, 470, 292]]
    presses: [[0.18, 0.23], [0.55, 0.59]]
    lines: [[0, "Press the microphone"], [0.26, "Say it"], [0.62, "Dash types it for you"]]
    heat: ease(0.24, 0.36) * (1 - ease(0.52, 0.64))
    readonly property real wide: s.t > 0.22 ? s.pop(0.22) * (1 - s.ease(0.62, 0.70)) : 0
    readonly property real talk: ease(0.27, 0.32) * (1 - ease(0.52, 0.57))
    Story.Slab {
        x: 75; y: 84; width: 370; height: 142; radius: 24
        Repeater { model: 3; Rectangle { required property int index; x: 22 + index * 15; y: 18; width: 8; height: 8; radius: 4; color: "#DDD3CC" } }
        Rectangle { x: 0; y: 42; width: parent.width; height: 1; color: "#EEE7E2" }
        Flow {
            id: words
            x: 24; y: 58; width: 322; spacing: 5
            Repeater {
                model: ["Hi", "Sara,", "the", "room", "is", "booked", "for", "Friday.", "See", "you", "at", "ten."]
                Txt {
                    required property string modelData
                    required property int index
                    readonly property real there: s.ease(0.63 + index * 0.006, 0.68 + index * 0.006)
                    text: modelData; kind: "strong"; font.pixelSize: 19; color: "#1A1613"; wrapMode: Text.NoWrap
                    opacity: there; transform: Translate { y: 9 * (1 - there) }
                }
            }
        }
        Rectangle { x: 24; y: 60; width: 2.5; height: 23; radius: 1; color: s.kit.brand; opacity: s.t < 0.63 && Math.floor(s.t * 14) % 2 === 0 ? 1 : 0 }
    }
    Rectangle {
        // The tag, larger than it is in life.
        width: 62 + 80 * s.wide; height: 50; radius: 25
        x: 260 - width / 2; y: 243
        color: "#1C1512"; border { width: 1; color: "#3A2C25" }
        scale: s.held ? 0.94 : 1
        Behavior on scale { NumberAnimation { duration: 110 } }
        Icon { anchors.centerIn: parent; name: "mic"; size: 22; color: "#FFFFFF"; opacity: 1 - Math.min(1, s.wide * 2); visible: opacity > 0 && s.t < 0.5 }
        Mark { anchors.centerIn: parent; size: 32; visible: s.t > 0.62; scale: s.pop(0.66) }
        Row {
            anchors { left: parent.left; leftMargin: 24; verticalCenter: parent.verticalCenter }
            spacing: 5; opacity: Math.max(0, Math.min(1, s.wide * 1.6 - 0.6)); visible: s.t < 0.7
            Repeater {
                model: 7
                Rectangle {
                    required property int index
                    anchors.verticalCenter: parent.verticalCenter
                    width: 5; radius: 2.5; color: s.warm
                    height: 5 + 24 * s.talk * (1 - Math.abs(index - 3) / 5) * (0.5 + 0.5 * Math.sin(s.t * 58 + index * 1.7))
                }
            }
        }
        Icon { anchors { right: parent.right; rightMargin: 21; verticalCenter: parent.verticalCenter } name: "check"; size: 22; color: "#FFFFFF"; opacity: Math.max(0, Math.min(1, s.wide * 1.6 - 0.6)); visible: s.t < 0.7 }
    }
}
