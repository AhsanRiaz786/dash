import QtQuick

// One thing the person tells Dash. It saves itself, and follows when it is changed somewhere else.
Column {
    id: root
    property string key: ""
    property string title: ""
    property string note: ""
    property string example: ""
    property string over: ""           // said when there is more than Dash can use
    property string clear: "Clear"
    property bool line: false          // one line instead of several
    property int least: 92
    readonly property string value: line ? short_.text : long_.text
    readonly property Item input: line ? short_.input : long_.input
    readonly property string stored: Prefs.v[key.replace(".", "_")] ?? ""
    property bool saving: false
    width: parent?.width ?? 0; spacing: 7
    function fill(words) { save.stop(); if (line) short_.text = words; else long_.text = words }
    function keep() { save.stop(); saving = true; Prefs.set(key, value); saving = false }
    function empty() {
        const what = key, was = value
        fill(""); keep()
        Window.window.say("Cleared", "check", "Undo", () => Prefs.set(what, was), "profile")
    }
    Component.onCompleted: fill(stored)
    onStoredChanged: if (!saving && stored !== value.trim()) fill(stored)
    Component.onDestruction: if (save.running) keep()
    Timer { id: save; interval: 500; onTriggered: root.keep() }
    Item {
        width: parent.width; height: 24
        Txt { text: root.title; kind: "strong"; anchors.verticalCenter: parent.verticalCenter }
        IconPush { visible: root.value !== ""; anchors { right: parent.right; verticalCenter: parent.verticalCenter } size: 30; iconSize: 14; icon: "x"; hint: root.clear; onClicked: root.empty() }
    }
    Txt { visible: root.note !== ""; width: parent.width; kind: "small"; text: root.note }
    Item { width: 1; height: 1 }
    Field { id: short_; visible: root.line; width: parent.width; name: root.title; placeholder: root.example; onEdited: save.restart() }
    Area { id: long_; visible: !root.line; width: parent.width; least: root.least; name: root.title; placeholder: root.example; onEdited: save.restart() }
    Txt { visible: root.over !== ""; width: parent.width; kind: "small"; color: Theme.c.bad; text: root.over }
}
