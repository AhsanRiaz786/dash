import QtQuick

// One provider: get a key, paste it, test it. A key is only saved once it works.
Panel {
    id: root
    property string which: "groq"            // a company, groq_backup, ollama or other
    property string title: ""
    property string note: ""
    readonly property bool local: which === "ollama"
    readonly property bool open: which === "other"      // any server, with or without a key
    readonly property string hint: Accounts.hints[which] ?? ""
    readonly property bool busy: Accounts.testing === which
    property bool good: false
    property bool odd: false             // what was typed names no server, so nothing is sent
    property var trouble: null
    property bool editing: false
    property bool steps: false               // spell out how to get a key
    readonly property var company: Accounts.companies.find(one => one.id === which.split("_")[0]) ?? null
    readonly property string maker: company?.label ?? ({ elevenlabs: "ElevenLabs", deepgram: "Deepgram", assemblyai: "AssemblyAI", mistral: "Mistral" })[which] ?? ""
    // What to do, in order. The last one is the field below.
    readonly property var guide: local ? [["Install Ollama from its website, then open it.", "Get Ollama", "ollama"], ["Download a model in it, such as Llama 3.2.", "", ""], ["Come back and check the connection.", "", ""]]
        : [["Open " + maker + "'s key page and sign in." + (company?.free ? " It is free." : ""), "Open the page", which.split("_")[0]]]
            .concat(company && !company.free ? [["Add a little credit. " + maker + " charges for each answer.", "Add credit", which + ".money"]] : [])
            .concat([["Create a new key with any name, then copy the long code.", "", ""]])
    readonly property bool lacks: !local && (hint === "" || editing)
    property bool wide: true                 // in a list, only the open one shows its tools
    signal turned()
    signal passed()
    signal troubled()
    onTroubleChanged: if (trouble) troubled()
    onWhichChanged: { good = false; trouble = null; editing = false; key.text = ""; key.shown = false }

    Connections {
        target: Accounts
        function onTested(name, ok, detail) {
            if (name !== root.which) return
            root.good = ok; root.trouble = ok ? null : detail
            if (!ok && key.visible && key.text) { key.input.forceActiveFocus(); key.input.selectAll() }     // so a new key replaces this one
            if (ok) { key.text = ""; key.shown = false; root.editing = false; root.passed() }
        }
    }
    Column {
        width: parent.width; spacing: root.wide ? 13 : 0
        Behavior on spacing { NumberAnimation { duration: Theme.ms(260); easing.type: Easing.OutCubic } }
        Item {
            id: head
            width: parent.width; height: Math.max(26, words.height)
            activeFocusOnTab: root.bare
            Accessible.role: Accessible.Button
            Accessible.ignored: !root.bare
            Accessible.name: root.title + (root.bare ? (root.wide ? ", open" : ", closed") : "")
            Accessible.onPressAction: if (root.bare) root.turned()
            Keys.onReturnPressed: if (root.bare) root.turned()
            Keys.onSpacePressed: if (root.bare) root.turned()
            FocusRing { target: head; anchors.margins: -8; radius: 12 }
            MouseArea { id: over; anchors { fill: parent; margins: -14 } enabled: root.bare; hoverEnabled: true; cursorShape: Qt.PointingHandCursor; onClicked: root.turned() }
            Chip { id: chip; name: "plug"; maker: root.open ? "" : root.which.split("_")[0] }
            Column {
                id: words
                anchors { left: chip.right; leftMargin: 11; right: state.left; rightMargin: 10 }
                Txt { text: root.title; kind: "strong" }
                Txt { width: parent.width; text: root.note; kind: "small" }
            }
            Row {
                id: state
                anchors { right: parent.right; verticalCenter: parent.verticalCenter }
                spacing: 10
                Tag { visible: root.hint !== "" || root.good; tone: "brand"; text: root.local ? "Running" : root.good ? "Works" : "Saved"; anchors.verticalCenter: parent.verticalCenter }
                Txt { visible: root.bare && !root.wide && root.hint === "" && !root.good; text: root.local ? "Check it" : "Add a key"; kind: "label"; color: over.containsMouse ? Theme.c.ink : Theme.c.soft; wrapMode: Text.NoWrap; anchors.verticalCenter: parent.verticalCenter }
                LiveIcon { visible: root.bare; name: "chevron-down"; size: 16; color: Theme.c.faint; lively: over.containsMouse; anchors.verticalCenter: parent.verticalCenter; rotation: root.wide ? 180 : 0; Behavior on rotation { NumberAnimation { duration: Theme.ms(260); easing.type: Easing.OutBack } } }
            }
        }
        Fold {
            width: parent.width; open: root.wide
            Column {
                width: parent.width; spacing: 13
                Column {
                    visible: root.steps && (root.local ? !Accounts.ready : root.lacks) && !root.open
                    width: parent.width; spacing: 9
                    Repeater {
                        model: root.guide
                        Item {
                            id: one
                            required property var modelData
                            required property int index
                            width: parent.width; height: Math.max(26, told.height, go.visible ? go.height : 0)
                            Rectangle { id: dot; width: 22; height: 22; radius: 11; color: Theme.c.tint; anchors.verticalCenter: parent.verticalCenter; Txt { anchors.centerIn: parent; text: one.index + 1; kind: "label"; font.pixelSize: 12; color: Theme.c.dark ? Theme.c.brand : "#8F2E06"; wrapMode: Text.NoWrap } }
                            Txt { id: told; anchors { left: dot.right; leftMargin: 11; right: go.visible ? go.left : parent.right; rightMargin: 10; verticalCenter: parent.verticalCenter } text: one.modelData[0] }
                            Push { id: go; visible: one.modelData[1] !== ""; anchors { right: parent.right; verticalCenter: parent.verticalCenter } small: true; kind: one.index ? "ghost" : "plain"; text: one.modelData[1]; icon: "external-link"; onClicked: Desk.open(one.modelData[2]) }
                        }
                    }
                }
                Field {
                    id: address
                    visible: root.open
                    width: parent.width
                    label: "Server address"; icon: "plug"; mono: true
                    Component.onCompleted: text = Prefs.v.other_url
                    error: root.odd && !text.endsWith("//") ? "This names no server. It looks like https://name.example/v1" : ""
                    onEdited: { root.trouble = null; root.odd = !Prefs.set("other.url", text) }
                }
                Row {
                    visible: !root.local && root.hint !== "" && !root.editing
                    width: parent.width; spacing: 9
                    Rectangle {
                        width: parent.width - 9 * 3 - check.width - swap.width - bin.width; height: 42; radius: 11
                        color: Theme.c.sunk; border { width: 1; color: Theme.c.line }
                        Txt { x: 14; anchors.verticalCenter: parent.verticalCenter; text: root.hint; kind: "mono"; font.pixelSize: 13 }
                    }
                    Push { id: check; height: 42; enabled: !root.odd; text: "Test"; icon: root.good ? "check" : "plug"; busy: root.busy; doing: "connecting"; onClicked: { root.trouble = null; Accounts.check(root.which, "") } }
                    Push { id: swap; height: 42; text: "Change"; icon: "pencil"; onClicked: { root.editing = true; key.input.forceActiveFocus() } }
                    IconPush { id: bin; size: 42; icon: "trash-2"; hint: "Remove this key"; onClicked: { root.good = false; if (Accounts.remove(root.which)) Window.window.say("Key removed", "check"); else Window.window.say("Your computer did not let Dash remove the key", "triangle-alert") } }
                }
                Row {
                    visible: !root.local && (root.hint === "" || root.editing)
                    width: parent.width; spacing: 9
                    Item {
                        id: third
                        visible: root.steps && root.lacks && !root.open
                        width: 24; height: 42
                        Rectangle { width: 22; height: 22; radius: 11; color: Theme.c.tint; anchors.verticalCenter: parent.verticalCenter; Txt { anchors.centerIn: parent; text: root.guide.length + 1; kind: "label"; font.pixelSize: 12; color: Theme.c.dark ? Theme.c.brand : "#8F2E06"; wrapMode: Text.NoWrap } }
                    }
                    Field {
                        id: key
                        width: parent.width - save.width - 9 - (third.visible ? 33 : 0) - (stop.visible ? stop.width + 9 : 0)
                        secret: true; placeholder: root.open ? (Accounts.elsewhere ? "Paste a key for this address" : "Paste your key, if it needs one") : root.steps ? "Paste the key here" : "Paste your key"; icon: "key-round"
                        error: root.trouble ? root.trouble.title + " " + root.trouble.fix : ""
                        onEdited: root.trouble = null
                        onAccepted: if (text && !root.odd) Accounts.check(root.which, text)
                    }
                    Push { id: save; height: 42; text: "Test and save"; icon: "plug"; kind: key.text ? "main" : "plain"; enabled: !root.odd && (key.text !== "" || (root.open && address.text.trim() !== "")); busy: root.busy; doing: "connecting"; onClicked: Accounts.check(root.which, key.text) }
                    Push { id: stop; visible: root.editing; height: 42; text: "Cancel"; icon: "x"; onClicked: { root.editing = false; key.text = ""; root.trouble = null } }
                }
                Txt {
                    visible: root.steps && !root.trouble && !root.editing && (root.local ? root.good : root.hint !== "")
                    width: parent.width; kind: "small"
                    readonly property string go: root.bare ? "" : " Press Continue."      // only the setup has something to continue to
                    text: root.good ? (root.local ? "It is running." : "This key works.") + go : root.bare ? "This key is saved. Press Test to see if it still works." : "This key is saved. Press Continue, or test it first."
                }
                Txt { visible: root.open && Accounts.elsewhere !== ""; width: parent.width; kind: "small"; text: "Your saved key belongs to " + Accounts.elsewhere + ", so Dash doesn't send it to this address." }
                Row {
                    visible: root.local
                    spacing: 9
                    Push { text: "Check the connection"; icon: "plug"; kind: root.steps && !Accounts.ready ? "main" : "plain"; busy: root.busy; doing: "connecting"; onClicked: Accounts.check("ollama", "") }
                }
                // Says it first: the cards change places after that, and this one is made again.
                Push { visible: root.bare && root.company !== null && root.which !== "groq_backup" && root.hint !== "" && !root.editing && Prefs.v.provider !== root.which; text: "Answer with " + root.maker; icon: "zap"; kind: "main"; onClicked: { Window.window.say(root.maker + " answers from now on", "check"); Accounts.use(root.which, "") } }
                Notice { width: parent.width; problem: root.trouble && (root.local || (root.hint !== "" && !root.editing)) ? root.trouble : null }
                Push {
                    x: -12
                    visible: !root.steps && (root.local || root.hint === "" && root.which !== "groq_backup" && !root.open)
                    small: true; kind: "ghost"; next: true; text: root.local ? "Get Ollama, it is free" : root.company?.free ? "Create a free key" : "Get a key"
                    onClicked: Desk.open(root.which.split("_")[0])
                }
            }
        }
    }
}
