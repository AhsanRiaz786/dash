import QtQuick

// What became of the files someone added: waiting in line, or left out and why.
Column {
    id: root
    spacing: 9
    visible: Docs.waiting.length > 0 || !!Docs.problem
    Notice {
        width: parent.width; warm: true; closable: true
        problem: !Docs.waiting.length || Docs.busy ? null : { kind: "wait",
            title: Docs.waiting.length === 1 ? Docs.waiting[0] + " is next in line" : Docs.waiting.length + " files are next in line",
            fix: Models.busy ? "Dash reads " + (Docs.waiting.length === 1 ? "it" : "them") + " when its download ends: " + Models.detail + "." : "Dash needs one download first: " + Models.detail + "." }
        action: Models.busy ? "" : "Download"
        onActed: Models.start()
        onClosed: Docs.forget_waiting()
    }
    Notice { width: parent.width; problem: Docs.problem; closable: true; onClosed: Docs.dismiss() }
}
