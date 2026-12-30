import QtQuick

// Words whose letters roll over when something wakes them, or come up when they arrive.
Item {
    id: root
    property alias text: words.text
    property alias kind: words.kind
    property alias color: words.color
    property alias font: words.font
    property alias lively: roll.lively
    property bool arrive: false
    implicitWidth: words.implicitWidth; implicitHeight: words.implicitHeight
    Txt { id: words; wrapMode: Text.NoWrap; opacity: roll.playing ? 0 : 1; Accessible.ignored: said || text === "" || root.Accessible.ignored }
    Roll { id: roll; of: words; arrive: root.arrive }
    Component.onCompleted: if (arrive) roll.play()
}
