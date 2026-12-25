import QtQuick

// Says when a wait has become a long one. Nothing should flash up for a short wait.
Timer {
    property bool on: false
    property bool past: false
    interval: 2000
    running: on
    onOnChanged: past = false
    onTriggered: past = on
}
