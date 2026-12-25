import QtQuick
import Dash
import "pages"

Window {
    id: root
    property alias overlay: overlay
    property string page: "session"
    property string section: "general"
    property bool quitting: false
    property bool welcome: !Prefs.v.app_welcomed
    // The keyboard is in use, so show where it is.
    property bool keyboard: false
    property real lastPress: 0

    function open(name) {
        if (name === "settings" || !name.includes(".")) page = name
        else { section = name.split(".")[1]; page = name.split(".")[0] }
    }
    property alias answers: overlay
    property real inset: 0               // the panel beside the page, so messages sit in the middle of the page
    function say(text, icon, action, then) { toasts.say(text, icon, action, then) }
    function hush() { toasts.clear() }
    function ask(title, note, action, then, icon) { confirm.ask(title, note, action, then, icon) }

    width: 1060
    height: 740
    minimumWidth: 780
    minimumHeight: 580
    visible: false
    title: "Dash"
    color: Theme.c.bg
    Behavior on color { ColorAnimation { duration: Theme.ms(240) } }

    onActiveFocusItemChanged: if (Date.now() - lastPress > 180) keyboard = true
    onClosing: close => {
        if (quitting) return
        // Closing the welcome means "not now", so nothing keeps running behind it.
        if (Prefs.v.app_keep_running && !welcome) Desk.notice("Dash keeps running " + Desk.tray_place + ".", "power")
        else Qt.callLater(Qt.quit)
    }

    Item {
        anchors.fill: parent
        z: 1000
        PointHandler {
            acceptedButtons: Qt.AllButtons
            onActiveChanged: if (active) { root.lastPress = Date.now(); root.keyboard = false }
        }
    }

    Loader { anchors.fill: parent; active: root.welcome; source: "pages/Welcome.qml" }
    Item {
        id: shell
        anchors.fill: parent
        visible: !root.welcome
        Sidebar {
            id: side
            width: root.width < 900 ? 68 : 214
            height: parent.height
            narrow: width < 100
            page: root.page
            onPicked: id => root.page = id
        }
        Loader {
            id: view
            anchors { left: side.right; right: parent.right; top: parent.top; bottom: parent.bottom }
            active: !root.welcome
            source: "pages/" + ({ session: "Session", practice: "Practice", history: "History", documents: "Documents", settings: "Settings" })[root.page] + ".qml"
            transform: Translate { id: shift }
            onSourceChanged: if (Theme.motion) arrive.restart()
            ParallelAnimation {
                id: arrive
                NumberAnimation { target: view; property: "opacity"; from: 0; to: 1; duration: 220; easing.type: Easing.OutCubic }
                NumberAnimation { target: shift; property: "y"; from: 12; to: 0; duration: 360; easing.type: Easing.OutCubic }
            }
        }
        Loader {
            // Release cards, only for people who used an earlier version.
            anchors.fill: parent
            z: 50
            active: !root.welcome && Prefs.v.app_seen_edition !== Desk.edition
            source: "news/WhatsNew.qml"
        }
    }
    Toasts { id: toasts; z: 60; anchors { bottom: parent.bottom; bottomMargin: root.welcome ? 94 : 22; horizontalCenter: parent.horizontalCenter; horizontalCenterOffset: (root.welcome ? root.inset : side.width) / 2 } }
    Confirm { id: confirm }

    Overlay { id: overlay }
    Region { id: region }
    Connections {
        target: Desk
        function onNotice(text, icon) { if (root.active) root.say(text, icon); else overlay.tell(text, icon) }
        function onPicking(box) { region.show(box) }
    }
    readonly property string look: Theme.c.bg + " " + Theme.c.ink
    onLookChanged: tint()
    function tint() { Desk.tint(root, Theme.c.bg.toString(), Theme.c.ink.toString()) }
    Component.onCompleted: { if (!Desk.start_hidden || !Prefs.v.app_welcomed) root.show(); tint(); if (Prefs.v.app_welcomed) Desk.look_again() }
}
