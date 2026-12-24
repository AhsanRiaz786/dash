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
    }
}
