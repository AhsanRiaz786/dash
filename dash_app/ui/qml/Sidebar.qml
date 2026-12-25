import QtQuick
import Dash

Rectangle {
    id: root
    property string page: ""
    property bool narrow: false
    signal picked(string id)
    readonly property var places: [
        { id: "session", label: "Live", icon: "audio-lines" }, { id: "practice", label: "Practice", icon: "messages-square" },
        { id: "history", label: "History", icon: "history" }, { id: "documents", label: "Documents", icon: "file-text" },
        { id: "settings", label: "Settings", icon: "settings" }]
    readonly property int at: places.findIndex(p => p.id === page)
    property int over: -1
    readonly property bool starting: Live.state === "starting"
    readonly property string sign: starting ? "x" : Live.on ? "square" : Models.ready ? "play" : "download"
    function press() { if (Live.on || Models.ready) Live.toggle(); else { Models.start(); picked("session") } }
    color: Theme.c.field
    Rectangle { anchors.right: parent.right; width: 1; height: parent.height; color: Theme.c.fieldLine }

    Row {
        x: root.narrow ? 16 : 17; y: 20
        spacing: Theme.c.bold ? 13 : 9
        Mark { size: 36; seat: Theme.c.bold }
        Txt { visible: !root.narrow; text: "Dash"; kind: "title"; font.pixelSize: 22; color: Theme.c.fieldInk; anchors.verticalCenter: parent.verticalCenter }
    }
    Item {
        id: list
        x: 12; y: 78; width: parent.width - 24; height: root.places.length * 42
        Rectangle {
            // One highlight follows the pointer from row to row.
            y: Math.max(0, root.over) * 42; width: parent.width; height: 40; radius: 11
            color: Theme.c.fieldInk; opacity: root.over >= 0 && root.over !== root.at ? 0.055 : 0
            Behavior on y { enabled: Theme.motion; Spring {} }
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
                y: index * 42; width: list.width; height: 40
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
            y: Math.max(0, root.at) * 42; width: parent.width; height: 40; radius: 11
            color: Theme.c.here
            border { width: Theme.c.bold ? 0 : 1; color: Theme.c.line }
            Behavior on y { enabled: Theme.motion; Spring {} }
            Rectangle { x: 10; y: 1; width: parent.width - 20; height: 1; color: Theme.c.topLight; visible: !Theme.c.bold }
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
                        y: index * 42 - plate.y; width: list.width; height: 40
                        Words { place: twin.modelData; over: true; pressed: twin.row?.pressed ?? false; lively: twin.row?.lively ?? false }
                    }
                }
            }
        }
    }
    component Words: Row {
        id: words
        property var place
        property bool over: false      // on the highlight
        property bool pressed: false
        property bool lively: false
        x: root.narrow ? 13 : 12
        anchors.verticalCenter: parent?.verticalCenter
        spacing: 11
        scale: pressed ? 0.96 : 1
        transformOrigin: Item.Left
        Behavior on scale { NumberAnimation { duration: Theme.ms(130) } }
        LiveIcon {
            name: words.place.icon; size: 19; chosen: words.over; lively: words.lively
            color: words.over ? Theme.c.hereMark : Theme.c.fieldSoft
            anchors.verticalCenter: parent.verticalCenter
        }
        Txt { visible: !root.narrow; text: words.place.label; kind: "strong"; font.weight: Font.Medium; color: words.over ? Theme.c.hereInk : Theme.c.fieldSoft; anchors.verticalCenter: parent.verticalCenter }
    }
    Feedback {
        // Sits on the floor of the bar, or on the listening button when that is there.
        x: 14; width: parent.width - 28
        y: parent.height - height - 14 - (floor.away ? 0 : floor.height + 10)
        Behavior on y { enabled: Theme.motion; Spring {} }
        narrow: root.narrow; shown: root.Window.window?.calm ?? true
    }
    Column {
        id: floor
        // The Live page has its own large button while it is in view, and Practice records by itself.
        readonly property bool away: root.page === "session" && !(Live.on && root.Window.window?.adrift) || root.page === "practice" && !Live.on
        anchors { left: parent.left; right: parent.right; bottom: parent.bottom; margins: 14 }
        spacing: 12
        opacity: away ? 0 : 1
        enabled: opacity > 0
        visible: opacity > 0
        // It waits until the button above has moved up, and is gone before that comes down.
        Behavior on opacity { SequentialAnimation { PauseAnimation { duration: Theme.ms(floor.away ? 0 : 190) } NumberAnimation { duration: Theme.ms(floor.away ? 60 : 160) } } }
        Voice { visible: !root.narrow && Live.on; ink: Theme.c.fieldInk; hot: Theme.c.bold ? Theme.c.moon : Theme.c.warm; anchors.horizontalCenter: parent.horizontalCenter; width: parent.width - 12; height: 30; bars: 21; thick: 2.4; level: Live.level; open: Live.on }
        Push {
            visible: !root.narrow
            width: parent.width
            text: root.starting ? "Cancel" : Live.on ? "Stop listening" : Models.ready ? "Start listening" : Models.busy ? "Getting speech files" : "Get speech files"
            icon: root.sign
            busy: !Live.on && Models.busy && !Models.ready
            onClicked: root.press()
        }
        IconPush { visible: root.narrow; anchors.horizontalCenter: parent.horizontalCenter; size: 40; icon: root.sign; hint: root.starting ? "Cancel" : Live.on ? "Stop listening" : Models.ready ? "Start listening" : "Get speech files"; on: Live.on; onClicked: root.press() }
    }
}
