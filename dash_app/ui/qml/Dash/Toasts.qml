import QtQuick

// Short messages that stack at the bottom and leave by themselves.
Column {
    id: root
    spacing: 8
    property real lift: 0               // how far the messages stay away from the lower edge
    property var jobs: ({})             // what the button of a message does
    function has(topic) { for (let i = 0; i < list.count; i++) if (list.get(i).topic === topic) return true; return false }
    function say(text, icon, action, then, topic) {
        jobs[++count] = then
        for (let i = list.count - 1; i >= 0; i--) {
            const one = list.get(i)
            if (topic && one.topic === topic) { list.set(i, { words: text, key: count }); return }      // the same message counts on
            if (one.words === text) list.remove(i)    // said again, not twice
        }
        list.append({ words: text, icon: icon || "check", action: action || "", key: count, topic: topic || "" })
        if (list.count > 3) list.remove(0)
    }
    // All of them, or only those about one thing.
    function clear(topic) { for (let i = list.count - 1; i >= 0; i--) if (!topic || list.get(i).topic === topic) list.remove(i) }
    Behavior on lift { NumberAnimation { duration: Theme.ms(200); easing.type: Easing.OutCubic } }
    property int count: 0
    ListModel { id: list }
    move: Transition { NumberAnimation { property: "y"; duration: Theme.ms(260); easing.type: Easing.OutBack } }
    Repeater {
        model: list
        Item {
            id: toast
            required property string words
            required property string icon
            required property string action
            required property int key
            readonly property var pal: Theme.deep
            onKeyChanged: over.restart()
            anchors.horizontalCenter: parent.horizontalCenter
            width: line.implicitWidth + (action ? 25 : 34); height: 42
            opacity: 0
            scale: 0.9
            Accessible.role: Accessible.AlertMessage
            Accessible.name: words
            Component.onCompleted: { opacity = 1; scale = 1 }
            Behavior on opacity { NumberAnimation { duration: Theme.ms(180) } }
            Behavior on scale { NumberAnimation { duration: Theme.ms(300); easing.type: Easing.OutBack } }
            function leave() { for (let i = 0; i < list.count; i++) if (list.get(i).key === key) { list.remove(i); return } }
            Timer { id: over; interval: hover.hovered ? 60000 : toast.action ? 7000 : 3600; running: true; onTriggered: { toast.opacity = 0; gone.start() } }
            Timer { id: gone; interval: Theme.ms(180) + 1; onTriggered: toast.leave() }
            HoverHandler { id: hover }
            TapHandler { onTapped: toast.leave() }
            Lifted { anchors.fill: parent; radius: 21; pal: toast.pal }
            Row {
                id: line
                x: 17; anchors.verticalCenter: parent.verticalCenter
                spacing: 9
                Icon { visible: toast.icon !== "check"; name: toast.icon; size: 16; color: toast.pal.warm; anchors.verticalCenter: parent.verticalCenter }
                Tick { visible: toast.icon === "check"; size: 19; color: toast.pal.warm; ink: "#2B1204"; anchors.verticalCenter: parent.verticalCenter; Component.onCompleted: celebrate() }
                Txt { text: toast.words; kind: "strong"; font.weight: Font.Medium; color: toast.pal.ink; wrapMode: Text.NoWrap; anchors.verticalCenter: parent.verticalCenter }
                Push { visible: toast.action !== ""; text: toast.action; small: true; kind: "ghost"; icon: "rotate-ccw"; pal: toast.pal; anchors.verticalCenter: parent.verticalCenter; onClicked: { root.jobs[toast.key](); toast.leave() } }
            }
        }
    }
}
