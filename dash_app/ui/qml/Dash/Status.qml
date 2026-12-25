import QtQuick

// A line of status. While something is going on, a band of light passes over the words.
Txt {
    id: root
    property bool busy: false
    kind: "label"
    wrapMode: Text.NoWrap
    elide: Text.ElideRight
    layer.enabled: busy && Theme.motion && width > 0 && contentWidth > 0
    layer.effect: ShaderEffect {
        property real pass: -1
        property real share: root.width / Math.max(1, root.contentWidth)
        property color bright: root.pal.ink
        fragmentShader: "shaders/shimmer.frag.qsb"
        NumberAnimation on pass { running: root.busy && root.visible; from: -1; to: 2; duration: 2000; loops: Animation.Infinite }
    }
}
