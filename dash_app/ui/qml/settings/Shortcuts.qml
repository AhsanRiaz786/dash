import QtQuick
import Dash

Scroll {
    lead: 16; spacing: 26
    ShortcutList { id: names; visible: false; width: 1 }
    Notice { width: parent.width; warm: true; problem: Desk.failed.length ? { title: Desk.failed.length === 1 ? "One shortcut is used by another app" : Desk.failed.length + " shortcuts are used by other apps", fix: "They are outlined in red. Click one and press something else.", kind: "info" } : null }
    Group {
        title: "Work in any app"; icon: "keyboard"
        Repeater { model: names.all; SettingRow { required property var modelData; required property int index; title: modelData[1]; last: index === names.all.length - 1; ChordField { name: parent.parent.modelData[0]; title: parent.parent.modelData[1] } } }
    }
    Group {
        visible: Desk.mac
        title: "Double tap"; icon: "hand"
        SettingRow { title: "Tap Command twice to bring back the last answer"; Flip { name: "Double tap"; on: Prefs.v.hotkey_double_tap; onToggled: v => Prefs.set("hotkey.double_tap", v) } }
        SettingRow { last: true; title: "Time between taps"; enabled: Prefs.v.hotkey_double_tap; Slide { name: "Time between taps"; low: 0.2; high: 1; step: 0.05; unit: " s"; value: Prefs.v.hotkey_double_tap_seconds; onMoved: v => Prefs.set("hotkey.double_tap_seconds", v) } }
    }
    Push { small: true; text: "Put the original shortcuts back"; icon: "rotate-ccw"; onClicked: { Prefs.reset("hotkey."); Desk.claim(); Window.window.say("Original shortcuts are back", "check") } }
}
