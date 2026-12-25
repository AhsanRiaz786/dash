import QtQuick

// Choices side by side, all as tall as the wordiest.
Grid {
    id: root
    readonly property real tallest: { let most = 0; for (const card of children) most = Math.max(most, card.implicitHeight); return most }
    readonly property real share: (width - spacing * (columns - 1)) / columns
    spacing: 12
}
