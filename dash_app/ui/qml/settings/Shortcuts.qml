import QtQuick
import Dash

Scroll {
    readonly property bool stays: true
    function arrived() { contentY = 0 }
    lead: 16; spacing: 26; side: 20
    readonly property var twins: Object.keys(Desk.clashes)
    Notice {
        width: parent.width; warm: true
        problem: !Desk.failed.length ? null : twins.length ? { title: "Two shortcuts have the same keys", fix: "“" + Words.shortcut(twins[0]) + "” does not work, because “" + Words.shortcut(Desk.clashes[twins[0]]) + "” already has them.", kind: "info" } :
            { title: Desk.failed.length === 1 ? "One shortcut is used by another app" : Desk.failed.length + " shortcuts are used by other apps", fix: "Click each one marked Taken by another app, then press other keys.", kind: "info" }
    }
    Group {
        title: "Work in any app"; icon: "keyboard"
        Repeater { model: Words.shortcuts; SettingRow { required property var modelData; required property int index; title: modelData[1]; last: index === Words.shortcuts.length - 1; ChordField { name: parent.parent.modelData[0]; title: parent.parent.modelData[1] } } }
    }
    Group {
        visible: Desk.mac
        title: "Double tap"; icon: "hand"
        SettingRow { title: "Tap Command twice to bring back the last answer"; Flip { name: "Double tap"; on: Prefs.v.hotkey_double_tap; onToggled: v => Prefs.set("hotkey.double_tap", v) } }
        SettingRow { last: true; title: "Time between taps"; enabled: Prefs.v.hotkey_double_tap; Slide { name: "Time between taps"; low: 0.2; high: 1; step: 0.05; unit: " s"; value: Prefs.v.hotkey_double_tap_seconds; onMoved: v => Prefs.set("hotkey.double_tap_seconds", v) } }
    }
    Push { small: true; text: "Put the original shortcuts back"; icon: "rotate-ccw"; onClicked: { Prefs.reset("hotkey."); Desk.claim(); Window.window.say("Original shortcuts are back", "check") } }
}
