import QtQuick
import QtQuick.Effects
import Dash

// The glass theme: drops drift behind it, and a press sends out a ring and small bubbles.
Story {
    id: s
    readonly property Look look: Theme.glassNight
    path: [[0.05, 470, 292], [0.26, 262, 196], [0.36, 262, 196], [0.62, 420, 250], [0.74, 470, 292]]
    presses: [[0.30, 0.35]]
    lines: [[0, "A new look"], [0.36, "Water and glass"]]
    readonly property real run: Theme.motion ? t * length : 2
    Rectangle { anchors.fill: parent; gradient: Gradient { GradientStop { position: 0; color: "#1B1430" } GradientStop { position: 1; color: "#0C1A33" } } }
    Item {
        // Large soft drops behind the glass.
        anchors.fill: parent
        layer.enabled: true
        layer.effect: MultiEffect { blurEnabled: true; blur: 1; blurMax: 40; autoPaddingEnabled: false }
        Repeater {
            model: [[90, 90, 210, 0], [350, 180, 250, 2.1], [200, 270, 170, 4.2]]
            Rectangle {
                required property var modelData
                required property int index
                width: modelData[2]; height: width; radius: width / 2
                x: modelData[0] - width / 2 + 34 * Math.sin(s.run * 0.98 + modelData[3]); y: modelData[1] - height / 2 + 22 * Math.cos(s.run * 0.98 + modelData[3])
                color: [s.look.lightOne, s.look.lightTwo, s.look.lightThree][index]; opacity: 0.85
            }
        }
    }
    Repeater {
        // Bubbles on their way up.
        model: 9
        Rectangle {
            required property int index
            readonly property real way: (s.run * (0.16 + index % 3 * 0.05) + index * 0.37) % 1
            width: 8 + index % 4 * 5; height: width; radius: width / 2
            x: 40 + index * 53 + 8 * Math.sin(s.run * 2 + index); y: 330 - 330 * way
            opacity: 0.8 * Math.min(1, (1 - way) * 5); scale: way > 0.93 ? 1.35 : 1
            color: "#16FFFFFF"; border { width: 1.2; color: "#8CFFFFFF" }
            Rectangle { x: parent.width * 0.24; y: x; width: parent.width * 0.2; height: width; radius: width / 2; color: "#CCFFFFFF" }
        }
    }
    Rectangle {
        // The pane.
        readonly property real push: s.t > 0.31 ? s.swing(0.31) : 0
        x: 95; y: 104; width: 330; height: 160; radius: 30
        scale: 1 - 0.03 * push
        color: "#24FFFFFF"; border { width: 1.4; color: "#73FFFFFF" }
        Rectangle { x: 26; y: 1; width: parent.width - 52; height: 1.4; gradient: Gradient { orientation: Gradient.Horizontal; GradientStop { position: 0; color: "#00FFFFFF" } GradientStop { position: 0.4; color: "#CCFFFFFF" } GradientStop { position: 1; color: "#00FFFFFF" } } }
        Mark { x: 26; y: 26; size: 46 }
        Txt { x: 88; y: 26; text: "Good evening, Sam"; kind: "strong"; font.pixelSize: 19; color: "#FFFFFF"; wrapMode: Text.NoWrap }
        Txt { x: 88; y: 52; text: "What do you need?"; font.pixelSize: 14; color: "#CCFFFFFF"; wrapMode: Text.NoWrap }
        Rectangle { x: 26; y: 96; width: 278; height: 42; radius: 21; color: "#24FFFFFF"; border { width: 1; color: "#59FFFFFF" } Txt { x: 18; anchors.verticalCenter: parent.verticalCenter; text: "Ask anything"; font.pixelSize: 15; color: "#B3FFFFFF"; wrapMode: Text.NoWrap } }
    }
    Repeater {
        // The ring and the droplets of the press.
        model: 8
        Rectangle {
            required property int index
            readonly property real grown: Math.max(0, Math.min(1, (s.t - 0.31) * s.length / 1.2))
            readonly property bool ring: index === 0
            visible: grown > 0 && grown < 1 && Theme.motion
            width: ring ? 30 + 300 * grown : 11 * (1 - grown) + 3; height: width; radius: width / 2
            x: 262 - width / 2 + (ring ? 0 : Math.cos(index * 0.9) * 96 * Math.sqrt(grown)); y: 196 - height / 2 + (ring ? 0 : Math.sin(index * 0.9) * 70 * Math.sqrt(grown) + 40 * grown * grown)
            color: ring ? "transparent" : "#66FFFFFF"; border { width: ring ? 5 * (1 - grown) : 1; color: "#B3FFFFFF" } opacity: 1 - grown
        }
    }
}
