import QtQuick

// The letters of one line roll over once, each a moment after the one before it.
// It lies over the words, which hide while `playing`, and is empty the rest of the time.
Item {
    id: root
    required property Item of
    property bool lively: false        // rolls when this turns on
    property bool arrive: false        // comes up from below instead, for a line that was not there yet
    property bool playing: false
    property real at: 0                // milliseconds
    readonly property int gap: arrive ? 20 : 12
    readonly property int each: arrive ? 460 : 340
    anchors.fill: of
    clip: true

    onLivelyChanged: if (lively && !playing) play()
    function play() {
        if (!Theme.motion || !of.text || of.lineCount > 1 || of.truncated || of.text.length > 30) return
        at = 0; playing = true; go.restart()
    }
    NumberAnimation { id: go; target: root; property: "at"; from: 0; to: duration; duration: root.each + root.of.text.length * root.gap; onFinished: root.playing = false }
    FontMetrics { id: face; font: root.of.font }
    Loader {
        active: root.playing
        sourceComponent: Repeater {
            model: root.of.text.length
            Item {
                id: one
                required property int index
                readonly property real t: Math.max(0, Math.min(1, (root.at - index * root.gap) / root.each))
                readonly property real part: 1 - Math.pow(1 - t, 3) * (root.arrive ? 1 - 2.2 * t : 1)      // a title goes a touch too far and settles
                x: face.advanceWidth(root.of.text.slice(0, index))
                y: root.of.baselineOffset - below.baselineOffset + (root.arrive ? (1 - part) * root.height : -part * root.height)
                Text { visible: !root.arrive; text: below.text; font: root.of.font; color: root.of.color; renderType: root.of.renderType }
                Text { id: below; y: root.arrive ? 0 : root.height; text: root.of.text[one.index] ?? ""; font: root.of.font; color: root.of.color; renderType: root.of.renderType; rotation: root.arrive ? (1 - one.part) * 14 : 0; transformOrigin: Item.BottomLeft }
            }
        }
    }
}
