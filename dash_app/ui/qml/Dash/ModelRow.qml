import QtQuick

// Which model to use: the ones this key can reach, or a name typed by hand.
SettingRow {
    id: root
    property string key: ""
    property string provider: ""
    readonly property string value: Prefs.v[key.replace(/\./g, "_")]
    // A server address that names no server, or two, is not taken.
    function take(words) { if (!Prefs.set(root.key, words)) Window.window.say("That names no server, so nothing was changed", "triangle-alert") }
    readonly property var found: Accounts.models[provider] ?? []
    Loader {
        sourceComponent: root.found.length ? choose : write
        Component { id: choose; Pick { width: 262; name: root.title; value: root.value; options: root.found.map(id => ({ id: id, label: id })); onPicked: id => root.take( id) } }
        Component { id: write; Field { width: 262; mono: true; text: root.value; onEdited: hold.restart(); onAccepted: root.take( text); Timer { id: hold; interval: parent.text.trim() ? 700 : 2500; onTriggered: { if (parent.text.trim() || root.key.endsWith(".url")) root.take( parent.text); if (!parent.text.trim()) parent.text = root.value } } } }
    }
}
