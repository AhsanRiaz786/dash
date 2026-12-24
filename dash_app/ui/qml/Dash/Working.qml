import QtQuick

// Three short dashes that take turns. The only thing that loops, and only while Dash works.
Row {
    id: root
    property color color: Theme.c.brand
    property real unit: 3
    spacing: unit
    Repeater {
        model: 3
        Rectangle {
            id: bar
            required property int index
            width: root.unit; height: root.unit * 4; radius: root.unit / 2
            color: root.color
            transform: Scale { id: stretch; origin.y: bar.height / 2; yScale: 0.5 }
            SequentialAnimation {
                running: root.visible && Theme.motion
                loops: Animation.Infinite
                PauseAnimation { duration: bar.index * 110 }
                NumberAnimation { target: stretch; property: "yScale"; to: 1; duration: 210; easing.type: Easing.OutCubic }
                NumberAnimation { target: stretch; property: "yScale"; to: 0.35; duration: 330; easing.type: Easing.InOutCubic }
                PauseAnimation { duration: 330 - bar.index * 110 }
            }
        }
    }
}
