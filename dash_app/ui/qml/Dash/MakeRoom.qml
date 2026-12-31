import QtQuick

// For the `move` of a row: the others glide aside instead of jumping. One that was still popping up goes on growing.
Transition {
    enabled: Theme.motion
    NumberAnimation { properties: "x,y"; duration: 320; easing.type: Easing.OutCubic }
    NumberAnimation { property: "scale"; to: 1; duration: 240; easing.type: Easing.OutCubic }
}
