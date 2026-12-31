import QtQuick
import QtQuick.Templates as T
import QtQuick.Window

// How every menu opens: it grows out of its button with a little spring, and it is gone at once.
T.Popup {
    id: root
    property real radius: 22
    margins: 10; padding: 8
    focus: true
    closePolicy: T.Popup.CloseOnEscape | T.Popup.CloseOnPressOutsideParent
    enter: Transition {
        NumberAnimation { property: "opacity"; from: 0; to: 1; duration: Theme.ms(150) }
        NumberAnimation { property: "scale"; from: 0.8; to: 1; duration: Theme.ms(350); easing { type: Easing.BezierSpline; bezierCurve: [0.27, 1.06, 0.18, 1, 1, 1] } }
    }
    exit: Transition {
        NumberAnimation { property: "opacity"; to: 0; duration: Theme.ms(100) }
        NumberAnimation { property: "scale"; to: 0.94; duration: Theme.ms(100) }
    }
    background: Lifted { radius: root.radius }
    // Asks for its window only while it is open, and keeps no hold on it: a page can be taken away at any time.
    readonly property bool front: !visible || (parent?.Window.window?.active ?? true)
    onFrontChanged: if (!front) close()
}
