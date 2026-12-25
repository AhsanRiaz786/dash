import QtQuick

// A few lines about the person, used when a question is about them.
Panel {
    id: root
    Column {
        width: parent.width; spacing: 10
        Row {
            spacing: 9
            Chip { name: "user-round"; width: 22; height: 22; radius: 7 }
            Txt { text: "About you"; kind: "heading"; anchors.verticalCenter: parent.verticalCenter }
        }
        Txt { width: parent.width; kind: "small"; text: "Your role, your best work and how you like to speak. Sent only with questions about you." }
        Area { width: parent.width; name: "About you"; placeholder: "For example: Shop manager for four years. I lead a team of six and moved our orders online."; Component.onCompleted: text = Prefs.v.profile_about; onEdited: save.restart(); Timer { id: save; interval: 500; onTriggered: Prefs.set("profile.about", parent.text) } Component.onDestruction: if (text !== Prefs.v.profile_about) Prefs.set("profile.about", text) }
        Item { width: 1; height: 2 }
        Txt { text: "What you are preparing for"; kind: "strong" }
        Txt { width: parent.width; kind: "small"; text: "A job description, a course or a meeting topic. It is sent with every question, so answers stay on the point." }
        Area { width: parent.width; name: "What you are preparing for"; placeholder: "Paste it here, or write a line or two."; Component.onCompleted: text = Prefs.v.profile_goal; onEdited: keep.restart(); Timer { id: keep; interval: 500; onTriggered: Prefs.set("profile.goal", parent.text) } Component.onDestruction: if (text !== Prefs.v.profile_goal) Prefs.set("profile.goal", text) }
    }
}
