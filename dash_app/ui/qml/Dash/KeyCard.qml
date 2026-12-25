import QtQuick

// One provider: get a key, paste it, test it. A key is only saved once it works.
Panel {
    id: root
    property string which: "groq"            // groq, groq_backup, gemini, ollama, other
    property string title: ""
    property string note: ""
    readonly property bool local: which === "ollama"
    readonly property bool open: which === "other"      // any server, with or without a key
    readonly property string hint: Accounts.hints[which] ?? ""
    readonly property bool busy: Accounts.testing === which
    property bool good: false
    property var trouble: null
    property bool editing: false
    signal passed()

    Connections {
        target: Accounts
        function onTested(name, ok, detail) {
            if (name !== root.which) return
            root.good = ok; root.trouble = ok ? null : detail
            if (ok) { key.text = ""; key.shown = false; root.editing = false; root.passed() }
        }
    }
    Column {
        width: parent.width; spacing: 13
        Item {
            width: parent.width; height: Math.max(26, words.height)
            Chip { id: chip; name: root.local ? "cpu" : "key-round" }
            Column {
                id: words
                anchors { left: chip.right; leftMargin: 11; right: state.left; rightMargin: 10 }
                Txt { text: root.title; kind: "strong" }
                Txt { width: parent.width; text: root.note; kind: "small" }
            }
            Tag { id: state; anchors { right: parent.right; top: parent.top; topMargin: 2 } visible: root.hint !== "" || root.good; tone: "brand"; text: root.local ? "Running" : root.good ? "Works" : "Saved" }
        }
        Field {
            id: address
            visible: root.open
            width: parent.width
            label: "Server address"; icon: "plug"; mono: true
            Component.onCompleted: text = Prefs.v.other_url
            onEdited: { root.trouble = null; if (text.trim()) Prefs.set("other.url", text) }
        }
        Row {
            visible: !root.local && root.hint !== "" && !root.editing
            width: parent.width; spacing: 9
            Rectangle {
                width: parent.width - 9 * 3 - check.width - swap.width - bin.width; height: 42; radius: 11
                color: Theme.c.sunk; border { width: 1; color: Theme.c.line }
                Txt { x: 14; anchors.verticalCenter: parent.verticalCenter; text: root.hint; kind: "mono"; font.pixelSize: 13 }
            }
            Push { id: check; height: 42; text: "Test"; icon: root.good ? "check" : "plug"; busy: root.busy; onClicked: { root.trouble = null; Accounts.check(root.which, "") } }
            Push { id: swap; height: 42; text: "Change"; icon: "pencil"; onClicked: { root.editing = true; key.input.forceActiveFocus() } }
            IconPush { id: bin; size: 42; icon: "trash-2"; hint: "Remove this key"; onClicked: { root.good = false; Accounts.remove(root.which); Window.window.say("Key removed", "check") } }
        }
        Row {
            visible: !root.local && (root.hint === "" || root.editing)
            width: parent.width; spacing: 9
            Field {
                id: key
                width: parent.width - save.width - 9 - (stop.visible ? stop.width + 9 : 0)
                secret: true; placeholder: root.open ? "Paste your key, if it needs one" : "Paste your key"; icon: "key-round"
                error: root.trouble ? root.trouble.title + " " + root.trouble.fix : ""
                onEdited: root.trouble = null
                onAccepted: if (text) Accounts.check(root.which, text)
            }
            Push { id: save; height: 42; text: "Test and save"; icon: "plug"; kind: key.text ? "main" : "plain"; enabled: key.text !== "" || (root.open && address.text.trim() !== ""); busy: root.busy; onClicked: Accounts.check(root.which, key.text) }
            Push { id: stop; visible: root.editing; height: 42; text: "Cancel"; icon: "x"; onClicked: { root.editing = false; key.text = ""; root.trouble = null } }
        }
        Row {
            visible: root.local
            spacing: 9
            Push { text: "Check the connection"; icon: "plug"; busy: root.busy; onClicked: Accounts.check("ollama", "") }
        }
        Notice { width: parent.width; problem: root.trouble && (root.local || (root.hint !== "" && !root.editing)) ? root.trouble : null }
        Push {
            visible: root.local || (root.hint === "" && root.which !== "groq_backup" && !root.open)
            small: true; kind: "ghost"; next: true; text: root.local ? "Get Ollama" : "Create a free key"
            onClicked: Desk.open(root.which.split("_")[0])
        }
    }
}
