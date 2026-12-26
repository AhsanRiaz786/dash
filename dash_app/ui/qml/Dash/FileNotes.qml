import QtQuick

// What became of the files someone added: waiting in line, or left out and why.
Column {
    id: root
    spacing: 9
    visible: Docs.waiting.length > 0 || !!Docs.problem
    Notice {
        width: parent.width; warm: true; closable: true
        problem: !Docs.waiting.length || Docs.busy ? null : { kind: "wait",
            title: (Docs.waiting.length === 1 ? Docs.waiting[0] + " is added" : Docs.waiting.length + " files are added"),
            fix: Models.busy ? "Dash reads " + it + " when the download ends: " + Models.detail + "." : Models.problem ? Models.problem.title + " " + Models.problem.fix : "To read " + it + ", Dash needs its one download: " + Models.detail + "." }
        readonly property string it: Docs.waiting.length === 1 ? "it" : "them"
        action: Models.busy ? "" : Models.problem ? "Try again" : Models.paused ? "Carry on" : "Download"
        onActed: Models.start()
        onClosed: Docs.forget_waiting()
    }
    Notice { width: parent.width; problem: Docs.problem; closable: true; onClosed: Docs.dismiss() }
}
