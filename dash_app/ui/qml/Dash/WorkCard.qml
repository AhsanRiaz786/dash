import QtQuick

// A card that shows work with several steps: a heading, and a row for each step.
Pane {
    id: root
    property string title: ""
    property var steps: []            // [{ text, done }]
    property bool on: true
    implicitWidth: 320
    implicitHeight: list.y + list.height + 20
    Slow { id: slow; on: root.on && root.visible; interval: 3000 }
    Beam { on: slow.past; surface: root.color }
    Doing { x: 20; y: 16; busy: root.on; text: root.title; pal: root.pal; widest: root.width - 40 }
    Column {
        id: list
        x: 20; y: 58; width: parent.width - 40; spacing: 20
        Repeater {
            model: root.steps
            Item {
                id: step
                required property var modelData
                width: list.width; height: 16
                Item { id: spot; width: 16; height: 16 }
                Rectangle {
                    // A small dot that grows into a tick.
                    anchors.centerIn: spot
                    width: step.modelData.done ? 16 : 6; height: width; radius: width / 2; color: step.modelData.done ? root.pal.brand : root.pal.faint
                    Behavior on width { enabled: Theme.motion; Spring { lively: true } }
                    Behavior on color { ColorAnimation { duration: Theme.ms(200) } }
                    Icon { anchors.centerIn: parent; name: "check"; size: 11; color: root.pal.overBrand; scale: step.modelData.done ? 1 : 0; Behavior on scale { enabled: Theme.motion; Spring { lively: true } } }
                }
                Txt { x: 28; width: parent.width - 28; anchors.verticalCenter: parent.verticalCenter; text: step.modelData.text; kind: "label"; pal: root.pal; color: step.modelData.done ? root.pal.ink : root.pal.soft; wrapMode: Text.NoWrap; elide: Text.ElideRight }
            }
        }
    }
}
