import QtQuick

// All text. `kind` picks the size and face.
Text {
    property string kind: "body"
    property var pal: Theme.c
    // Size, weight, from line to line and from letter to letter. The smaller the text, the more air it gets.
    readonly property var kinds: ({
        display: [35, Font.Medium, 1.2, 0], title: [26, Font.Medium, 1.22, 0.005], heading: [16, Font.DemiBold, 1.45, 0.015],
        body: [14, Font.Normal, 1.45, 0.02], strong: [14, Font.DemiBold, 1.43, 0.03], small: [13, Font.Normal, 1.42, 0.035],
        label: [13, Font.Medium, 1.35, 0.035], mono: [12, Font.Normal, 1.5, 0]
    })
    readonly property bool oneLine: wrapMode === Text.NoWrap
    readonly property bool headline: kind === "display" || kind === "title"
    // Screen readers read it, unless the control it stands in says it already.
    readonly property bool said: { for (let item = parent; item; item = item.parent) if (item.activeFocusOnTab) return true; return false }
    Accessible.role: headline || kind === "heading" ? Accessible.Heading : Accessible.StaticText
    Accessible.name: text
    Accessible.ignored: said || text === ""

    color: kind === "small" ? pal.faint : pal.ink
    font.family: headline ? Theme.display : kind === "mono" ? Theme.mono : Theme.text
    font.pixelSize: kinds[kind][0]
    font.weight: kinds[kind][1]
    font.letterSpacing: kinds[kind][0] * (kind === "body" && oneLine ? 0.03 : kinds[kind][3])
    lineHeight: oneLine ? 1 : kinds[kind][2] / Theme.natural
    // Extra line height goes above and below, so text sits in the middle of its box.
    topPadding: Math.round((lineHeight - 1) * font.pixelSize * 0.45)
    bottomPadding: -topPadding
    wrapMode: Text.WordWrap
    textFormat: Text.PlainText
    renderType: Text.QtRendering
}
