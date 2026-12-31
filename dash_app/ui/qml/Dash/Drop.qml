import QtQuick
import QtQuick.Templates as T
import QtQuick.Window

// How every menu opens: it springs out of its button, the rows arrive a beat later, and it folds back into the button.
T.Popup {
    id: root
    property real radius: 22
    property var pal: Theme.c
    margins: 10; padding: 8
    focus: true
    closePolicy: T.Popup.CloseOnEscape | T.Popup.CloseOnPressOutsideParent

    // How far the rows are, in milliseconds. A row asks for its own part with part(index), from 0 to 1 and a little past it.
    property real beat: 900
    property bool up: false              // open, and not on its way out: what its button shows
    onAboutToHide: up = false
    property bool upward: false          // it stands above its button
    function part(index) {
        const t = Math.max(0, Math.min(1, (beat - 50 - Math.min(index, 9) * 34) / 330)) - 1
        return 1 + 2.1 * t * t * t + 1.1 * t * t
    }
    function drift(index) { return (1 - part(index)) * (upward ? -14 : 14) }

    onAboutToShow: {
        up = true
        upward = [T.Popup.BottomLeft, T.Popup.BottomRight, T.Popup.Bottom].includes(transformOrigin)
        if (Theme.motion) rows.restart()
    }
    NumberAnimation { id: rows; target: root; property: "beat"; from: 0; to: 900; duration: 900 }
    enter: Transition {
        NumberAnimation { property: "opacity"; from: 0; to: 1; duration: Theme.ms(130) }
        NumberAnimation { property: "scale"; from: 0.82; to: 1; duration: Theme.ms(400); easing { type: Easing.OutBack; overshoot: 1.35 } }
    }
    exit: Transition {
        NumberAnimation { property: "opacity"; to: 0; duration: Theme.ms(170); easing.type: Easing.InOutQuad }
        NumberAnimation { property: "scale"; to: 0.86; duration: Theme.ms(180); easing.type: Easing.InOutQuad }
    }
    background: Lifted { radius: root.radius; pal: root.pal }
    // Asks for its window only while it is open, and keeps no hold on it: a page can be taken away at any time.
    readonly property bool front: !visible || (parent?.Window.window?.active ?? true)
    onFrontChanged: if (!front) close()
}
