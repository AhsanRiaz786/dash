import QtQuick

// Shows one page at a time. The next one settles in while the last one leaves.
Item {
    id: root
    property url source
    property bool active: true
    property bool flip: false
    property var known: ({})          // pages that were opened before arrive at once
    readonly property Loader now: flip ? two : one
    readonly property Loader old: flip ? one : two

    onSourceChanged: if (active) turn()
    onActiveChanged: if (active) turn(); else { one.source = ""; two.source = "" }
    Component.onCompleted: if (active && !now.item) turn()

    function turn() {
        change.stop()
        if (now.source == source && now.item) return
        const first = !now.item
        if (!first) flip = !flip
        Theme.calm = known[source] === true
        now.source = source
        Theme.calm = false
        known[source] = true
        if (first || !Theme.motion) { now.opacity = 1; now.y = 0; if (!first) old.source = "" }
        else change.start()
    }
    Loader { id: one; width: parent.width; height: parent.height; enabled: root.now === one }
    Loader { id: two; width: parent.width; height: parent.height; enabled: root.now === two }
    SequentialAnimation {
        id: change
        onStarted: { root.now.y = 8; root.now.opacity = 0 }
        ParallelAnimation {
            // The old page is gone before the new one shows, so two pages are never read through each other.
            NumberAnimation { target: root.old; property: "opacity"; from: 1; to: 0; duration: 70; easing.type: Easing.OutQuad }
            SequentialAnimation {
                PauseAnimation { duration: 60 }
                ParallelAnimation {
                    NumberAnimation { target: root.now; property: "opacity"; from: 0; to: 1; duration: 150; easing.type: Easing.OutQuad }
                    NumberAnimation { target: root.now; property: "y"; from: 8; to: 0; duration: 260; easing.type: Easing.OutCubic }
                }
            }
        }
        ScriptAction { script: root.old.source = "" }
    }
}
