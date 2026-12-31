import QtQuick

// The one highlight of a list. It glides to the row under the pointer and stretches a little on the way.
Item {
    id: root
    property color tone: Theme.c.ink
    property real radius: 14
    property bool rests: false           // the list has only just opened: be there, do not travel
    readonly property ListView list: ListView.view
    readonly property real goal: list?.currentItem ? list.currentItem.y : 0
    readonly property real tall: list?.currentItem ? list.currentItem.height : 0
    property bool down: true
    onGoalChanged: down = goal >= begins
    property real begins: goal
    property real ends: goal + tall
    y: Math.min(begins, ends); width: list ? list.width : 0; height: Math.max(0, ends - begins)
    Behavior on begins { enabled: Theme.motion && !root.rests; NumberAnimation { duration: root.down ? 300 : 170; easing.type: Easing.OutCubic } }
    Behavior on ends { enabled: Theme.motion && !root.rests; NumberAnimation { duration: root.down ? 170 : 300; easing.type: Easing.OutCubic } }
    // A row chosen with the arrow keys never lies outside the list.
    Connections {
        target: root.list
        function onCurrentIndexChanged() {
            const list = root.list, was = list.contentY
            glide.stop()
            list.positionViewAtIndex(list.currentIndex, ListView.Contain)
            const to = list.contentY
            if (!Theme.motion || root.rests || to === was) return
            list.contentY = was; glide.to = to; glide.restart()
        }
    }
    NumberAnimation { id: glide; target: root.list; property: "contentY"; duration: 180; easing.type: Easing.OutCubic }
    Rectangle { anchors.fill: parent; radius: root.radius; color: root.tone; opacity: 0.075 }
}
