import QtQuick

// One task, decision or open question. A press shows the words it comes from.
Item {
    id: root
    property var entry: ({})
    property bool task: false
    property string from: ""            // the meeting, where entries of several stand together
    property bool last: false
    property bool open: false
    signal ticked(bool done)
    readonly property bool done: task && !!entry.done
    readonly property bool proof: !!entry.said
    readonly property string about: [task && !entry.mine ? entry.who || "Nobody named" : "", entry.due, from].filter(Boolean).join(", ").replace(/^./, first => first.toUpperCase())
    width: parent ? parent.width : 0
    implicitHeight: words.height + 22 + quote.implicitHeight

    Item {
        id: box
        visible: root.task
        x: 0; y: 9; width: 24; height: 24
        activeFocusOnTab: root.task
        Accessible.role: Accessible.CheckBox
        Accessible.name: root.entry.text ?? ""
        Accessible.checkable: true
        Accessible.checked: root.done
        Accessible.onToggleAction: root.ticked(!root.done)
        Keys.onSpacePressed: root.ticked(!root.done)
        Keys.onReturnPressed: root.ticked(!root.done)
        FocusRing { target: box; radius: 11 }
        Rectangle {
            anchors.centerIn: parent; width: 22; height: 22; radius: 8
            color: root.done ? Theme.c.brand : tick.containsMouse ? Theme.c.sunk : "transparent"
            border { width: root.done ? 0 : 1.5; color: root.entry.mine ? Theme.c.brand : Theme.c.faint }
            Behavior on color { ColorAnimation { duration: Theme.ms(160) } }
            scale: tick.pressed ? 0.86 : 1
            Behavior on scale { enabled: Theme.motion; Spring { lively: true } }
            Icon { anchors.centerIn: parent; name: "check"; size: 14; color: Theme.c.overBrand; scale: root.done ? 1 : 0; Behavior on scale { enabled: Theme.motion; Spring { lively: true } } }
        }
        MouseArea { id: tick; anchors { fill: parent; margins: -6 } hoverEnabled: true; cursorShape: Qt.PointingHandCursor; onClicked: root.ticked(!root.done) }
    }
    Rectangle { visible: !root.task; x: 8; y: 18; width: 7; height: 7; radius: 3.5; color: Theme.c.warm }
    Item {
        id: line
        x: 36; y: 11; width: parent.width - 36 - 30; height: words.height
        activeFocusOnTab: root.proof
        Accessible.role: Accessible.Button
        Accessible.name: root.open ? "Hide what was said" : "Show what was said"
        Accessible.onPressAction: root.open = !root.open
        Keys.onReturnPressed: root.open = !root.open
        Keys.onSpacePressed: root.open = !root.open
        FocusRing { target: line; radius: 10 }
        Column {
            id: words
            width: parent.width; spacing: 2
            Txt { width: parent.width; text: root.entry.text ?? ""; kind: "strong"; font.weight: Font.Medium; font.strikeout: root.done; opacity: root.done ? 0.55 : 1; Behavior on opacity { NumberAnimation { duration: Theme.ms(180) } } }
            Txt { visible: text !== ""; width: parent.width; text: root.about; kind: "small" }
            Txt { visible: root.entry.sure === false; width: parent.width; text: "Dash did not find this in what was said. Check it."; kind: "small"; color: Theme.c.bad }
        }
        MouseArea { id: over; anchors { fill: parent; rightMargin: -30; topMargin: -8; bottomMargin: -8 } enabled: root.proof; hoverEnabled: true; cursorShape: Qt.PointingHandCursor; onClicked: root.open = !root.open }
    }
    Icon { visible: root.proof; x: parent.width - 20; y: 14; name: "chevron-down"; size: 15; color: over.containsMouse ? Theme.c.ink : Theme.c.faint; rotation: root.open ? 180 : 0; Behavior on rotation { enabled: Theme.motion; Spring {} } }
    Fold {
        id: quote
        x: 36; y: words.height + 18; width: parent.width - 36
        open: root.open
        Item {
            width: parent.width; height: said.implicitHeight + 12
            Txt { text: root.entry.said?.time ?? ""; kind: "small"; font.features: { "tnum": 1 } }
            Txt { id: said; x: 48; width: parent.width - 60; text: (root.entry.said?.me ? "You: " : "") + "“" + (root.entry.said?.text ?? "") + "”"; font.pixelSize: 13; color: Theme.c.soft }
        }
    }
    Rectangle { visible: !root.last; anchors.bottom: parent.bottom; width: parent.width; height: 1; color: Theme.c.line; opacity: 0.75 }
}
