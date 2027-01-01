import QtQuick
import Dash

Scroll {
    readonly property bool stays: true
    function arrived() { contentY = 0 }
    lead: 16; spacing: 26; side: 20
    readonly property var twins: Object.keys(Desk.clashes)
    Notice {
        width: parent.width; warm: true
        problem: Desk.shortcuts_managed ? { title: "Your desktop manages global shortcuts", fix: "On Wayland, shortcuts are edited in your desktop's Global Shortcuts settings.", kind: "info" }
            : Desk.shortcuts_unavailable ? { title: "Global shortcuts are not available on this Wayland session", fix: "Your desktop does not offer the Global Shortcuts portal yet. Dash's in-window buttons and tray menu still work.", kind: "info" }
            : !Desk.failed.length ? null : twins.length ? { title: "Two shortcuts have the same keys", fix: "“" + Words.shortcut(twins[0]) + "” does not work, because “" + Words.shortcut(Desk.clashes[twins[0]]) + "” already has them.", kind: "info" } :
            { title: Desk.failed.length === 1 ? "One shortcut is used by another app" : Desk.failed.length + " shortcuts are used by other apps", fix: "Click each one marked Taken by another app, then press other keys.", kind: "info" }
        action: Desk.shortcuts_managed ? "Configure shortcuts" : ""
        onActed: Desk.configure_shortcuts()
    }
    Group {
        title: "Work in any app"; icon: "keyboard"
        Repeater { model: Words.shortcuts; SettingRow { required property var modelData; required property int index; title: modelData[1]; last: index === Words.shortcuts.length - 1; enabled: !Desk.shortcuts_managed && !Desk.shortcuts_unavailable; ChordField { name: parent.parent.modelData[0]; title: parent.parent.modelData[1] } } }
    }
    Group {
        visible: Desk.mac
        title: "Double tap"; icon: "hand"
        SettingRow { title: "Tap Command twice to bring back the last answer"; Flip { name: "Double tap"; on: Prefs.v.hotkey_double_tap; onToggled: v => Prefs.set("hotkey.double_tap", v) } }
        SettingRow { last: true; title: "Time between taps"; enabled: Prefs.v.hotkey_double_tap; Slide { name: "Time between taps"; low: 0.2; high: 1; step: 0.05; unit: " s"; value: Prefs.v.hotkey_double_tap_seconds; onMoved: v => Prefs.set("hotkey.double_tap_seconds", v) } }
    }
    Push { visible: !Desk.shortcuts_managed && !Desk.shortcuts_unavailable; small: true; text: "Put the original shortcuts back"; icon: "rotate-ccw"; onClicked: { Prefs.reset("hotkey."); Desk.claim(); Window.window.say("Original shortcuts are back", "check") } }
}
