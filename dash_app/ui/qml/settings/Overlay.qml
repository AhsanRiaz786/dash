import QtQuick
import Dash

Scroll {
    lead: 16; spacing: 26
    Group {
        title: "Look"; icon: "panel-top"
        SettingRow { title: "Theme"; Segments { small: true; name: "Overlay theme"; options: [{ id: "dark", label: "Dark", icon: "moon" }, { id: "light", label: "Light", icon: "sun" }, { id: "system", label: "Same as Dash" }]; value: Prefs.v.overlay_theme; onPicked: id => Prefs.set("overlay.theme", id) } }
        SettingRow { title: "Solidity"; note: "Lower lets more of what is behind show through."; Slide { name: "Solidity"; low: 40; unit: "%"; value: Prefs.v.overlay_opacity; onMoved: v => Prefs.set("overlay.opacity", v) } }
        SettingRow { title: "Text size"; Slide { name: "Text size"; low: 11; high: 22; value: Prefs.v.overlay_text_size; onMoved: v => Prefs.set("overlay.text_size", v) } }
        SettingRow { title: "Width"; Slide { name: "Width"; low: 340; high: 760; step: 10; value: Prefs.v.overlay_width; onMoved: v => Prefs.set("overlay.width", v) } }
        SettingRow { last: true; title: "Tallest it may get"; note: "Longer answers scroll."; Slide { name: "Tallest it may get"; low: 30; high: 95; unit: "%"; value: Prefs.v.overlay_max_height; onMoved: v => Prefs.set("overlay.max_height", v) } }
    }
    Group {
        title: "Place"; icon: "move"
        SettingRow { title: "Corner"; note: Prefs.v.overlay_corner === "custom" ? "You moved it by hand. Pick a corner to put it back." : "Or drag the overlay anywhere."; last: Desk.screens.length < 2; CornerPicker {} }
        SettingRow { last: true; visible: Desk.screens.length > 1; title: "Screen"; Pick { name: "Screen"; value: Prefs.v.overlay_screen; options: [{ id: "auto", label: "Main screen" }, ...Desk.screens.map((n, i) => ({ id: n, label: "Screen " + (i + 1), note: n }))]; onPicked: id => Prefs.set("overlay.screen", id) } }
    }
    Group {
        title: "Behaviour"; icon: "clock"
        SettingRow { title: "Keep answers open"; note: "Until you close them."; Flip { name: "Keep answers open"; on: Prefs.v.overlay_pinned; onToggled: v => Prefs.set("overlay.pinned", v) } }
        SettingRow { title: "Close an answer after"; enabled: !Prefs.v.overlay_pinned; Slide { name: "Close an answer after"; low: 4; high: 120; unit: " s"; value: Prefs.v.overlay_seconds; onMoved: v => Prefs.set("overlay.seconds", v) } }
        SettingRow { last: true; title: "Answers you can go back to"; Slide { name: "Answers you can go back to"; low: 1; high: 40; value: Prefs.v.overlay_cards; onMoved: v => Prefs.set("overlay.cards", v) } }
    }
    CaptureChoice { width: parent.width }
}
