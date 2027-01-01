import QtQuick

// A scrolling page with a slim bar that appears while it is useful.
Flickable {
    id: root
    default property alias inside: column.data
    property real side: 36
    property real lead: 30
    property real most: width > 1120 ? 920 : 760      // every page begins at the same left edge
    property real edge: -1             // where the content begins, when something stands beside it
    property real rightward: 20        // and the room on its other side
    property alias spacing: column.spacing
    property bool crisp: false         // no fades at the edges, for pages with a dark card
    property color ground: Theme.c.bg  // what the edges fade into
    property bool middle: false        // little content stands in the middle
    property Item whole: null          // shown completely or not at all when the page follows something
    property real under: 24            // room that stays below what the page follows
    property Item following: null      // kept in view while it grows, until the person scrolls
    readonly property real end: Math.max(0, contentHeight - height)

    function glideTo(y) { glide.to = Math.max(0, Math.min(end, y)); if (Math.abs(glide.to - contentY) > 1) glide.restart() }
    function reveal(item) { following = item; Qt.callLater(chase) }
    function chase() {
        if (!following || typeof glideTo !== "function") return       // the page may be gone by the time this is called
        // Show the end of it, but never push its beginning off the top.
        const y = following.mapToItem(contentItem, 0, 0).y, from = glide.running ? glide.to : contentY
        const low = y + following.height + under - height
        let to = low > from ? Math.min(low, y - 16) : y - 16 < from ? y - 16 : from
        if (whole) { const top = whole.mapToItem(contentItem, 0, 0).y; if (to > top - 8 && to < top + whole.height) to = y - 16 }
        glideTo(to)
    }
    function meet(item) {
        // The keyboard moved to something that is out of sight.
        let up = item
        while (up && up !== column) up = up.parent
        if (!up || !root.Window.window?.keyboard) return
        const y = item.mapToItem(contentItem, 0, 0).y
        if (y < contentY + 12) glideTo(y - 60); else if (y + item.height > contentY + height - 12) glideTo(y + item.height + 60 - height)
    }
    onContentHeightChanged: if (following) Qt.callLater(chase)
    onEndChanged: if (contentY > end && !moving && !glide.running) contentY = end
    onDraggingChanged: if (dragging) following = null
    Connections { target: root.Window.window; function onActiveFocusItemChanged() { const item = root.Window.window.activeFocusItem; if (item) Qt.callLater(root.meet, item) } }

    clip: true
    contentHeight: column.implicitHeight + lead * 2
    boundsBehavior: Flickable.StopAtBounds
    flickDeceleration: 4000
    Column {
        id: column
        x: root.edge >= 0 ? root.edge : Math.max(root.side, (root.width - width) / 2); y: root.middle ? Math.max(root.lead, (root.height - implicitHeight) * 0.42) : root.lead
        width: root.edge >= 0 ? root.width - root.edge - root.rightward : Math.min(root.width - root.side * 2, root.most)
        spacing: 16
    }
    WheelHandler {
        // A mouse wheel moves the page in one eased step instead of a jump.
        acceptedDevices: PointerDevice.Mouse
        onWheel: event => { root.following = null; root.glideTo((glide.running ? glide.to : root.contentY) - event.angleDelta.y * 1.1) }
    }
    NumberAnimation { id: glide; target: root; property: "contentY"; duration: Theme.ms(420); easing { type: Easing.BezierSpline; bezierCurve: [0.16, 1, 0.3, 1, 1, 1] } }
    Repeater {
        // What runs under an edge fades instead of being cut.
        parent: root
        model: 2
        Item {
            required property int index
            width: root.width - 14; height: 18; y: index ? root.height - height : 0
            opacity: !root.crisp && (index ? root.end - root.contentY : root.contentY) > 2 ? 1 : 0
            visible: opacity > 0
            rotation: index ? 180 : 0
            // Not one rectangle that loses its colours for the glass: after such a change OpenGL draws the glass without letting the page through.
            Rectangle {
                anchors.fill: parent; visible: !Theme.c.glass
                gradient: Gradient { GradientStop { position: 0; color: root.ground } GradientStop { position: 1; color: Qt.alpha(root.ground, 0) } }
            }
            Glass { lens: 0; fade: 1 }
            Behavior on opacity { NumberAnimation { duration: Theme.ms(140) } }
        }
    }
    Rail {
        parent: root
        of: root; gliding: glide.running
        anchors { right: parent.right; rightMargin: 4 }
        y: 4 + (root.height - height - 8) * (root.contentY / Math.max(1, root.end))
        onHeld: root.following = null
    }
}
