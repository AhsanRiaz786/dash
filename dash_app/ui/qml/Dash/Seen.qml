import QtQuick

// Lets a card come up when the page is scrolled to it for the first time. What is in view at once stays as it is.
Item {
    id: root
    property real part: 1             // 0 is still below, 1 is in its place
    property Item page: null
    visible: false
    Accessible.ignored: true
    Component.onCompleted: if (Theme.motion) Qt.callLater(look)
    function look() {
        let up = root.parent
        while (up && !(up.contentY !== undefined && up.lead !== undefined)) up = up.parent
        if (up && up.height > 0 && below(up, 0)) { part = 0; page = up }
    }
    function below(up, edge) { return root.parent.mapToItem(up.contentItem, 0, 0).y > up.contentY + up.height - edge }
    Connections {
        target: root.page
        function onContentYChanged() { if (root.page && !root.below(root.page, 28)) { root.page = null; come.start() } }
        function onHeightChanged() { onContentYChanged() }
    }
    NumberAnimation { id: come; target: root; property: "part"; to: 1; duration: Theme.ms(620); easing { type: Easing.OutBack; overshoot: 0.9 } }
}
