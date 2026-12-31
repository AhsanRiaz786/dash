import QtQuick

// Changes pages. The last one drops back at once, and the next one flows in as a whole from the side
// it lies on, its middle ahead of its edges. Never one text over another, never an empty page.
Item {
    id: root
    // What to show, and where it stands among the others: { page: url or Component, at: number }.
    property var show: null
    property bool active: true
    property bool across: false       // pages come from the side instead of from above and below
    property var known: ({})          // pages that were opened before arrive at once
    property Item first: null
    // Pages that say `stays` are built once and wait out of sight, so the next press shows them at once.
    // A page may have `arrived()`, called each time it is shown, and `parted()`, when another one takes over.
    property var stock: ({})
    property int turns: 0
    clip: true

    onShowChanged: turn()
    onActiveChanged: turn()
    Component.onCompleted: turn()

    function sheetsNow() { return Array.from(sheets.children).filter(one => one.leave) }      // the bend of a page lies beside it
    function turn() {
        if (!active || !show) { if (first) first.farewell(); for (const one of sheetsNow()) one.destroy(); stock = {}; first = null; return }
        if (first?.page === show.page || first && String(first.page) === String(show.page)) { first.at = show.at; return }
        const before = first, side = !before || show.at >= before.at ? 1 : -1, moves = !!before && Theme.motion && root.visible
        const kept = stock[show.page]
        if (before) before.farewell()
        if (kept) {
            kept.at = show.at; kept.side = side; kept.part = moves ? 0 : 1; kept.shift = moves ? 1 : 0; kept.early = false
            first = kept
        } else {
            Theme.calm = known[show.page] === true
            first = sheet.createObject(sheets, { page: show.page, at: show.at, side: side, part: moves ? 0 : 1, shift: moves ? 1 : 0 })
            Theme.calm = false
            if (first.stays) stock[show.page] = first
        }
        known[show.page] = true
        first.z = ++turns
        first.visible = true
        for (const one of sheetsNow()) if (one !== first && one.visible) { if (moves) one.leave(); else one.away() }
        first.welcome()
        if (moves) first.arrive()
    }
    /** Builds a page ahead of time, a little in every quiet moment. */
    function prepare(page, at) {
        if (!active || stock[page] || first && String(first.page) === String(page)) return
        stock[page] = sheet.createObject(sheets, { page: page, at: at, part: 1, early: true, visible: false })
    }

    Item { id: sheets; anchors.fill: parent }
    Component {
        id: sheet
        Item {
            id: one
            property var page
            property int at: 0
            property int side: 1
            property real part: 1             // how much of it can be seen
            property real shift: 0            // how far it still has to come
            readonly property bool front: root.first === one
            property bool early: false        // not asked for yet
            readonly property bool stays: hold.item?.stays === true
            function welcome() { if (hold.item?.arrived) hold.item.arrived() }
            function farewell() { if (hold.item?.parted) hold.item.parted() }
            function away() { if (root.stock[page] === one) { visible = false; part = 1; shift = 0 } else destroy() }
            // What glass on the page has to know: it is a picture now, and where that begins.
            readonly property bool apart: layer.enabled
            property point place
            onApartChanged: if (apart) place = mapToItem(null, 0, 0)
            width: root.width; height: root.height
            opacity: part
            // While it moves it is one picture, so it can fade and bend.
            layer.enabled: part > 0 && part < 1 || shift > 0.002
            layer.effect: ShaderEffect {
                property real bend: one.shift * (root.across ? 0.075 : 0.11) * one.side
                property real across: root.across ? 1 : 0
                fragmentShader: Qt.resolvedUrl("shaders/flow.frag.qsb")
            }
            function arrive() { go.stop(); come.restart() }
            function leave() { come.stop(); go.start() }
            ParallelAnimation {
                id: come
                SequentialAnimation { PauseAnimation { duration: 50 } NumberAnimation { target: one; property: "part"; to: 1; duration: 200; easing.type: Easing.OutCubic } }
                NumberAnimation { target: one; property: "shift"; to: 0; duration: 520; easing { type: Easing.BezierSpline; bezierCurve: [0.16, 1, 0.3, 1, 1, 1] } }
            }
            SequentialAnimation { id: go; NumberAnimation { target: one; property: "part"; to: 0; duration: 70 } ScriptAction { script: one.away() } }
            Loader {
                id: hold
                asynchronous: one.early
                // Out of sight it keeps its size, so that a window that changes moves only what is seen.
                Binding { target: hold; property: "width"; value: root.width; when: one.visible; restoreMode: Binding.RestoreNone }
                Binding { target: hold; property: "height"; value: root.height; when: one.visible; restoreMode: Binding.RestoreNone }
                x: root.across ? one.side * 90 * one.shift : 0; y: root.across ? 0 : one.side * 72 * one.shift
                Component.onCompleted: { width = root.width; height = root.height; if (one.page instanceof Component) sourceComponent = one.page; else source = one.page }
            }
            MouseArea { anchors.fill: parent; visible: !one.front; hoverEnabled: true }
        }
    }
}
