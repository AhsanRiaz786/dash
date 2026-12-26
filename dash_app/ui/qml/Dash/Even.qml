import QtQuick

// Words that fill their lines evenly, so no last word is left alone in a line.
Txt {
    id: root
    readonly property real run: whole.advanceWidth
    rightPadding: run > width && width > 0 ? Math.max(0, width - run / Math.ceil(run / width) - font.pixelSize * 3.4) : 0
    TextMetrics { id: whole; font: root.font; text: root.text }
}
