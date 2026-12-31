import QtQuick
import QtQuick.Dialogs
import Dash

Item {
    id: page
    // Taken up where the person left it.
    property string source: ""
    property bool saved: false
    property int open: -1
    onOpenChanged: Past.opened(open)
    property var going: []            // answers that are folding away
    property var asked: []            // and those that Dash was already told to delete
    function look() { Past.filter(find.text, source, saved) }
    function stay(work) { const y = list.contentY; work(); Qt.callLater(() => { list.forceLayout(); list.contentY = Math.max(0, Math.min(y, list.contentHeight - list.height + list.bottomMargin)) }) }
    function remove(id) { if (!going.includes(id)) { going = [...going, id]; leave.restart() } }
    function finish() { const now = going.filter(id => !asked.includes(id)); asked = [...asked, ...now]; for (const id of now) Past.remove(id) }
    function settle(ids) { stay(() => {}); Qt.callLater(() => { going = going.filter(id => !ids.includes(id)); asked = asked.filter(id => !ids.includes(id)) }) }
    Connections {
        target: Past
        function onRemoved(id) { page.settle([id]) }
        function onFailed() { page.settle(page.asked) }
    }
    Component.onDestruction: finish()
    Timer { id: leave; interval: Theme.ms(260) + 10; onTriggered: page.finish() }
    property bool there: false
    onSourceChanged: if (there) look()
    onSavedChanged: if (there) look()
    Component.onCompleted: {
        const last = Past.looking
        find.text = last.words; source = last.source; saved = last.saved; open = last.open; there = true
        Past.refresh()
        if (open >= 0) list.positionViewAtIndex(Past.items.findIndex(one => one.id === open), ListView.Contain)
    }
    Timer { id: soon; interval: 140; onTriggered: page.look() }
    FileDialog {
        id: file
        fileMode: FileDialog.SaveFile; title: "Save your history"; nameFilters: ["Spreadsheet (*.csv)"]; defaultSuffix: "csv"
        onAccepted: { const n = Past.export(selectedFile); Window.window.say(n === -2 ? "Your history is busy. Try again in a moment." : n < 0 ? "Dash could not save there. Choose another folder." : n + (n === 1 ? " answer saved" : " answers saved"), n < 0 ? "triangle-alert" : "check") }
    }
    Item {
        id: top
        x: Math.max(36, (parent.width - width) / 2); y: 30
        width: Math.min(parent.width - 72, parent.width > 1120 ? 920 : 760); height: 140
        readonly property bool bare: Past.items.length === 0 && !Past.filtered && !find.text      // nothing to search, save or delete yet
        RollText { arrive: true; text: "History"; kind: "display"; font.pixelSize: 30 }
        Row {
            anchors.right: parent.right
            spacing: 4
            visible: !top.bare
            Push { small: true; kind: "ghost"; icon: "message-circle"; text: "Chat"; onClicked: Window.window.open("ask") }
            Push { small: true; kind: "ghost"; icon: "download"; text: "Save as a table"; enabled: Past.items.length > 0; onClicked: file.open() }
            Push { small: true; kind: "ghost"; icon: "trash-2"; text: "Delete all"; enabled: Past.items.length > 0; onClicked: Window.window.ask("Delete all history?", "Every saved question and answer goes for good.", "Delete all", () => { if (Past.clear()) Window.window.say("History deleted", "check") }, "", "Keep my history") }
        }
        Row {
            y: 60; width: parent.width; spacing: 10
            visible: !top.bare
            Field { id: find; width: parent.width - kinds.width - star.width - 20; icon: "search"; placeholder: "Search"; hints: ["refunds", "release date", "my team"]; clearable: true; onEdited: soon.restart(); Keys.onEscapePressed: { text = ""; page.look() } }
            Segments { id: kinds; height: 42; name: "Show"; options: [{ id: "", label: "All" }, { id: "voice", label: "Heard" }, { id: "text", label: "Typed" }, { id: "screen", label: "Screen" }, { id: "practice", label: "Practice" }]; value: page.source; onPicked: id => page.source = id }
            Pill { id: star; height: 42; icon: "star"; text: "Starred"; chosen: page.saved; onClicked: page.saved = !page.saved }
        }
    }
    ListView {
        id: list
        anchors { top: top.bottom; bottom: parent.bottom; left: top.left; right: top.right }
        clip: true
        spacing: 8
        bottomMargin: 30
        boundsBehavior: Flickable.StopAtBounds
        model: Past.items
        footer: Item { width: list.width; height: Past.more ? 62 : 0; visible: Past.more; Push { anchors.centerIn: parent; text: "Show older answers"; icon: "history"; onClicked: page.stay(() => Past.show_more()) } }
        delegate: Column {
            id: row
            required property var modelData
            required property int index
            readonly property bool wide: page.open === modelData.id
            readonly property bool first: index === 0 || Past.items[index - 1]?.day !== modelData.day
            readonly property bool leaving: page.going.includes(modelData.id)
            property bool shut: Theme.motion && Past.back === modelData.id      // it was just put back, so it unfolds
            Component.onCompleted: if (shut) { Past.settled(); shut = false }
            width: list.width
            spacing: 8
            // The day stays when more answers of that day follow.
            readonly property bool alone: first && Past.items[index + 1]?.day !== modelData.day
            Txt { visible: row.first; opacity: row.alone && (row.leaving || row.shut) ? 0 : 1; Behavior on opacity { NumberAnimation { duration: Theme.ms(180) } } topPadding: row.index ? 12 : 0; text: row.modelData.day; kind: "label"; color: Theme.c.faint }
            Panel {
                id: box
                width: parent.width; pad: 0
                opacity: row.leaving || row.shut ? 0 : 1
                Behavior on opacity { NumberAnimation { duration: Theme.ms(180) } }
                implicitHeight: row.leaving || row.shut ? 0 : line.height + (row.wide ? reply.implicitHeight + 24 : 0)
                clip: true
                Behavior on implicitHeight { enabled: Theme.motion; NumberAnimation { duration: 260; easing.type: Easing.OutCubic } }
                Item {
                    id: line
                    // Open, the whole question can be read.
                    width: parent.width; height: row.wide ? Math.max(54, asks.implicitHeight + 32) : 54
                    Behavior on height { enabled: Theme.motion; NumberAnimation { duration: 260; easing.type: Easing.OutCubic } }
                    activeFocusOnTab: true
                    Accessible.role: Accessible.Button
                    Accessible.name: row.modelData.question
                    Keys.onReturnPressed: page.open = row.wide ? -1 : row.modelData.id
                    Keys.onSpacePressed: page.open = row.wide ? -1 : row.modelData.id
                    FocusRing { target: line; radius: Theme.radius; anchors.margins: 0 }
                    MouseArea { id: over; anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor; onClicked: page.open = row.wide ? -1 : row.modelData.id }
                    Chip { id: chip; lively: over.containsMouse; x: 15; y: (54 - height) / 2; name: ({ voice: "audio-lines", typed: "message-circle", text: "mouse-pointer-2", screen: "scan", practice: "messages-square" })[row.modelData.source] ?? "info" }
                    Txt { id: asks; anchors { left: chip.right; leftMargin: 12; right: acts.left; rightMargin: 10 } y: lineCount > 1 ? 16 : (54 - height) / 2; text: row.modelData.question; kind: "strong"; font.weight: Font.Medium; maximumLineCount: row.wide ? 100 : 1; elide: Text.ElideRight }
                    Row {
                        id: acts
                        anchors { right: parent.right; rightMargin: 12 } y: (54 - height) / 2
                        Txt { text: row.modelData.time; kind: "small"; font.features: { "tnum": 1 } anchors.verticalCenter: parent.verticalCenter; rightPadding: 8 }
                        IconPush { size: 30; iconSize: 15; icon: "star"; fill: row.modelData.saved; ink: row.modelData.saved ? Theme.c.warm : Theme.c.faint; hint: row.modelData.saved ? "Remove star" : "Star"; onClicked: page.stay(() => Past.save(row.modelData.id, !row.modelData.saved)) }
                        Icon { name: "chevron-down"; size: 16; color: Theme.c.faint; anchors.verticalCenter: parent.verticalCenter; rotation: row.wide ? 180 : 0; Behavior on rotation { NumberAnimation { duration: Theme.ms(240); easing.type: Easing.OutBack } } }
                    }
                }
                Column {
                    id: reply
                    x: 53; y: line.height; width: parent.width - 75; spacing: 12
                    opacity: row.wide ? 1 : 0
                    enabled: row.wide
                    Behavior on opacity { NumberAnimation { duration: Theme.ms(200) } }
                    Answer { visible: !row.modelData.parts; width: parent.width; pieces: row.wide && visible ? Live.split(row.modelData.answer) : [] }
                    Loader {
                        // A practice answer reads as it did on its own page.
                        active: row.wide && !!row.modelData.parts; visible: active; width: parent.width
                        sourceComponent: Column {
                            spacing: 14
                            Txt { width: parent.width; text: row.modelData.parts.said; color: Theme.c.soft }
                            Verdict { width: parent.width; dense: true; found: row.modelData.parts }
                        }
                    }
                    Row {
                        spacing: 4
                        Txt { text: row.modelData.provider ? row.modelData.provider + ", " + row.modelData.seconds + " s" : ""; kind: "small"; anchors.verticalCenter: parent.verticalCenter; rightPadding: 8 }
                        CopyPush { value: row.modelData.answer }
                        Push { visible: row.modelData.source !== "practice"; small: true; kind: "ghost"; icon: "message-circle"; text: "Go on with this"; onClicked: { const window = Window.window; if (Live.carry_on(row.modelData.id)) window.open("ask"); else window.say("Your history is busy. Try again in a moment.", "triangle-alert") } }
                        Push { visible: row.modelData.source === "practice"; small: true; kind: "ghost"; icon: "rotate-ccw"; text: "Practise again"; onClicked: { const window = Window.window; if (Coach.ask(row.modelData.question)) window.open("practice"); else window.say("Finish what you began in Practice first", "messages-square") } }
                        IconPush { size: 30; iconSize: 15; icon: "trash-2"; hint: "Delete this answer"; onClicked: page.remove(row.modelData.id) }
                    }
                }
            }
        }
    }
    Empty {
        readonly property bool none: Past.items.every(one => page.going.includes(one.id))
        opacity: none ? 1 : 0; visible: opacity > 0; enabled: none
        Behavior on opacity { NumberAnimation { duration: Theme.ms(240) } }
        anchors.centerIn: parent; width: parent.width - 80
        mood: Past.stuck ? "worried" : Past.filtered ? "thinking" : "asleep"
        title: Past.stuck ? "Your history is busy" : Past.filtered ? "Nothing matches" : "No answers yet"
        note: Past.stuck ? "Another program is using its file. What you saved is safe, and Dash keeps trying." : Past.filtered ? "Try fewer words or another filter." : !Prefs.v.history_save ? "Saving is turned off, so answers are not kept." : "Your questions and answers appear here."
        Push { visible: !Past.stuck; text: Past.filtered ? "Show everything" : !Prefs.v.history_save ? "Turn saving on" : "Try a practice question"; icon: Past.filtered ? "x" : !Prefs.v.history_save ? "check" : "messages-square"; onClicked: { if (Past.filtered) { find.text = ""; page.source = ""; page.saved = false; page.look() } else if (!Prefs.v.history_save) Prefs.set("history.save", true); else Window.window.open("practice") } }
    }
}
