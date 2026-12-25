import QtQuick

// A titled card of settings.
Frame {
    id: root
    default property alias rows: list.data
    Column { id: list; x: 16; y: 3; width: parent.width - 32; height: implicitHeight; bottomPadding: 3 }
}
