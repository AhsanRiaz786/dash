import QtQuick

// A large choice: icon, title, one line of help and a tick that draws itself. The chosen one is filled with colour.
Item {
    id: root
    property string icon: ""
    property string maker: ""
    readonly property bool marked: icon !== "" || maker !== ""
    property string title: ""
    property string note: ""
    property string tag: ""
    property bool chosen: false
    property bool many: false          // more than one can be chosen
    property bool runs: false          // does something at once instead of being a choice
    signal picked()

    // The colour spreads from where the card was pressed, or from its tick.
    property real spread: 0
    property real shown: 0
    property point from: Qt.point(width - 24, 25)
    property bool ready: false
    readonly property color over: Theme.c.overBrand
    Component.onCompleted: { spread = shown = chosen ? 1 : 0; ready = true }
    onChosenChanged: {
        if (!ready) return
        fade.stop(); grow.stop()
        if (!Theme.motion) { spread = shown = chosen ? 1 : 0; return }
        if (chosen) { spread = 0; shown = 1; grow.start() } else fade.start()
    }
    SequentialAnimation {
        id: grow
        ParallelAnimation {
            NumberAnimation { target: root; property: "spread"; from: 0; to: 1; duration: 520; easing.type: Easing.OutCubic }
            SequentialAnimation { PauseAnimation { duration: 220 } NumberAnimation { target: paint; property: "streak"; from: 0; to: 1; duration: 760; easing.type: Easing.InOutQuad } }
        }
        ScriptAction { script: root.from = Qt.point(root.width - 24, 25) }
    }
    NumberAnimation { id: fade; target: root; property: "shown"; to: 0; duration: 240; easing.type: Easing.OutCubic }

    implicitHeight: words.implicitHeight + 32
    implicitWidth: 240
    opacity: enabled ? 1 : 0.5
    activeFocusOnTab: true
    scale: mouse.pressed ? 0.98 : 1
    Behavior on scale { NumberAnimation { duration: Theme.ms(180); easing.type: Easing.OutBack } }
    Accessible.role: runs ? Accessible.Button : many ? Accessible.CheckBox : Accessible.RadioButton
    Accessible.name: title
    Accessible.description: note
    Accessible.checked: chosen
    Accessible.onPressAction: root.picked()
    Keys.onSpacePressed: root.picked()
    Keys.onReturnPressed: root.picked()

    FocusRing { target: root; radius: Theme.radius + 3 }
    Rectangle {
        anchors.fill: parent
        radius: Theme.radius
        color: root.chosen && root.spread === 1 ? Theme.c.brand : Theme.c.glass ? "transparent" : mouse.containsMouse ? Theme.c.raised : Theme.c.panel
        border { width: Theme.c.glass && !root.chosen ? 0 : 1; color: root.chosen ? Theme.c.brand : mouse.containsMouse ? Theme.c.faint : Theme.c.line }
    }
    Glass { active: Theme.c.glass && !(root.chosen && root.spread === 1); radius: Theme.radius; color: Theme.c.raised; much: mouse.containsMouse ? 0.5 : 0.66; lens: 14; Behavior on much { NumberAnimation { duration: Theme.ms(200) } } }
    ShaderEffect {
        id: paint
        anchors.fill: parent
        visible: root.shown > 0; opacity: root.shown
        property real radius: Theme.radius
        property real spread: root.spread
        property real streak: 0
        property size size: Qt.size(width, height)
        property point point: root.from
        property color one: Theme.c.brand
        // Always away from the colour of the text, so it stays easy to read.
        property color two: root.over.hslLightness > 0.5 ? Qt.darker(Theme.c.brand, 1.3) : Qt.lighter(Theme.c.brand, 1.14)
        fragmentShader: "shaders/fill.frag.qsb"
    }
    Edge { }
    Chip { id: chip; x: 16; y: 16; name: root.icon; lively: mouse.containsMouse; maker: root.maker; visible: root.marked }
    Column {
        id: words
        anchors { left: root.marked ? chip.right : parent.left; leftMargin: root.marked ? 12 : 16; right: tick.left; rightMargin: 10 }
        y: root.note === "" && root.marked ? 20 : 16      // a title alone stands next to the middle of its icon
        spacing: 3
        Row {
            spacing: 8; height: 20
            Txt { text: root.title; kind: "strong"; font.weight: Font.Medium; color: root.chosen ? root.over : Theme.c.ink; Behavior on color { ColorAnimation { duration: Theme.ms(160) } } wrapMode: Text.NoWrap; anchors.verticalCenter: parent.verticalCenter }
            Tag { visible: root.tag !== ""; text: root.tag; anchors.verticalCenter: parent.verticalCenter }
        }
        Txt { width: parent.width; text: root.note; kind: "small"; color: root.chosen ? root.over : Theme.c.soft; Behavior on color { ColorAnimation { duration: Theme.ms(160) } } visible: root.note !== "" }
    }
    Rectangle {
        id: tick
        anchors { right: parent.right; rightMargin: 14; top: parent.top; topMargin: root.note === "" && root.marked ? 20 : 15 }
        width: 20; height: 20; radius: 10
        color: "transparent"
        border { width: root.chosen || root.runs ? 0 : 1.5; color: Theme.c.faint }
        LiveIcon { anchors.centerIn: parent; visible: root.runs && !root.chosen; name: "play"; size: 16; color: Theme.c.brand; lively: mouse.containsMouse }
        Tick { anchors.centerIn: parent; size: 23; on: root.chosen; color: root.over; ink: Theme.c.brand }
    }
    MouseArea { id: mouse; anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor; onPressed: event => root.from = Qt.point(event.x, event.y); onClicked: root.picked() }
}
