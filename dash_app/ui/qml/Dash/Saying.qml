import QtQuick

// One bubble of the chat with Dash. Its words come one after the other, and its size is known from the start.
Item {
    id: root
    property string text: ""
    property string more: ""             // a quieter second line
    property bool loud: false            // the one that counts now
    property bool mine: false            // what the person said
    property bool live: false            // say it word by word
    property real widest: 320
    property int said: 0                 // words that can be seen
    readonly property var words: (text + (more ? " \n " + more : "")).split(" ")
    readonly property bool talking: saying.running
    readonly property int first: text.split(" ").length
    readonly property real side: loud ? 18 : 14
    signal pressed()
    width: Math.min(widest, Math.ceil(Math.max(whole.implicitWidth, root.more ? rest.implicitWidth : 0)) + side * 2)
    height: Math.ceil(whole.height + (root.more ? rest.height + 4 : 0)) + (loud ? 30 : 20)
    function say() { saying.stop(); if (live && Theme.motion && text) saying.restart(); else said = words.length }
    onWordsChanged: say()
    Component.onCompleted: say()
    NumberAnimation { id: saying; target: root; property: "said"; from: 0; to: root.words.length; duration: root.words.length * 52 }

    activeFocusOnTab: mine
    Accessible.role: mine ? Accessible.Button : loud ? Accessible.Heading : Accessible.StaticText
    Accessible.name: (mine ? "You said: " : "") + text + (more ? " " + more : "")
    Accessible.description: mine ? "Change it" : ""
    Accessible.onPressAction: if (mine) root.pressed()
    Keys.onReturnPressed: event => { if (mine) root.pressed(); else event.accepted = false }
    Keys.onSpacePressed: event => { if (mine) root.pressed(); else event.accepted = false }
    FocusRing { target: root; anchors.margins: -4; radius: 22 }
    scale: over.pressed ? 0.97 : 1
    Behavior on scale { NumberAnimation { duration: Theme.ms(140); easing.type: Easing.OutCubic } }

    Rectangle {
        id: skin
        anchors.fill: parent
        radius: 19; bottomLeftRadius: root.mine ? 19 : 6; bottomRightRadius: root.mine ? 6 : 19      // the corner nearest the one who speaks is tighter
        color: root.mine ? (over.containsMouse ? Qt.lighter(Theme.c.brand, 1.08) : Theme.c.brand) : Theme.c.raised
        border { width: root.mine ? 0 : 1; color: Theme.c.line }
        Behavior on color { ColorAnimation { duration: Theme.ms(140) } }
        Rectangle { visible: root.mine; x: 14; y: 1; width: parent.width - 28; height: 1; color: "#4DFFFFFF" }
    }
    Txt {
        id: whole       // gives the size, so nothing moves while the words arrive
        visible: false; x: root.side; y: root.loud ? 15 : 10; width: root.widest - root.side * 2
        text: root.text; kind: root.loud ? "title" : "body"; font.pixelSize: root.loud ? 21 : 14
    }
    Txt { id: rest; visible: false; width: whole.width; text: root.more; kind: "body"; font.pixelSize: 14 }
    Txt {
        x: whole.x; y: whole.y; width: root.width - root.side * 2 + 1; Accessible.ignored: true
        kind: whole.kind; font.pixelSize: whole.font.pixelSize
        color: root.mine ? Theme.c.overBrand : root.loud ? Theme.c.ink : Theme.c.soft
        text: root.words.slice(0, Math.min(root.said, root.first)).join(" ")
    }
    Txt {
        visible: root.more !== ""; x: whole.x; y: whole.y + whole.height + 4; width: root.width - root.side * 2 + 1; Accessible.ignored: true
        color: Theme.c.soft; font.pixelSize: 14
        text: root.words.slice(root.first + 1, Math.max(root.first + 1, root.said)).join(" ")
    }
    MouseArea { id: over; anchors.fill: parent; enabled: root.mine; hoverEnabled: root.mine; cursorShape: Qt.PointingHandCursor; onClicked: root.pressed() }
    Hint { text: "Change it"; shown: root.mine && over.containsMouse }
}
