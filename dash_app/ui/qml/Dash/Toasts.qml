import QtQuick

// Short messages that stack at the bottom and leave by themselves.
Column {
    id: root
    spacing: 8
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
    function clear() { list.clear() }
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
            Lifted { anchors.fill: parent; radius: 21; pal: Theme.night }
            Row {
                id: line
                x: 17; anchors.verticalCenter: parent.verticalCenter
                spacing: 9
                Icon { name: toast.icon; size: 16; color: Theme.c.warm; anchors.verticalCenter: parent.verticalCenter }
                Txt { text: toast.words; kind: "strong"; font.weight: Font.Medium; color: "#F5F0EC"; wrapMode: Text.NoWrap; anchors.verticalCenter: parent.verticalCenter }
                Push { visible: toast.action !== ""; text: toast.action; small: true; kind: "ghost"; icon: "rotate-ccw"; pal: Theme.night; anchors.verticalCenter: parent.verticalCenter; onClicked: { root.jobs[toast.key](); toast.leave() } }
            }
        }
    }
}
