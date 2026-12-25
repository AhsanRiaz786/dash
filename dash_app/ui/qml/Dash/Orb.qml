import QtQuick
import "orbs/orbs.mjs" as Orbs

// A ball of dots that names the work: searching, solving, connecting, composing, weaving, working, breathing or listening.
// It is drawn for 20 units beside a label and for 64 on its own.
Canvas {
    id: root
    property string doing: "breathing"
    property bool on: true
    property real side: 20
    property color ink: Theme.c.ink
    property real late: 0
    readonly property bool dark: ink.hslLightness > 0.5
    readonly property var tint: ({ r: Math.round(ink.r * 255), g: Math.round(ink.g * 255), b: Math.round(ink.b * 255) })
    width: side; height: side
    Accessible.ignored: true
    onPaint: {
        const pen = getContext("2d")
        pen.reset()
        // With motion off, one clear picture of the same ball.
        Orbs.paint(pen, doing, side, Theme.motion ? Date.now() % 1e7 / 1000 : 0, dark, tint)
    }
    onDoingChanged: requestPaint()
    onInkChanged: requestPaint()
    onVisibleChanged: if (visible) requestPaint()
    FrameAnimation {
        running: root.visible && root.on && Theme.motion && root.Window.visibility !== Window.Minimized
        onTriggered: { root.late += frameTime; if (root.late > 1 / 62) { root.late = 0; root.requestPaint() } }
    }
}
