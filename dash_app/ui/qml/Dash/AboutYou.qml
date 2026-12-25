import QtQuick

// A few lines about the person, used when a question is about them.
Frame {
    id: root
    title: "About you"; icon: "user-round"; pad: 16
    component Part: Column {
        id: part
        property string key: ""
        property string title: ""
        property string note: ""
        property string example: ""
        width: parent?.width ?? 0; spacing: 7
        Txt { text: part.title; kind: "strong" }
        Txt { width: parent.width; kind: "small"; text: part.note }
        Item { width: 1; height: 1 }
        Area {
            width: parent.width; name: part.title; placeholder: part.example
            Component.onCompleted: text = Prefs.v[part.key.replace(".", "_")]
            onEdited: save.restart()
            Component.onDestruction: if (text !== Prefs.v[part.key.replace(".", "_")]) Prefs.set(part.key, text)
            Timer { id: save; interval: 500; onTriggered: Prefs.set(part.key, parent.text) }
        }
    }
    Column {
        width: parent.width; spacing: 18
        Part { key: "profile.about"; title: "Who you are"; note: "Your role, your best work and how you like to speak. Sent only with questions about you."; example: "For example: Shop manager for four years. I lead a team of six and moved our orders online." }
        Rectangle { width: parent.width; height: 1; color: Theme.c.line; opacity: 0.75 }
        Part { key: "profile.goal"; title: "What you are preparing for"; note: "A job description, a course or a meeting topic. It is sent with every question, so answers stay on the point."; example: "Paste it here, or write a line or two." }
    }
}
