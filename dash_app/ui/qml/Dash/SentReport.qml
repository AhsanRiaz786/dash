import QtQuick

// A real crash report, made on purpose: every fact that would be sent, in the order it is kept.
Pane {
    id: root
    property var rows: []
    height: list.height + 32
    Component.onCompleted: rows = Desk.sample_report()
    Column {
        id: list
        x: 18; y: 16; width: parent.width - 36; spacing: 9
        Txt { width: parent.width; kind: "small"; text: "An example, made on purpose. A report holds these six things and nothing else." }
        Repeater {
            model: root.rows
            Item {
                id: row
                required property var modelData
                width: list.width; height: Math.max(name.height, value.height)
                Txt { id: name; width: 128; kind: "small"; color: Theme.c.faint; text: row.modelData.name }
                Txt { id: value; x: 136; width: parent.width - 136; kind: "mono"; font.pixelSize: 12; color: Theme.c.ink; wrapMode: Text.WrapAnywhere; text: row.modelData.value }
            }
        }
    }
}
