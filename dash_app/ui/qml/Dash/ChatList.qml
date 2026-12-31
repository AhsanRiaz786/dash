import QtQuick
import QtQuick.Templates as T

// The conversations in the menu: the pinned ones, then the newest. The one that is going on is always
// there, also before its first answer and when it is not saved.
Item {
    id: root
    property bool here: false            // the page with the conversation is open
    property int naming: 0               // the row whose name is being typed
    signal chosen(int id)                // 0 is the one that is going on
    signal every()                       // all answers, also single ones

    readonly property var now: {
        const kept = Past.chats.map(one => ({ key: String(one.chat || -one.id), id: one.id, title: one.title, pinned: one.pinned, secret: false }))
        const thread = Live.thread
        if (thread.length && !kept.some(one => one.key === String(Live.chat)))
            kept.splice(kept.filter(one => one.pinned).length, 0, { key: String(Live.chat), id: 0, title: Live.read(thread[0]).question || "New chat", pinned: false, secret: Live.secret })
        kept.forEach((one, i) => one.head = i === 0 || one.pinned !== kept[i - 1].pinned)
        return kept
    }
    // Only what changed moves, so a new or pinned chat glides to its place.
    onNowChanged: match()
    Component.onCompleted: match()
    function match() {
        now.forEach((one, i) => {
            let at = i
            while (at < chats.count && chats.get(at).key !== one.key) at++
            if (at === chats.count) chats.insert(i, one)
            else { if (at !== i) chats.move(at, i, 1); chats.set(i, one) }
        })
        if (chats.count > now.length) chats.remove(now.length, chats.count - now.length)
    }
    ListModel { id: chats; dynamicRoles: false }

    ListView {
        id: list
        anchors.fill: parent
        visible: height > 60
        clip: true; boundsBehavior: Flickable.StopAtBounds; flickDeceleration: 4000
        model: chats
        reuseItems: false
        add: Transition { NumberAnimation { property: "opacity"; from: 0; to: 1; duration: Theme.ms(220) } }
        remove: Transition { NumberAnimation { property: "opacity"; to: 0; duration: Theme.ms(120) } }
        move: Transition { NumberAnimation { properties: "y"; duration: Theme.ms(320); easing { type: Easing.BezierSpline; bezierCurve: [0.2, 0, 0, 1, 1, 1] } } }
        displaced: Transition { NumberAnimation { properties: "y"; duration: Theme.ms(320); easing { type: Easing.BezierSpline; bezierCurve: [0.2, 0, 0, 1, 1, 1] } } NumberAnimation { property: "opacity"; to: 1; duration: Theme.ms(120) } }
        delegate: Item {
            id: chat
            required property string key
            required property int id
            required property string title
            required property bool pinned
            required property bool secret
            required property bool head       // the first of its group
            required property int index
            readonly property bool on: root.here && Live.thread.length > 0 && key === String(Live.chat)
            readonly property bool named: id > 0 && root.naming === id
            // The list ends softly instead of being cut.
            readonly property real low: list.height - (y - list.contentY) - height
            readonly property bool below: list.contentY + list.height < list.contentHeight - 4
            width: list.width; height: (head ? 30 : 0) + 34
            Txt {
                visible: chat.head; x: 12; y: 6; opacity: box.opacity
                text: chat.pinned ? "Pinned" : "Chats"; wrapMode: Text.NoWrap; color: Theme.c.fieldSoft
            }
            Item {
                id: box
                y: chat.height - 34; width: parent.width; height: 33
                opacity: chat.below ? Math.max(0, Math.min(1, (chat.low + 30) / 44)) : 1
                activeFocusOnTab: true
                Accessible.role: Accessible.Button
                Accessible.name: chat.title + (chat.secret ? ", not saved" : "")
                Accessible.onPressAction: root.chosen(chat.on || !chat.id ? 0 : chat.id)
                Keys.onReturnPressed: root.chosen(chat.on || !chat.id ? 0 : chat.id)
                Keys.onSpacePressed: root.chosen(chat.on || !chat.id ? 0 : chat.id)
                Keys.onDeletePressed: if (chat.id) Past.remove_chat(chat.id)
                Keys.onMenuPressed: menu.show(chat, more)
                Keys.onPressed: event => { if (event.key === Qt.Key_F2 && chat.id) { root.naming = chat.id; event.accepted = true } }
                Keys.onDownPressed: nextItemInFocusChain(true)?.forceActiveFocus()
                Keys.onUpPressed: nextItemInFocusChain(false)?.forceActiveFocus()
                scale: press.pressed ? 0.98 : 1
                Behavior on scale { NumberAnimation { duration: Theme.ms(150); easing.type: Easing.OutCubic } }
                FocusRing { target: box; radius: 13 }
                Rectangle {
                    anchors.fill: parent; radius: 11; color: Theme.c.fieldInk
                    opacity: chat.on ? 0.1 : press.containsMouse || more.lit || menu.about === chat.key ? 0.055 : 0
                    Behavior on opacity { NumberAnimation { duration: Theme.ms(140) } }
                }
                MouseArea {
                    id: press
                    anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor
                    acceptedButtons: Qt.LeftButton | Qt.RightButton
                    onClicked: event => { if (event.button === Qt.RightButton) menu.show(chat, more); else root.chosen(chat.on || !chat.id ? 0 : chat.id) }
                }
                Icon { id: sign; visible: chat.secret; x: 12; anchors.verticalCenter: parent.verticalCenter; name: "eye-off"; size: 15; color: Theme.c.fieldSoft }
                Txt {
                    visible: !chat.named
                    anchors { left: parent.left; leftMargin: sign.visible ? 34 : 12; right: parent.right; rightMargin: more.opacity > 0 ? 36 : 10; verticalCenter: parent.verticalCenter }
                    text: chat.title; wrapMode: Text.NoWrap; elide: Text.ElideRight
                    color: chat.on || press.containsMouse ? Theme.c.fieldInk : Qt.alpha(Theme.c.fieldInk, 0.86)
                    Behavior on color { ColorAnimation { duration: Theme.ms(140) } }
                }
                IconPush {
                    id: more
                    readonly property bool lit: hover.hovered
                    HoverHandler { id: hover }
                    opacity: chat.id && !chat.named && (press.containsMouse || lit || activeFocus || box.activeFocus || menu.about === chat.key) ? 1 : 0
                    visible: opacity > 0
                    Behavior on opacity { NumberAnimation { duration: Theme.ms(120) } }
                    anchors { right: parent.right; rightMargin: 3; verticalCenter: parent.verticalCenter }
                    size: 28; iconSize: 17; icon: "more"; ink: Theme.c.fieldInk; hint: ""
                    Accessible.name: "Options for " + chat.title
                    onClicked: menu.visible ? menu.close() : menu.show(chat, more)
                }
                Loader { anchors { fill: parent; leftMargin: 4; rightMargin: 4; topMargin: 2; bottomMargin: 2 } active: chat.named; sourceComponent: name }
                Component {
                    id: name
                    Rectangle {
                        radius: 9; color: Theme.c.raised; border { width: 2; color: Theme.c.brand }
                        TextInput {
                            id: words
                            property bool done: false
                            function keep(takes) { if (done) return; done = true; if (takes && text.trim() !== chat.title) Past.name_chat(chat.id, text); root.naming = 0; if (activeFocus) box.forceActiveFocus() }
                            anchors { fill: parent; leftMargin: 8; rightMargin: 8 }
                            verticalAlignment: TextInput.AlignVCenter; clip: true; selectByMouse: true; maximumLength: 120
                            font.family: Theme.text; font.pixelSize: 14; font.letterSpacing: Theme.air; color: Theme.c.ink; selectionColor: Theme.c.brand; selectedTextColor: Theme.c.overBrand
                            text: chat.title
                            Accessible.name: "Name of this chat"
                            Component.onCompleted: { forceActiveFocus(); select(length, 0) }
                            onAccepted: keep(true)
                            onActiveFocusChanged: if (!activeFocus) keep(true)
                            Keys.onEscapePressed: keep(false)
                        }
                    }
                }
            }
        }
    }
    Drop {
        id: menu
        property string about: ""
        property var chat: null           // what was pressed, as it was then
        readonly property var ways: [
            { id: "pin", icon: chat?.pinned ? "pin-off" : "pin", label: chat?.pinned ? "Unpin" : "Pin" },
            { id: "name", icon: "pencil", label: "Rename" }, { id: "bin", icon: "trash-2", label: "Delete" }]
        function show(one, button) {
            if (!one.id) return
            chat = { id: one.id, pinned: one.pinned }; about = one.key
            const at = button.mapToItem(root, 0, button.height + 4)
            x = at.x; y = at.y
            open()
        }
        function take(id) {
            const one = chat
            close()
            if (id === "pin") Past.pin_chat(one.id, !one.pinned)
            else if (id === "name") Qt.callLater(() => root.naming = one.id)
            else Past.remove_chat(one.id)
        }
        width: 172; height: rows.contentHeight + 16
        transformOrigin: Drop.TopLeft
        onAboutToShow: { rows.currentIndex = 0; rows.forceActiveFocus() }
        onAboutToHide: about = ""
        contentItem: ListView {
            id: rows
            focus: true; model: menu.ways; boundsBehavior: Flickable.StopAtBounds; keyNavigationWraps: true
            highlightFollowsCurrentItem: false; highlight: RowGlow { rests: menu.beat < 60 }
            Keys.onReturnPressed: menu.take(menu.ways[currentIndex].id)
            Keys.onSpacePressed: menu.take(menu.ways[currentIndex].id)
            delegate: Item {
                id: way
                required property var modelData
                required property int index
                width: rows.width; height: 40
                opacity: menu.part(index); transform: Translate { y: menu.drift(way.index) }
                Accessible.role: Accessible.MenuItem
                Accessible.name: modelData.label
                Accessible.onPressAction: menu.take(modelData.id)
                LiveIcon { x: 12; anchors.verticalCenter: parent.verticalCenter; name: way.modelData.icon; size: 17; color: way.modelData.id === "bin" ? Theme.c.bad : Theme.c.soft; lively: rows.currentIndex === way.index && menu.visible }
                Txt { x: 40; anchors.verticalCenter: parent.verticalCenter; text: way.modelData.label; wrapMode: Text.NoWrap; color: way.modelData.id === "bin" ? Theme.c.bad : Theme.c.ink }
                MouseArea { anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor; onEntered: rows.currentIndex = way.index; onClicked: menu.take(way.modelData.id) }
            }
        }
    }
}
