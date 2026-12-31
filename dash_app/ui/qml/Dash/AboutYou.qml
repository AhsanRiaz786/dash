import QtQuick

// A few lines about the person, used when a question is about them.
Frame {
    id: root
    title: "About you"; icon: "user-round"; pad: 16
    function long_(text) { return text.trim().length > Prefs.room.text ? "Dash uses the first " + Prefs.room.text.toLocaleString(Qt.locale("en_US"), "f", 0) + " characters." : "" }
    Column {
        width: parent.width; spacing: 18
        Kept { line: true; key: "notes.name"; title: "Your name"; note: "What others call you. Dash then knows which tasks are yours."; example: "For example: Sam, Samira" }
        Rectangle { width: parent.width; height: 1; color: Theme.c.line; opacity: 0.75 }
        Column {
            width: parent.width; spacing: 10
            Txt { text: "What you use Dash for"; kind: "strong" }
            Uses { width: parent.width }
        }
        Rectangle { width: parent.width; height: 1; color: Theme.c.line; opacity: 0.75 }
        Kept { id: who; key: "profile.about"; title: "Who you are"; note: "Sent only with questions about you."; over: root.long_(value); example: "For example: Shop manager for four years. I lead a team of six and moved our orders online." }
        Rectangle { width: parent.width; height: 1; color: Theme.c.line; opacity: 0.75 }
        Kept { id: goal; key: "profile.goal"; title: "What you are preparing for"; note: "Sent with every question until you clear it."; clear: "Done with this"; over: root.long_(value); example: "Paste a job description, or write a line or two." }
    }
}
