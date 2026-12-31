import QtQuick
import Dash

Rectangle {
    id: root
    property string page: ""
    property bool narrow: false
    property bool foldable: true
    signal picked(string id)
    signal fold()
    signal shrink()                    // to the small window
    signal talk(int id)                // a conversation, 0 for the one that is going on
    signal begin()                     // a new one
    // 0 is open, 1 is folded to the icons. The words are gone before there is no room for them.
    readonly property real folded: Math.max(0, Math.min(1, (214 - width) / 146))
    readonly property real wordy: Math.max(0, 1 - folded * 2.6)
    readonly property real iconic: Math.max(0, Math.min(1, folded * 3 - 1.1))
    readonly property var places: [
        { id: "session", label: "Live", icon: "audio-lines" }, { id: "ask", label: "Ask", icon: "message-circle" }, { id: "meetings", label: "Meetings", icon: "list-checks" }, { id: "practice", label: "Practice", icon: "messages-square" },
        { id: "documents", label: "Documents", icon: "file-text" }, { id: "profile", label: "Profile", icon: "user-round" },
        { id: "settings", label: "Settings", icon: "settings" }]
    readonly property int at: places.findIndex(p => p.id === (page === "history" ? "ask" : page))
    // Five places on top, the person and the settings at the bottom, the conversations between them.
    readonly property int upper: 5
    readonly property real low: Math.max(upper * 42, tell.y - list.y - (places.length - upper) * 42 - 4)
    function spot(at) { return at <= upper - 1 ? at * 42 : at >= upper ? low + (at - upper) * 42 : (upper - 1) * 42 + (at - upper + 1) * (low - (upper - 1) * 42) }
    property int over: -1
    property bool settled: false       // nothing glides while the window opens
    Timer { running: true; interval: 500; onTriggered: root.settled = true }
    readonly property bool starting: Live.state === "starting"
    readonly property bool canListen: Accounts.stt_cloud ? Accounts.stt_ready : Models.ready
    readonly property string sign: starting ? "x" : Live.on ? "square" : canListen ? "play" : Accounts.stt_cloud ? "key-round" : "download"
    function press() { if (Live.on || canListen) Live.toggle(); else if (Accounts.stt_cloud) Window.window.open("settings.listening"); else { Models.start(); picked("session") } }
    color: Theme.c.glass ? "transparent" : Theme.c.field
    Glass { anchors { margins: 8; rightMargin: 0 } radius: 24; color: Theme.c.tray; much: 0.55; lens: 24 }
    Rectangle { visible: !Theme.c.plump && !Theme.c.glass; anchors.right: parent.right; width: 1; height: parent.height; color: Theme.c.fieldLine }
    Repeater {
        // In the soft theme the bar ends in down instead of a straight line.
        model: Theme.c.plump ? Math.ceil(root.height / 30) + 1 : 0
        Rectangle { required property int index; width: 34; height: 34; radius: 17; x: root.width - 25; y: index * 30 - 17; color: root.color; antialiasing: true }
    }

    Row {
        x: 14; y: 20
        spacing: Theme.c.bold ? 13 : 9
        Mark { size: 40; seat: Theme.c.bold; opacity: opener.lit ? 0 : 1; Behavior on opacity { NumberAnimation { duration: Theme.ms(140) } } }
        Txt { opacity: root.wordy; visible: opacity > 0; text: "Dash"; kind: "title"; font.pixelSize: 22; color: Theme.c.fieldInk; anchors.verticalCenter: parent.verticalCenter }
    }
    IconPush {
        // Open, it stands at the end of the first row. Folded, the mascot turns into it under the pointer.
        id: opener
        readonly property bool lit: root.narrow && root.foldable && (spot.hovered || activeFocus && (Window.window?.keyboard ?? false))
        visible: root.foldable
        size: 38; iconSize: 19; icon: "panel-left"; ink: Theme.c.fieldSoft
        x: root.width - width - 12 - 3 * root.folded; y: 21
        opacity: root.narrow ? (lit ? 1 : 0) : root.wordy
        Behavior on opacity { enabled: root.narrow; NumberAnimation { duration: Theme.ms(140) } }
        hint: (root.narrow ? "Open the menu" : "Fold the menu") + "  " + (Desk.mac ? "⌘B" : "Ctrl+B")
        HoverHandler { id: spot }
        onClicked: root.fold()
    }
    IconPush {
        // The conversation alone, small and in front of other apps.
        visible: root.wordy > 0; opacity: root.wordy; enabled: !root.narrow
        size: 38; iconSize: 19; icon: "window-small"; ink: Theme.c.fieldSoft; hint: "Small window  " + (Desk.mac ? "⌘J" : "Ctrl+J")
        x: root.width - width - (root.foldable ? 50 : 12); y: 21
        onClicked: root.shrink()
    }
    Item {
        id: list
        x: 12; y: 78; width: parent.width - 24; height: root.low + (root.places.length - root.upper) * 42
        Rectangle {
            // One highlight follows the pointer from row to row.
            property real at: Math.max(0, root.over)
            y: root.spot(at); width: parent.width; height: 40; radius: 11
            color: Theme.c.fieldInk; opacity: root.over >= 0 && root.over !== root.at ? 0.055 : 0
            Behavior on at { enabled: Theme.motion; Spring { epsilon: 0.005 } }
            Behavior on opacity { NumberAnimation { duration: Theme.ms(130) } }
        }
        Repeater {
            id: rows
            model: root.places
            Item {
                id: row
                required property var modelData
                required property int index
                readonly property bool here: index === root.at
                readonly property alias pressed: press.pressed
                readonly property alias lively: press.containsMouse
                y: root.spot(index); width: list.width; height: 40
                activeFocusOnTab: true
                Accessible.role: Accessible.PageTab
                Accessible.name: modelData.label
                Accessible.selected: here
                Accessible.onPressAction: root.picked(modelData.id)
                Keys.onReturnPressed: root.picked(modelData.id)
                Keys.onSpacePressed: root.picked(modelData.id)
                Keys.onDownPressed: rows.itemAt((index + 1) % rows.count).forceActiveFocus()
                Keys.onUpPressed: rows.itemAt((index + rows.count - 1) % rows.count).forceActiveFocus()
                FocusRing { target: row; radius: 13 }
                Words { place: row.modelData; pressed: row.pressed; lively: row.lively }
                MouseArea {
                    id: press
                    anchors.fill: parent
                    hoverEnabled: true
                    cursorShape: Qt.PointingHandCursor
                    onEntered: root.over = row.index
                    onExited: if (root.over === row.index) root.over = -1
                    onClicked: root.picked(row.modelData.id)
                }
                Hint { text: root.narrow ? row.modelData.label : ""; shown: press.containsMouse; x: row.width + 8; y: 4 }
            }
        }
        Rectangle {
            // The page you are on. The words are drawn a second time in here, in its own colours,
            // so they change exactly where its edge passes.
            id: plate
            // Its front edge leaves first and the back edge follows, so it stretches on the way.
            property real ahead: Math.max(0, root.at)
            property real behind: Math.max(0, root.at)
            readonly property real from: root.spot(Math.min(ahead, behind))
            Behavior on ahead { enabled: Theme.motion; Spring { epsilon: 0.005 } }
            Behavior on behind { enabled: Theme.motion; NumberAnimation { duration: 380; easing.type: Easing.OutCubic } }
            y: from; width: parent.width; height: 40 + Math.min(110, root.spot(Math.max(ahead, behind)) - from); radius: 11
            color: Theme.c.here
            Rectangle { x: 10; y: 1; width: parent.width - 20; height: 1; color: "#38FFFFFF" }
            Item {
                anchors.fill: parent; clip: true
                Accessible.ignored: true
                Repeater {
                    model: root.places
                    Item {
                        id: twin
                        required property var modelData
                        required property int index
                        readonly property Item row: rows.count > index ? rows.itemAt(index) : null
                        y: root.spot(index) - plate.y; width: list.width; height: 40
                        Words { place: twin.modelData; over: true; pressed: twin.row?.pressed ?? false; lively: twin.row?.lively ?? false }
                    }
                }
            }
        }
    }
    IconPush {
        // Stands on the row it belongs to.
        visible: root.wordy > 0; opacity: root.wordy; enabled: !root.narrow
        x: root.width - 12 - width - 3; y: list.y + root.spot(1) + 4
        size: 32; iconSize: 17; icon: "plus"; ink: root.at === 1 ? Theme.c.hereInk : Theme.c.fieldSoft; pal: root.at === 1 ? Object.assign({}, Theme.c, { ink: Theme.c.hereInk }) : Theme.c
        hint: "New chat  " + (Desk.mac ? "⌘N" : "Ctrl+N")
        onClicked: root.begin()
    }
    ChatList {
        // As wide as in the open menu, so nothing is cut while it folds.
        x: 12; width: 190; y: list.y + root.upper * 42 + 2; height: root.low - root.upper * 42 - 8
        visible: root.wordy > 0; opacity: root.wordy; enabled: !root.narrow
        here: root.page === "ask"
        onChosen: id => root.talk(id)
    }
    component Words: Row {
        id: words
        property var place
        property bool over: false      // on the highlight
        property bool pressed: false
        property bool lively: false
        x: 12
        anchors.verticalCenter: parent?.verticalCenter
        spacing: 11
        scale: pressed ? 0.96 : 1
        transformOrigin: Item.Left
        Behavior on scale { NumberAnimation { duration: Theme.ms(130) } }
        LiveIcon {
            name: words.place.icon; size: 20; lively: words.lively; sounding: words.place.id === "session" && Live.on
            color: words.over ? Theme.c.hereInk : Theme.c.fieldSoft
            second: words.over ? Theme.c.hereMark : words.lively || words.place.id === "session" && Live.on || !Theme.c.bold ? Theme.c.warm : color
            anchors.verticalCenter: parent.verticalCenter
        }
        RollText { opacity: root.wordy; visible: opacity > 0; Accessible.ignored: true; lively: words.lively && !words.over; text: words.place.label; kind: "strong"; font.weight: Font.Medium; color: words.over ? Theme.c.hereInk : Theme.c.fieldSoft; anchors.verticalCenter: parent.verticalCenter }
    }
    Feedback {
        // A quiet row above the button that starts Dash.
        id: tell
        x: 12; width: parent.width - 24; y: parent.height - height - lift
        property real lift: floor.height + 24 + (fresh.shown ? fresh.height + 10 : 0)      // only this glides, so it stays put while the window is resized
        Behavior on lift { enabled: Theme.motion && root.settled; Spring { epsilon: 0.3 } }
        narrow: root.narrow; shown: root.Window.window?.quiet ?? true
    }
    Item {
        // A new version waits between the two. It comes and goes with a short movement.
        id: fresh
        readonly property bool shown: Updates.waits && tell.shown
        readonly property string words: Updates.state === "failed" ? "Try the update again" : Updates.able ? "Update Dash" : "Get the new Dash"
        property real lift: floor.height + 26
        Behavior on lift { enabled: Theme.motion && root.settled; Spring { epsilon: 0.3 } }
        x: 14; width: parent.width - 28; height: 40; y: parent.height - height - lift
        opacity: shown ? 1 : 0; visible: opacity > 0; enabled: shown
        scale: shown ? 1 : 0.86
        Behavior on opacity { NumberAnimation { duration: Theme.ms(200) } }
        Behavior on scale { enabled: Theme.motion; Spring { lively: true; epsilon: 0.003 } }
        Push { opacity: root.wordy; visible: opacity > 0; width: 186; kind: "main"; text: fresh.words; wait: "Updating"; icon: "download"; busy: Updates.busy; enabled: !Updates.busy; hint: "Dash " + Updates.version; onClicked: Updates.go() }
        IconPush { opacity: root.iconic; visible: opacity > 0; anchors.horizontalCenter: parent.horizontalCenter; size: 40; icon: "download"; on: true; enabled: !Updates.busy; hint: Updates.busy ? "Updating" : fresh.words; onClicked: Updates.go() }
    }
    Column {
        id: floor
        // Always there. Only while Practice records, the microphone is taken.
        enabled: Live.on || !["opening", "recording"].includes(Coach.phase)
        anchors { left: parent.left; right: parent.right; bottom: parent.bottom; leftMargin: 14; rightMargin: 14; bottomMargin: 14 }
        spacing: 12
        Doing { visible: root.wordy > 0 && Live.on; opacity: root.wordy; anchors.horizontalCenter: parent.horizontalCenter; long_: true; busy: Live.on; doing: root.starting ? "connecting" : "listening"; ink: Theme.c.fieldInk; color: Theme.c.fieldSoft; text: root.starting ? "Getting ready" : Live.state === "hearing" ? "Hearing a voice" : "Listening" }
        Item {
        width: parent.width; height: 40
        Push {
            opacity: root.wordy; visible: opacity > 0
            width: 186; height: 40
            text: root.starting ? "Cancel" : Live.on ? "Stop listening" : root.canListen ? "Start listening" : Accounts.stt_cloud ? "Set up speech" : Models.busy ? "Getting speech files" : Models.paused ? "Carry on download" : "Get speech files"
            icon: root.sign
            busy: !Live.on && !Accounts.stt_cloud && Models.busy && !Models.ready; doing: ""
            onClicked: root.press()
        }
        // The same ground as the button has, so its icon can be seen on every colour.
        Rectangle { opacity: root.iconic; visible: opacity > 0 && !Live.on; anchors.horizontalCenter: parent.horizontalCenter; width: 40; height: 40; radius: 20; color: Theme.c.raised }
        IconPush { opacity: root.iconic; visible: opacity > 0; anchors.horizontalCenter: parent.horizontalCenter; size: 40; icon: root.sign; hint: root.starting ? "Cancel" : Live.on ? "Stop listening" : root.canListen ? "Start listening" : Accounts.stt_cloud ? "Set up speech" : "Get speech files"; on: Live.on; onClicked: root.press() }
        }
    }
}
