import QtQuick

// Which model to use: the ones this key can reach, or a name typed by hand.
SettingRow {
    id: root
    property string key: ""
    property string provider: ""
    readonly property string value: Prefs.v[key.replace(/\./g, "_")]
    readonly property var found: Accounts.models[provider] ?? []
    Loader {
        sourceComponent: root.found.length ? choose : write
        Component { id: choose; Pick { width: 262; name: root.title; value: root.value; options: root.found.map(id => ({ id: id, label: id })); onPicked: id => Prefs.set(root.key, id) } }
        Component { id: write; Field { width: 262; mono: true; text: root.value; onEdited: hold.restart(); onAccepted: Prefs.set(root.key, text); Timer { id: hold; interval: parent.text.trim() ? 700 : 2500; onTriggered: { if (parent.text.trim() || root.key.endsWith(".url")) Prefs.set(root.key, parent.text); if (!parent.text.trim()) parent.text = root.value } } } }
    }
}
