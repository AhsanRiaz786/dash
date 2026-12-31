import QtQuick
import Dash

Scroll {
    id: root
    function show() { Window.window.answers.sample() }
    lead: 16; spacing: 26; side: 20
    // Every change shows at once on the real window, with an example in it.
    Connections { target: Prefs; function onChanged(key) { if (key.startsWith("overlay.") && key !== "overlay.told") root.show() } }
    readonly property bool stays: true
    function arrived() { contentY = 0 }
    function parted() { Window.window?.answers.put_away() }
    Item {
        width: parent.width; height: Math.max(more.height, hello.implicitHeight)
        Txt { id: hello; anchors.verticalCenter: parent.verticalCenter; width: parent.width - more.width - 24; color: Theme.c.soft; text: "Where your answers appear." }
        Push { id: more; anchors { right: parent.right; verticalCenter: parent.verticalCenter } small: true; text: "Show an example"; icon: "eye"; onClicked: root.show() }
    }
    Group {
        title: "Look"; icon: "panel-top"
        SettingRow { title: "Theme"; Segments { small: true; name: "Answer window theme"; options: [{ id: "dark", label: "Dark", icon: "moon" }, { id: "light", label: "Light", icon: "sun" }, { id: "system", label: "Same as Dash" }]; value: Prefs.v.overlay_theme !== "auto" ? Prefs.v.overlay_theme : Theme.c === Theme.cute ? "system" : "dark"; onPicked: id => Prefs.set("overlay.theme", id) } }
        SettingRow { title: "Solidity"; Slide { name: "Solidity"; low: 60; unit: "%"; value: Prefs.v.overlay_opacity; onMoved: v => Prefs.set("overlay.opacity", v) } }
        SettingRow { title: "Text size"; Slide { name: "Text size"; unit: " px"; low: 11; high: 22; value: Prefs.v.overlay_text_size; onMoved: v => Prefs.set("overlay.text_size", v) } }
        SettingRow { title: "Width"; Slide { name: "Width"; unit: " px"; low: 340; high: 760; step: 10; value: Prefs.v.overlay_width; onMoved: v => Prefs.set("overlay.width", v) } }
        SettingRow { last: true; title: "Tallest it may get"; Slide { name: "Tallest it may get"; low: 30; high: 95; unit: "%"; value: Prefs.v.overlay_max_height; onMoved: v => Prefs.set("overlay.max_height", v) } }
    }
    Group {
        title: "Place"; icon: "move"
        SettingRow { title: "Corner"; note: Prefs.v.overlay_corner === "custom" ? "You moved it by hand. Pick a corner to put it back." : "Or drag the window anywhere."; last: Desk.screens.length < 2; CornerPicker {} }
        SettingRow { last: true; visible: Desk.screens.length > 1; title: "Screen"; Pick { name: "Screen"; value: Prefs.v.overlay_screen; options: [{ id: "auto", label: "Main screen" }, { id: "mouse", label: "Where the mouse is" }, ...Desk.screens.map((n, i) => ({ id: n, label: "Screen " + (i + 1), note: n }))]; onPicked: id => Prefs.set("overlay.screen", id) } }
    }
    Group {
        title: "While you work"; icon: "monitor"
        SettingRow { title: "Small tag on the screen"; note: "Drag it to any edge."; Flip { name: "Small tag on the screen"; on: Prefs.v.tag_on; onToggled: v => Prefs.set("tag.on", v) } }
        SettingRow { title: "Its shape"; note: Prefs.v.tag_shape === "bar" ? "A thin line that opens when you point at it." : ""; enabled: Prefs.v.tag_on; Segments { small: true; name: "Shape of the small tag"; options: [{ id: "round", label: "Round" }, { id: "bar", label: "Bar" }]; value: Prefs.v.tag_shape; onPicked: id => Prefs.set("tag.shape", id) } }
        SettingRow { last: true; title: "Coloured frame while Dash listens"; Flip { name: "Coloured frame while Dash listens"; on: Prefs.v.frame_on; onToggled: v => Prefs.set("frame.on", v) } }
    }
    Group {
        title: "Behaviour"; icon: "clock"
        SettingRow { title: "Keep answers open"; note: "Until you close them."; Flip { name: "Keep answers open"; on: Prefs.v.overlay_pinned; onToggled: v => Prefs.set("overlay.pinned", v) } }
        SettingRow { title: "Keep an answer for at least"; enabled: !Prefs.v.overlay_pinned; Slide { name: "Keep an answer for at least"; low: 4; high: 120; unit: " s"; value: Prefs.v.overlay_seconds; onMoved: v => Prefs.set("overlay.seconds", v) } }
        SettingRow { last: true; title: "Answers you can go back to"; Slide { name: "Answers you can go back to"; low: 1; high: 40; value: Prefs.v.overlay_cards; onMoved: v => Prefs.set("overlay.cards", v) } }
    }
    CaptureChoice { width: parent.width }
}
