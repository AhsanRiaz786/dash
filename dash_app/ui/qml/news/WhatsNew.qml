import QtQuick
import Dash

// Shown once per edition to people who used Dash before.
FocusScope {
    id: root
    readonly property var cards: [
        { scene: "SceneSpeak.qml", title: "Speak, and Dash types it.", text: "In any app: press " + (Prefs.v.hotkey_dictate || "the microphone on the tag") + ", talk, and press it again. The words appear where your cursor is." },
        { scene: "SceneTag.qml", title: "Throw the tag to any edge.", text: "Dash waits there while you work. Point at it to speak or to listen. Settings, Answer window switches it off." },
        { scene: "SceneListener.qml", title: "Choose who writes along.", text: "This computer, or a speech service with your own key for more languages. If its line drops, this computer can take over." },
        { scene: "SceneTasks.qml", title: "See your open tasks first.", text: "With Take notes on, what is left from earlier meetings shows before the next one starts." }]
    property int at: 0
    property real pos: 0                // where the row is, in cards
    property real words: 0              // the text follows a moment later
    property bool touched: Desk.screen_reader
    readonly property bool end: at === cards.length - 1
    readonly property bool shown: visible && Window.visibility !== Window.Hidden && Window.visibility !== Window.Minimized
    readonly property real size: Math.max(0.84, Math.min(1.45, Math.min(width / 640, (height - 190) / 462)))
    // A bold theme fills the whole screen with its colour. The picture is the light part of it.
    readonly property bool bold: Theme.c.bold
    readonly property color ink: bold ? Theme.c.fieldInk : Theme.c.ink
    readonly property Look pal: bold && Theme.c.field.hslLightness < 0.4 ? Theme.deep : Theme.c
    readonly property real span: Math.min(width, 900)

    function go(to, slow) {
        to = Math.max(0, Math.min(cards.length - 1, to))
        at = to
        if (!Theme.motion) { pos = words = to; return }
        glide.to = to; follow.to = to; slide.restart()
    }
    function next() { touched = true; if (end) finish(); else go(at + 1) }
    function finish() { leave.start() }
    ParallelAnimation {
        id: slide
        NumberAnimation { id: glide; target: root; property: "pos"; duration: 620; easing.type: Easing.InOutCubic }
        SequentialAnimation { PauseAnimation { duration: 70 } NumberAnimation { id: follow; target: root; property: "words"; duration: 620; easing.type: Easing.InOutCubic } }
    }
    SequentialAnimation {
        id: leave
        ParallelAnimation {
            NumberAnimation { target: root; property: "opacity"; to: 0; duration: Theme.ms(240) }
            NumberAnimation { target: row; property: "scale"; to: root.size * 0.96; duration: Theme.ms(240) }
        }
        ScriptAction { script: Prefs.set("app.seen_edition", Desk.edition) }
    }
    opacity: 0
    NumberAnimation on opacity { to: 1; duration: Theme.ms(320); easing.type: Easing.OutCubic }
    focus: true
    Component.onCompleted: forceActiveFocus()
    Keys.onRightPressed: { touched = true; go(at + 1) }
    Keys.onLeftPressed: { touched = true; go(at - 1) }
    Keys.onEscapePressed: finish()
    Accessible.role: Accessible.Dialog
    Accessible.name: "What's new, " + (at + 1) + " of " + cards.length + ". " + cards[at].title + ". " + cards[at].text

    Rectangle { anchors.fill: parent; color: root.bold ? Theme.c.field : Theme.c.bg }
    MouseArea { anchors.fill: parent; hoverEnabled: true; onWheel: wheel => wheel.accepted = true }

    Row {
        anchors { left: parent.left; top: parent.top; leftMargin: 26; topMargin: 27 }
        spacing: root.bold ? 14 : 11
        Mark { size: 30; seat: root.bold }
        Txt { text: "What's new in Dash"; kind: "title"; font.pixelSize: 19; color: root.ink; wrapMode: Text.NoWrap; anchors.verticalCenter: parent.verticalCenter }
    }
    Item {
        id: row
        anchors { horizontalCenter: parent.horizontalCenter; verticalCenter: parent.verticalCenter; verticalCenterOffset: -22 }
        width: 520; height: 462
        // Larger windows get a larger card.
        scale: root.size
        Repeater {
            model: root.cards
            Item {
                id: card
                required property var modelData
                required property int index
                readonly property real away: index - root.pos
                readonly property bool near: Math.abs(away) < 1
                readonly property bool mine: index === root.at
                width: 520; height: 462
                visible: near
                // Starts from the beginning when it comes back.
                onNearChanged: if (!near && picture.item && Theme.motion) picture.item.t = 0
                Loader {
                    id: picture
                    active: Math.abs(card.away) < 1.6
                    source: card.modelData.scene
                    x: card.away * root.span * 0.72
                    scale: 1 - 0.08 * Math.min(1, Math.abs(card.away))
                    opacity: 1 - Math.max(0, Math.abs(card.away) - 0.55) / 0.45
                    Binding { target: picture.item; property: "live"; value: card.near && root.shown }
                }
                NumberAnimation {
                    id: play
                    target: picture.item; property: "t"
                    from: 0; to: 1; duration: 6400; loops: Animation.Infinite
                    running: card.mine && Theme.motion && picture.status === Loader.Ready && root.shown
                    // Stopping keeps the finished picture while the card leaves.
                }
                Connections {
                    target: picture.item
                    enabled: card.mine && !root.touched && !root.end
                    function onTChanged() { if (picture.item.t >= 0.84 && !slide.running) root.go(root.at + 1) }
                }
                Binding { target: picture.item; property: "t"; value: 0.8; when: !Theme.motion && picture.status === Loader.Ready }
                Column {
                    y: 350; width: parent.width; spacing: 9
                    x: (card.index - root.words) * root.span * 0.5
                    opacity: Math.max(0, 1 - Math.abs(card.index - root.words) * 1.7)
                    Txt { width: parent.width; horizontalAlignment: Text.AlignHCenter; text: card.modelData.title; kind: "title"; font.pixelSize: 28; color: root.ink; Accessible.role: Accessible.Heading }
                    Txt { anchors.horizontalCenter: parent.horizontalCenter; width: 440; horizontalAlignment: Text.AlignHCenter; text: card.modelData.text; font.pixelSize: 15; color: root.bold ? Theme.c.fieldSoft : Theme.c.soft }
                }
            }
        }
        DragHandler {
            id: swipe
            target: null
            yAxis.enabled: false
            property real from: 0
            onActiveChanged: {
                if (active) { root.touched = true; slide.stop(); from = root.pos; return }
                const speed = centroid.velocity.x
                root.go(Math.abs(speed) > 500 ? root.at - Math.sign(speed) : Math.round(root.pos))
            }
            onActiveTranslationChanged: if (active) { root.pos = Math.max(-0.2, Math.min(root.cards.length - 0.8, from - activeTranslation.x / (root.span * 0.72))); root.words = root.pos }
        }
        TapHandler { onTapped: root.touched = true }
    }
    Item {
        id: dots
        anchors { horizontalCenter: parent.horizontalCenter; top: row.bottom; topMargin: 6 + row.height * (root.size - 1) / 2 }
        width: (root.cards.length - 1) * 16 + 26; height: 8
        Repeater { model: root.cards.length; Rectangle { required property int index; x: index * 16 + (index > root.pos ? 18 * Math.min(1, index - root.pos) : 0); width: 8; height: 8; radius: 4; color: Qt.alpha(root.ink, 0.42) } }
        Rectangle { x: root.pos * 16; width: 26 + 10 * Math.sin(Math.PI * (root.pos - Math.floor(root.pos))); height: 8; radius: 4; color: root.bold ? root.ink : Theme.c.brand }
    }
    NextPush {
        id: forward
        anchors { horizontalCenter: parent.horizontalCenter; top: dots.bottom; topMargin: 22 }
        last: root.end
        onClicked: root.next()
    }
    Push {
        anchors { right: parent.right; top: parent.top; margins: 22 }
        text: "Skip"; kind: "ghost"; icon: "x"; pal: root.pal
        enabled: !root.end; opacity: root.end ? 0 : 1; visible: opacity > 0
        Behavior on opacity { NumberAnimation { duration: Theme.ms(200) } }
        onClicked: root.finish()
    }
}
