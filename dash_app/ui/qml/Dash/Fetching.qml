import QtQuick

// The buttons of the one download: pause it or go on, or drop it.
Row {
    id: root
    property var pal: Theme.c
    property bool strong: false          // its first button is the main one of the page
    property bool small: true
    spacing: 8
    visible: Models.busy || Models.paused
    function drop() {
        Window.window.ask("Stop this download?", "What has arrived so far is deleted. You can start it again later.", "Stop and delete", () => { Models.cancel(); Window.window.say("Download cancelled", "x") }, "x", "Keep it")
    }
    Push { pal: root.pal; small: root.small; kind: root.strong && Models.paused ? "warm" : "plain"; text: Models.busy ? "Pause" : "Carry on"; icon: Models.busy ? "pause" : "download"; onClicked: if (Models.busy) Models.pause(); else Models.start() }
    Push { pal: root.pal; small: root.small; kind: "ghost"; text: "Cancel"; icon: "x"; onClicked: root.drop() }
}
