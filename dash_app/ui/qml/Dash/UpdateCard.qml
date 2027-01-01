import QtQuick

// A new version is ready. The puff looks over the edge of the card; one press updates, one puts it off.
Item {
    id: root
    width: 372; height: card.height + 56
    property bool here: false
    Component.onCompleted: here = true
    opacity: here ? 1 : 0
    transform: Translate { y: root.here ? 0 : 60; Behavior on y { enabled: Theme.motion; Spring {} } }
    Behavior on opacity { NumberAnimation { duration: Theme.ms(200) } }
    Accessible.role: Accessible.AlertMessage
    Accessible.name: Updates.title
    Puff { x: 16; y: root.here ? 0 : 46; size: 84; mode: Updates.state === "failed" ? "worried" : Updates.busy ? "thinking" : "success"; Behavior on y { enabled: Theme.motion; Spring { lively: true } } }
    Lifted { anchors.fill: card; radius: 26; pal: Theme.deep }
    Item {
        id: card
        y: 56; width: parent.width; height: words.implicitHeight + 44
        Column {
            id: words
            x: 22; y: 22; width: parent.width - 44; spacing: 6
            Txt { width: parent.width; kind: "strong"; font.pixelSize: 18; color: Theme.deep.ink; text: Updates.state === "failed" ? "The update did not arrive" : Updates.busy ? "Updating Dash" : Updates.title }
            Txt { visible: text !== ""; width: parent.width; color: Theme.deep.soft; text: Updates.state === "failed" ? "Dash works as before. Try again when you are online." : Updates.text }
            Txt { visible: Desk.mac || Desk.linux; width: parent.width; kind: "small"; color: Theme.deep.soft; text: Desk.linux ? "Download the new AppImage or .deb from the Dash page." : Updates.able ? "Your Mac may ask for its permissions again." : "Open the download and drag Dash into Applications." }
            Item { width: 1; height: 8 }
            Progress { visible: Updates.busy; width: parent.width; value: Updates.part; unknown: Updates.state === "ready"; ink: Theme.deep.warm; track: Qt.alpha(Theme.deep.ink, 0.16) }
            Row {
                visible: !Updates.busy; spacing: 8
                Push { kind: "warm"; pal: Theme.deep; icon: "download"; text: Updates.state === "failed" ? "Try again" : Updates.able ? "Update now" : "Get the new Dash"; onClicked: Updates.go() }
                Push { kind: "ghost"; pal: Theme.deep; text: "Later"; onClicked: Updates.not_now() }
            }
        }
    }
}
