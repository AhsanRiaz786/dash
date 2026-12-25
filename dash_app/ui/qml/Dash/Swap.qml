import QtQuick

// Turns pages like sheets. The next one slides out from behind a thin edge while the last one
// moves a little aside, so there is never an empty moment and never one text over another.
Item {
    id: root
    // What to show, and where it stands among the others: { page: url or Component, at: number }.
    property var show: null
    property bool active: true
    property bool across: false       // sheets come from the side instead of from above and below
    property var known: ({})          // pages that were opened before arrive at once
    property Item first: null
    clip: true

    onShowChanged: turn()
    onActiveChanged: turn()
    Component.onCompleted: turn()

    function turn() {
        if (!active || !show) { for (const one of sheets.children) one.destroy(); first = null; return }
        if (first?.page === show.page || first && String(first.page) === String(show.page)) { first.at = show.at; return }
        const before = first, side = !before || show.at >= before.at ? 1 : -1
        for (const one of sheets.children) if (one.part === 1) one.side = side      // one that is still opening goes on the same way
        Theme.calm = known[show.page] === true
        first = sheet.createObject(sheets, { page: show.page, at: show.at, side: side, part: before && Theme.motion ? 0 : 1 })
        Theme.calm = false
        known[show.page] = true
        if (before && Theme.motion) first.arrive(); else tidy()
    }
    function tidy() { for (const one of sheets.children) if (one !== first) one.destroy() }

    Item { id: sheets; anchors.fill: parent }
    Component {
        id: sheet
        Item {
            id: one
            property var page
            property int at: 0
            property int side: 1
            property real part: 1             // how much of it can be seen
            readonly property bool front: root.first === one
            readonly property bool wide: root.across
            readonly property real hidden: 1 - part
            clip: part < 1
            width: root.width * (wide ? part : 1); height: root.height * (wide ? 1 : part)
            x: wide && side > 0 ? root.width - width : 0; y: !wide && side > 0 ? root.height - height : 0
            function arrive() { open.start() }
            NumberAnimation { id: open; target: one; property: "part"; from: 0; to: 1; duration: 440; easing { type: Easing.BezierSpline; bezierCurve: [0.3, 0.9, 0.25, 1, 1, 1] } onFinished: if (one.front) root.tidy() }
            Rectangle { anchors.fill: parent; color: Theme.c.bg; visible: one.part < 1 || sheets.children.length > 1 }
            Loader {
                width: root.width; height: root.height
                // The front page follows its edge a little. The one behind makes room for it.
                readonly property real drift: one.front ? one.side * 46 * one.hidden : -one.side * 30 * (1 - (root.first?.hidden ?? 0))
                x: -one.x + (one.wide ? drift : 0); y: -one.y + (one.wide ? 0 : drift)
                opacity: one.front ? 1 : Math.max(0, 1 - 1.9 * (1 - (root.first?.hidden ?? 0)))
                Component.onCompleted: if (one.page instanceof Component) sourceComponent = one.page; else source = one.page
            }
            MouseArea { anchors.fill: parent; visible: !one.front; hoverEnabled: true }
            Rectangle {
                // The edge that turns the page.
                visible: one.front && one.part < 1
                width: one.wide ? 1 : parent.width; height: one.wide ? parent.height : 1
                x: one.wide && one.side < 0 ? parent.width - 1 : 0; y: !one.wide && one.side < 0 ? parent.height - 1 : 0
                color: Theme.c.line; opacity: Math.min(1, one.hidden * 1.6)
            }
        }
    }
}
