import QtQuick
import Dash

// Drag over the part of the screen to ask about.
Window {
    id: root
    transientParent: null                                // it opens although the main window never did
    property point from
    property point to
    property bool drawn: false
    readonly property rect box: Qt.rect(Math.min(from.x, to.x), Math.min(from.y, to.y), Math.abs(to.x - from.x), Math.abs(to.y - from.y))
    property int number: 0
    function show(place) {
        x = place.x; y = place.y; width = place.width; height = place.height
        drawn = false; number++; visible = true; raise(); requestActivate()
        stage.forceActiveFocus()
    }
    function finish() {
        visible = false
        if (drawn && box.width > 7 && box.height > 7) Desk.area(box.x / width, box.y / height, box.width / width, box.height / height)
    }
    flags: Qt.Tool | Qt.FramelessWindowHint | Qt.WindowStaysOnTopHint
    color: "black"
    title: "Choose an area"
    Item {
        id: stage
        anchors.fill: parent
        focus: true
        Keys.onEscapePressed: root.visible = false
        Accessible.role: Accessible.Client
        Accessible.name: "Drag over the part of the screen to ask about. Escape cancels."
        Image { anchors.fill: parent; source: root.visible ? "image://shot/" + root.number : ""; cache: false }
        Rectangle { color: "#730D0A09"; x: 0; y: 0; width: parent.width; height: root.drawn ? root.box.y : parent.height }
        Rectangle { visible: root.drawn; color: "#730D0A09"; y: root.box.y + root.box.height; width: parent.width; height: parent.height - y }
        Rectangle { visible: root.drawn; color: "#730D0A09"; y: root.box.y; width: root.box.x; height: root.box.height }
        Rectangle { visible: root.drawn; color: "#730D0A09"; x: root.box.x + root.box.width; y: root.box.y; width: parent.width - x; height: root.box.height }
        Rectangle { visible: root.drawn; x: root.box.x - 1; y: root.box.y - 1; width: root.box.width + 2; height: root.box.height + 2; color: "transparent"; border { width: 2; color: "#FF6A2B" } radius: 3 }
        MouseArea {
            anchors.fill: parent
            acceptedButtons: Qt.LeftButton | Qt.RightButton
            cursorShape: Qt.CrossCursor
            onPressed: event => { if (event.button === Qt.RightButton) { root.visible = false; return } root.from = root.to = Qt.point(event.x, event.y); root.drawn = true }
            onPositionChanged: event => root.to = Qt.point(event.x, event.y)
            onReleased: if (root.visible) root.finish()
        }
        Lifted {
            anchors { horizontalCenter: parent.horizontalCenter; bottom: parent.bottom; bottomMargin: 56 }
            width: tip.implicitWidth + 40; height: 46; radius: 23; pal: Theme.night
            opacity: root.drawn ? 0 : 1
            Behavior on opacity { NumberAnimation { duration: Theme.ms(150) } }
            Row {
                id: tip
                anchors.centerIn: parent
                spacing: 10
                Icon { name: "crop"; size: 17; color: Theme.c.warm; anchors.verticalCenter: parent.verticalCenter }
                Txt { text: "Drag over what you want to ask about"; kind: "strong"; color: "#F5F0EC"; wrapMode: Text.NoWrap; anchors.verticalCenter: parent.verticalCenter }
                Txt { text: "Esc to cancel"; kind: "small"; color: "#9C9089"; wrapMode: Text.NoWrap; anchors.verticalCenter: parent.verticalCenter }
            }
        }
    }
}
