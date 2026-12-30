import QtQuick

// The files Dash has read, with what each one is.
Frame {
    id: root
    // Only a real change builds the rows again, not every step of reading a file.
    readonly property string list: JSON.stringify(Docs.items)
    readonly property var files: JSON.parse(list)
    property var known: null
    property string going: ""
    property Item over: null
    onFilesChanged: over = null
    visible: files.length > 0
    title: "Your files"; icon: "folder"
    aside: Txt { text: root.files.length === 1 ? "1 file" : root.files.length + " files"; kind: "small"; font.features: { "tnum": 1 } }
    Component.onCompleted: known = files.map(f => f.id)
    function leave(id) { finish(); over = null; going = id; gone.restart() }
    function finish() {
        if (!going) return
        gone.stop()
        const id = going, window = Window.window
        if (Docs.remove(id)) window?.say("Removed from Dash. Your own file is untouched.", "check")
        going = ""
    }
    Component.onDestruction: if (going) Docs.remove(going)
    Timer { id: gone; interval: Theme.ms(260) + 10; onTriggered: root.finish() }
    RowLight { over: root.over }
    Column {
        width: parent.width
        Repeater {
            model: root.files
            Item {
                id: row
                required property var modelData
                required property int index
                property bool shut: Theme.motion && root.known !== null && !root.known.includes(modelData.id)
                readonly property bool away: shut || root.going === modelData.id
                width: parent?.width ?? 0; height: away ? 0 : 62
                opacity: away ? 0 : 1; clip: height < 62
                Behavior on height { enabled: Theme.motion; NumberAnimation { duration: 260; easing.type: Easing.OutCubic } }
                Behavior on opacity { NumberAnimation { duration: Theme.ms(180) } }
                Component.onCompleted: if (shut) { root.known = [...root.known, modelData.id]; shut = false }
                HoverHandler { onHoveredChanged: if (hovered) root.over = row; else if (root.over === row) root.over = null }
                Rectangle { visible: row.index > 0; x: 16; width: parent.width - 32; height: 1; color: Theme.c.line; opacity: 0.75 }
                Chip { id: chip; lively: root.over === row; x: 16; y: 16; name: ({ resume: "user-round", notes: "file-text", code: "code" })[row.modelData.kind] }
                Column {
                    anchors { left: chip.right; leftMargin: 12; right: sort.left; rightMargin: 12 }
                    y: 11
                    Txt { width: parent.width; text: row.modelData.name; kind: "strong"; font.weight: Font.Medium; wrapMode: Text.NoWrap; elide: Text.ElideMiddle }
                    Txt { text: "Added " + row.modelData.added; kind: "small" }
                }
                Pick { id: sort; anchors { right: bin.left; rightMargin: 6 } y: 14; width: 116; height: 34; name: "What this file is"; value: row.modelData.kind; options: [{ id: "resume", label: "Résumé", note: "For questions about you" }, { id: "notes", label: "Notes", note: "Lectures, papers, plans" }, { id: "code", label: "Code", note: "Your own programs" }]; onPicked: id => Docs.sort(row.modelData.id, id) }
                IconPush { id: bin; anchors { right: parent.right; rightMargin: 12 } y: 31 - height / 2; icon: "trash-2"; hint: "Remove"; onClicked: root.leave(row.modelData.id) }
            }
        }
    }
}
