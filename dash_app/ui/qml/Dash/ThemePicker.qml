import QtQuick

// Every theme as a small picture of itself. One frame glides to the chosen one.
Item {
    id: root
    readonly property var options: [{ id: "glass", label: "Liquid Glass" }, { id: "light", label: "Light" }, { id: "dark", label: "Dark" }, { id: "system", label: "Same as my device" }, { id: "signature", label: "Ember" }, { id: "cute", label: "Peach Fuzz" }, { id: "festive", label: "Fairy Lights" }]
    readonly property string kept: Prefs.v.app_theme
    property string picked: kept
    onKeptChanged: picked = kept
    // The frame glides first and the colours follow, so the change starts from a finished choice.
    function choose(id) { picked = id; soon.restart() }
    Timer { id: soon; interval: Theme.ms(190); onTriggered: Prefs.set("app.theme", root.picked) }
    Component.onDestruction: if (picked !== kept) Prefs.set("app.theme", picked)
    readonly property int at: options.findIndex(o => o.id === picked)
    readonly property int columns: width > 520 ? 4 : 3
    readonly property real cell: Math.min(138, (width - 12 * (columns - 1)) / columns)
    readonly property real tall: Math.round(cell * 0.62)
    implicitHeight: Math.ceil(options.length / columns) * (tall + 40) - 10
    Rectangle {
        id: frame
        z: 1
        readonly property int place: Math.max(0, root.at)
        x: (place % root.columns) * (root.cell + 12) - 4; y: Math.floor(place / root.columns) * (root.tall + 40) - 4
        width: root.cell + 8; height: root.tall + 8; radius: 15
        color: "transparent"; border { width: 2; color: Theme.c.brand }
        Behavior on x { enabled: Theme.motion; NumberAnimation { duration: 180; easing.type: Easing.OutCubic } }
        Behavior on y { enabled: Theme.motion; NumberAnimation { duration: 180; easing.type: Easing.OutCubic } }
    }
    Repeater {
        id: tiles
        model: root.options
        Item {
            id: tile
            required property var modelData
            required property int index
            readonly property bool chosen: index === root.at
            readonly property Look first: Theme.looks[modelData.id] ?? Theme.day
            x: (index % root.columns) * (root.cell + 12); y: Math.floor(index / root.columns) * (root.tall + 40)
            width: root.cell; height: root.tall + 28
            activeFocusOnTab: true
            Accessible.role: Accessible.RadioButton
            Accessible.name: "Theme: " + modelData.label
            Accessible.checked: chosen
            Accessible.onPressAction: root.choose(modelData.id)
            Keys.onSpacePressed: root.choose(modelData.id)
            Keys.onReturnPressed: root.choose(modelData.id)
            Keys.onRightPressed: tiles.itemAt((index + 1) % tiles.count).forceActiveFocus()
            Keys.onLeftPressed: tiles.itemAt((index + tiles.count - 1) % tiles.count).forceActiveFocus()
            FocusRing { target: tile; radius: 16; anchors.margins: -7 }
            Canvas {
                id: picture
                width: root.cell; height: root.tall
                scale: press.pressed ? 0.97 : press.containsMouse ? 1.02 : 1
                Behavior on scale { enabled: Theme.motion; Spring {} }
                onWidthChanged: requestPaint()
                onPaint: {
                    if (width < 20) return                       // a page made ahead has no room yet
                    const g = getContext("2d"), wide = width, tall = height
                    g.reset(); g.beginPath(); g.roundedRect(0.5, 0.5, wide - 1, tall - 1, 11, 11); g.save(); g.clip()
                    const draw = look => {
                        const side = Math.round(wide * (look.bold ? 0.382 : 0.3))
                        g.fillStyle = look.bg; g.fillRect(0, 0, wide, tall)
                        g.fillStyle = look.field; g.fillRect(0, 0, side, tall)
                        if (look.bold) {
                            g.fillStyle = look.moon; g.beginPath(); g.arc(0, tall, wide * 0.309, 0, Math.PI * 2); g.fill()
                            g.fillStyle = look.dot; g.beginPath(); g.arc(side, tall * 0.32, wide * 0.045, 0, Math.PI * 2); g.fill()
                        } else { g.fillStyle = look.line; g.fillRect(side, 0, 1, tall) }
                        if (look.glass) {
                            for (const [x, y, r, ink] of [[0.22, 0.2, 0.24, look.lightOne], [0.86, 0.8, 0.3, look.lightThree], [0.66, 0.1, 0.17, look.lightTwo]]) { g.fillStyle = Qt.tint(look.bg, Qt.alpha(ink, 0.62)); g.beginPath(); g.arc(wide * x, tall * y, wide * r, 0, Math.PI * 2); g.fill() }
                            g.fillStyle = Qt.alpha(look.raised, 0.5); g.strokeStyle = Qt.alpha("#FFFFFF", look.dark ? 0.3 : 0.9)
                            g.beginPath(); g.roundedRect(5, 5, side - 6, tall - 10, 8, 8); g.fill(); g.stroke()
                            g.beginPath(); g.roundedRect(side + wide * 0.05, tall * 0.13, wide * 0.6, tall * 0.76, 8, 8); g.fill(); g.stroke()
                        }
                        const from = side + wide * 0.1
                        g.fillStyle = look.ink; g.beginPath(); g.roundedRect(from, tall * 0.24, wide * 0.3, 5, 2.5, 2.5); g.fill()
                        g.fillStyle = look.line; for (const n of [0.46, 0.6]) { g.beginPath(); g.roundedRect(from, tall * n, wide * (n < 0.5 ? 0.42 : 0.34), 4, 2, 2); g.fill() }
                        g.fillStyle = look.warm; g.beginPath(); g.roundedRect(from, tall * 0.76, wide * 0.2, 7, 3.5, 3.5); g.fill()
                    }
                    draw(tile.first)
                    if (tile.modelData.id === "system") { g.beginPath(); g.moveTo(wide * 0.62, 0); g.lineTo(wide, 0); g.lineTo(wide, tall); g.lineTo(wide * 0.38, tall); g.closePath(); g.clip(); draw(Theme.night) }
                    g.restore()
                }
                Rectangle { anchors.fill: parent; radius: 11; color: "transparent"; border { width: 1; color: Theme.c.line } }
            }
            Txt { x: -6; y: root.tall + 9; width: parent.width + 12; font.pixelSize: root.cell < 124 ? 12 : 13; horizontalAlignment: Text.AlignHCenter; text: tile.modelData.label; kind: "label"; color: tile.chosen ? Theme.c.ink : Theme.c.soft; wrapMode: Text.NoWrap; elide: Text.ElideRight }
            MouseArea { id: press; anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor; onClicked: root.choose(tile.modelData.id) }
        }
    }
}
