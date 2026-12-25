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
        Txt { width: parent.width; kind: "small"; text: "Your role, your strongest projects and how you like to speak. Used for questions about you, never for technical ones." }
        Area { width: parent.width; name: "About you"; placeholder: "For example: Full-stack developer, four years with React and Node. Built a booking service used by 40 teams."; Component.onCompleted: text = Prefs.v.profile_about; onEdited: save.restart(); Timer { id: save; interval: 500; onTriggered: Prefs.set("profile.about", parent.text) } Component.onDestruction: if (text !== Prefs.v.profile_about) Prefs.set("profile.about", text) }
        Item { width: 1; height: 2 }
        Txt { text: "What you are preparing for"; kind: "strong" }
        Txt { width: parent.width; kind: "small"; text: "A job description, a course or a meeting topic. It keeps every answer and all feedback on the point." }
        Area { width: parent.width; name: "What you are preparing for"; placeholder: "Paste it here, or write a line or two."; Component.onCompleted: text = Prefs.v.profile_goal; onEdited: keep.restart(); Timer { id: keep; interval: 500; onTriggered: Prefs.set("profile.goal", parent.text) } Component.onDestruction: if (text !== Prefs.v.profile_goal) Prefs.set("profile.goal", text) }
    }
}
