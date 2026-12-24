import QtQuick

Rectangle {
    property alias text: words.text
    property string tone: "brand"     // brand, warm, bad, quiet
    readonly property var pair: ({ brand: [Theme.c.tint, Theme.c.dark ? Theme.c.brand : "#0A4B51"], warm: [Theme.c.warmTint, Theme.c.warmInk],
                                   bad: [Theme.c.badTint, Theme.c.bad], quiet: [Theme.c.sunk, Theme.c.soft] })[tone]
    implicitWidth: words.implicitWidth + 14
    implicitHeight: 20
    radius: 7
    color: pair[0]
    Txt { id: words; anchors.centerIn: parent; kind: "label"; font.pixelSize: 12; color: parent.pair[1]; wrapMode: Text.NoWrap }
}
