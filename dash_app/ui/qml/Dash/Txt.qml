import QtQuick

// All text. `kind` picks the size and face.
Text {
    property string kind: "body"
    property var pal: Theme.c
    readonly property var kinds: ({
        display: [34, Font.DemiBold, 1.08], title: [25, Font.DemiBold, 1.14], heading: [16, Font.DemiBold, 1.25],
        body: [14, Font.Normal, 1.45], strong: [14, Font.DemiBold, 1.35], small: [13, Font.Normal, 1.4],
        label: [13, Font.Medium, 1.25], mono: [12, Font.Normal, 1.5]
    })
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
    // Small text gets a little air between its letters and words.
    font.letterSpacing: headline ? -0.4 : kind !== "mono" && kinds[kind][0] <= 14 ? 0.15 : 0
    lineHeight: wrapMode === Text.NoWrap ? 1 : kinds[kind][2]
    // Extra line height goes above and below, so text sits in the middle of its box.
    topPadding: Math.round((lineHeight - 1) * font.pixelSize * 0.45)
    bottomPadding: -topPadding
    wrapMode: Text.WordWrap
    textFormat: Text.PlainText
    renderType: Text.QtRendering
}
