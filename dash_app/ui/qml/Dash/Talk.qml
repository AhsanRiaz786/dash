import QtQuick

// The whole conversation, oldest on top. Only what changed is built again, so what stays does not move.
Column {
    id: root
    signal about()                  // the person wants to tell something about themselves
    readonly property int count: talks.count
    function last() { return lines.itemAt(lines.count - 1) }
    function match() {
        const now = Live.thread
        let n = 0
        while (n < talks.count && n < now.length && talks.get(n).number === now[n]) n++
        // The oldest leave a long conversation at its top.
        if (n === 0 && talks.count && now.length) { while (talks.count && !now.includes(talks.get(0).number)) talks.remove(0); while (n < talks.count && n < now.length && talks.get(n).number === now[n]) n++ }
        if (talks.count > n) talks.remove(n, talks.count - n)
        for (; n < now.length; n++) talks.append({ number: now[n] })
    }
    ListModel { id: talks }
    Connections { target: Live; function onKept_changed() { root.match() } }
    Component.onCompleted: match()
    spacing: 26
    Repeater {
        id: lines
        model: talks
        Rise {
            id: line
            required property int number
            readonly property bool current: Live.turn?.id === number
            readonly property var old: { Live.thread; return Live.read(number) }
            width: root.width; rise: 14
            Exchange { width: parent.width; current: line.current; turn: line.current ? Live.turn : line.old; pieces: line.current ? Live.pieces : line.old.pieces; onAbout: root.about() }
        }
    }
}
