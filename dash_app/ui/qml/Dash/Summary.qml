import QtQuick

// After a mock interview: every answer with its feedback.
Column {
    id: root
    readonly property var all: Coach.mock_answers
    readonly property int waiting: all.filter(one => one.status === "reading").length
    readonly property int first: all.findIndex(one => one.status === "reading")      // one ball at a time is enough
    readonly property var given: all.filter(one => one.status !== "skipped")
    readonly property int average: given.length ? Math.round(given.reduce((sum, one) => sum + one.seconds, 0) / given.length) : 0
    readonly property int missed: all.length - given.length
    spacing: 12
    transform: Translate { id: lift }
    onVisibleChanged: if (visible && Theme.motion) arrive.restart()
    ParallelAnimation {
        id: arrive
        NumberAnimation { target: root; property: "opacity"; from: 0; to: 1; duration: 260; easing.type: Easing.OutCubic }
        NumberAnimation { target: lift; property: "y"; from: 14; to: 0; duration: 420; easing.type: Easing.OutCubic }
    }
    Rectangle {
        width: parent.width; height: 112; radius: 20
        color: Theme.c.hero; border { width: 1; color: Theme.c.heroLine }
        Slow { id: slow; on: root.waiting > 0 && root.visible; interval: 3000 }
        Beam { on: slow.past; surface: parent.color }
        Puff { id: face; anchors { left: parent.left; leftMargin: 22; verticalCenter: parent.verticalCenter } size: 78; mode: root.waiting || !root.visible ? "thinking" : root.given.length ? "success" : "idle" }
        Push { id: more; pal: Theme.deep; anchors { right: parent.right; rightMargin: 24; verticalCenter: parent.verticalCenter } text: "Another round"; icon: "rotate-ccw"; onClicked: Coach.start_mock(Coach.mock_size) }
        Column {
            anchors { left: face.right; leftMargin: 20; right: more.left; rightMargin: 16; verticalCenter: parent.verticalCenter }
            spacing: 4
            Txt { text: root.waiting ? "Reading your answers" : "Your notes are ready"; kind: "title"; color: Theme.c.heroInk }
            Status { pal: Theme.deep; busy: root.waiting > 0; color: Theme.c.heroSoft; text: root.waiting ? (root.given.length - root.waiting) + " of " + root.given.length + " read" : !root.given.length ? "You skipped every question this time." : root.given.length + (root.given.length === 1 ? " answer, " : " answers, about ") + root.average + (root.average === 1 ? " second" : " seconds") + (root.given.length === 1 ? "" : " each") + (root.missed ? ", " + root.missed + " skipped" : "") }
        }
    }
    Repeater {
        model: root.all.length
        // Every answer is a section of the page, not a card: the one card in it is the sentence to take along.
        Column {
            id: one
            required property int index
            readonly property var entry: root.all[index] ?? ({})
            width: root.width; spacing: 12
            topPadding: index ? 10 : 14
            Rectangle { visible: one.index > 0; width: parent.width; height: 1; color: Theme.c.line }
            Item { visible: one.index > 0; width: 1; height: 6 }
            Txt { width: parent.width; text: one.entry.question ?? ""; kind: "heading"; font.pixelSize: 19 }
            Txt { width: parent.width; text: one.entry.status === "skipped" ? "Skipped" : one.entry.answer ?? ""; color: one.entry.status === "skipped" ? Theme.c.faint : Theme.c.soft; maximumLineCount: 3; elide: Text.ElideRight }
            Doing { visible: one.entry.status === "reading"; busy: visible; doing: root.first === one.index ? "working" : ""; text: "Reading this answer" }
            Verdict { visible: one.entry.status === "done"; width: parent.width; dense: true; found: one.entry; shown: visible }
            Notice { width: parent.width; problem: one.entry.status === "failed" ? one.entry.problem : null; action: "Try again"; onActed: Coach.read_again(one.index) }
        }
    }
}
