import QtQuick

// A few choices side by side. One shape glides to the chosen one.
Item {
    id: root
    property var options: []          // [{ id, label, icon }]
    property string value: ""
    property string name: ""
    property bool small: false
    property bool bare: false         // on a surface of its own
    property bool round: false
    signal picked(string id)
    readonly property int at: options.findIndex(o => o.id === value)

    implicitHeight: small ? 34 : 40
    implicitWidth: row.implicitWidth + 8

    Rectangle { visible: !Theme.c.glass && !root.bare; anchors.fill: parent; radius: 12; color: Theme.c.sunk; border { width: 1; color: Theme.c.line } }
    Glass { visible: active && !root.bare; radius: 14; color: Theme.c.sunk; much: 0.6; lens: 12 }
    // What the pointer is over: one soft shape for the whole row.
    Rectangle {
        id: soft
        property Item over: null
        readonly property bool lit: over !== null && !over.chosen
        property bool settled: false
        y: 4; height: parent.height - 8; radius: root.round ? height / 2 : 9
        color: Theme.c.ink; opacity: lit ? 0.06 : 0
        function show(tab) { settled = opacity > 0.01; over = tab; x = tab.x + 4; width = tab.width; settled = true }
        Behavior on x { enabled: Theme.motion && soft.settled; NumberAnimation { duration: 260; easing.type: Easing.OutCubic } }
        Behavior on width { enabled: Theme.motion && soft.settled; NumberAnimation { duration: 260; easing.type: Easing.OutCubic } }
        Behavior on opacity { NumberAnimation { duration: Theme.ms(160) } }
    }
    Row {
        id: row
        x: 4; y: 4
        height: parent.height - 8
        Repeater {
            id: tabs
            model: root.options
            onItemAdded: glide.built++
            Item {
                id: tab
                required property var modelData
                required property int index
                readonly property bool chosen: index === root.at
                readonly property bool held: press.pressed
                readonly property bool near: press.containsMouse
                readonly property real first: inside.x
                width: inside.implicitWidth + (root.small ? 22 : 28); height: row.height
                activeFocusOnTab: true
                Accessible.role: Accessible.RadioButton
                Accessible.name: (root.name ? root.name + ": " : "") + modelData.label
                Accessible.checked: chosen
                Accessible.onPressAction: root.picked(modelData.id)
                Keys.onSpacePressed: root.picked(modelData.id)
                Keys.onReturnPressed: root.picked(modelData.id)
                Keys.onRightPressed: { const next = tabs.itemAt(index + 1); if (next) next.forceActiveFocus() }
                Keys.onLeftPressed: { const back = tabs.itemAt(index - 1); if (back) back.forceActiveFocus() }
                FocusRing { target: tab; anchors.margins: -1; radius: 10 }
                Face { id: inside; anchors.centerIn: parent; about: tab.modelData; chosen: tab.chosen; held: press.pressed; near: press.containsMouse }
                MouseArea { id: press; anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor; onContainsMouseChanged: if (containsMouse) soft.show(tab); else if (soft.over === tab) soft.over = null; onClicked: root.picked(tab.modelData.id) }
            }
        }
    }
    Rectangle {
        id: glide
        property int built: 0        // a page that is made in the background gets its buttons one by one
        readonly property Item goal: { built; return root.at >= 0 && root.at < tabs.count ? tabs.itemAt(root.at) : null }
        visible: goal !== null
        // The side it moves to goes first and the other side follows.
        property real begins: goal ? goal.x + 4 : 4
        property real ends: goal ? goal.x + 4 + goal.width : 4
        property bool forth: true
        onGoalChanged: if (goal) forth = goal.x + 4 >= x
        // Pulled long it gets thinner, and at the ends of the row it is pressed against the wall.
        readonly property real pull: goal && goal.width > 0 ? Math.max(0, Math.min(1, (ends - begins) / goal.width - 1)) : 0
        readonly property real slim: 4 + pull * (root.small ? 2.5 : 3.5)
        x: Math.max(2, begins); y: slim
        width: Math.max(8, Math.min(root.width - 2, ends) - x); height: parent.height - slim * 2
        radius: root.round ? height / 2 : 9 + pull * 4
        color: Theme.c.picked
        Behavior on begins { enabled: Theme.motion; NumberAnimation { duration: glide.forth ? 520 : 330; easing { type: Easing.OutBack; overshoot: glide.forth ? 0.9 : 1.5 } } }
        Behavior on ends { enabled: Theme.motion; NumberAnimation { duration: glide.forth ? 330 : 520; easing { type: Easing.OutBack; overshoot: glide.forth ? 1.5 : 0.9 } } }
        clip: true
        Rectangle { x: 8; y: 1; width: parent.width - 16; height: 1; color: "#38FFFFFF" }
        Repeater {
            model: root.options
            Face {
                required property var modelData
                required property int index
                readonly property Item under: { glide.built; return tabs.itemAt(index) }
                visible: under !== null
                x: under ? 4 + under.x + under.first - glide.x : 0
                anchors.verticalCenter: parent.verticalCenter
                about: modelData; chosen: index === root.at; over: true; held: under?.held ?? false; near: under?.near ?? false
            }
        }
    }
    component Face: Row {
        id: face
        property var about
        property bool chosen: false
        property bool over: false         // on the shape
        property bool held: false
        property bool near: false
        readonly property color ink: over ? Theme.c.pickedInk : near ? Theme.c.ink : Theme.c.soft
        spacing: 7
        scale: held ? 0.95 : 1
        Behavior on scale { NumberAnimation { duration: Theme.ms(140) } }
        Image { visible: !!face.about.maker; width: 15; height: 15; sourceSize: Qt.size(30, 30); source: visible ? "makers/" + face.about.maker + ".svg" : ""; anchors.verticalCenter: parent.verticalCenter; Rectangle { z: -1; anchors { fill: parent; margins: -2 } radius: 6; color: "#FFFFFF" } }
        LiveIcon {
            visible: !!face.about.icon; lively: face.near
            name: face.about.icon ?? ""; size: 15
            scale: face.chosen ? 1.12 : 1
            Behavior on scale { enabled: Theme.motion; Spring { lively: true; epsilon: 0.004 } }
            color: face.over ? Theme.c.pickedMark : face.near ? Theme.c.ink : Theme.c.faint
            Behavior on color { ColorAnimation { duration: Theme.ms(150) } }
            anchors.verticalCenter: parent.verticalCenter
        }
        Txt {
            text: face.about.label; kind: "label"; wrapMode: Text.NoWrap
            Accessible.ignored: true
            color: face.ink
            Behavior on color { ColorAnimation { duration: Theme.ms(150) } }
            font.pixelSize: root.small ? 13 : 14
            anchors.verticalCenter: parent.verticalCenter
        }
    }
}
