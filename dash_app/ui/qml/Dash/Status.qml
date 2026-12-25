import QtQuick

// A line of status. While something is going on, a soft light passes over it.
Txt {
    id: root
    property bool busy: false
    kind: "label"
    wrapMode: Text.NoWrap
    elide: Text.ElideRight
    layer.enabled: busy && Theme.motion && width > 0
    layer.effect: ShaderEffect {
        property real pass: -0.4
        property color bright: root.pal.ink
        fragmentShader: "shaders/shimmer.frag.qsb"
        NumberAnimation on pass { running: root.busy && root.visible; from: -0.4; to: 1.5; duration: 1900; loops: Animation.Infinite }
    }
}
