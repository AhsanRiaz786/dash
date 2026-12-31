import QtQuick

// For the `add` of a row: a button that turns up pops into its place.
Transition {
    enabled: Theme.motion
    NumberAnimation { property: "scale"; from: 0.6; to: 1; duration: 380; easing { type: Easing.OutBack; overshoot: 1.6 } }
}
