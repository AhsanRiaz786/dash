pragma Singleton
import QtQuick

// Colours, type and motion for every window.
QtObject {
    id: theme

    // What the person or their computer asks for. The window shows it a moment later, with the colour spreading out.
    readonly property string wanted: Prefs.v.app_theme !== "system" ? Prefs.v.app_theme : Application.styleHints.colorScheme === Qt.Dark ? "dark" : "light"
    property string shown: "light"
    property var painter: null           // the window that spreads the new colour
    onWantedChanged: if (painter) painter(); else shown = wanted
    Component.onCompleted: shown = wanted
    readonly property var looks: ({ light: day, dark: night, signature: signature })
    readonly property Look c: looks[shown] ?? day
    readonly property bool dark: c.dark
    readonly property Look plain: dark ? night : day      // for the answer window, which stays quiet

    // True when things may move. Everything still works when it is false.
    readonly property bool motion: !Prefs.v.app_reduce_motion && !Desk.reduce_motion
    function ms(time) { return motion ? time : 0 }

    // A page that was already seen arrives at once instead of card by card.
    property bool calm: false

    readonly property string display: "Roundo Variable"
    readonly property string text: "Inter Tight"
    readonly property string mono: "Geist Mono"
    readonly property int radius: 14

    readonly property Look day: Look {
        dark: false; bg: "#F3F3F4"; panel: "#FBFBFC"; raised: "#FFFFFF"; sunk: "#E8E8EB"; tray: "#EFEFF1"
        line: "#DBDADF"; ink: "#1A1613"; soft: "#57504C"; faint: "#706864"; brand: "#C43E08"
        overBrand: "#FFFFFF"; tint: "#FFE5D8"; warm: "#FF6A2B"; warmInk: "#8A3A0C"; warmTint: "#FFEDE2"
        cool: "#2F6FB3"; good: "#1B7347"; bad: "#B0174B"; badTint: "#FBE4EB"; topLight: "#FFFFFF"
        shade: "#1A17120F"
    }
    readonly property Look night: Look {
        dark: true; bg: "#131010"; panel: "#1D1917"; raised: "#2A2421"; sunk: "#0F0C0B"; tray: "#181413"
        line: "#362F2B"; ink: "#F5F0EC"; soft: "#C2B8B1"; faint: "#A0958E"; brand: "#FF8A57"
        overBrand: "#260E03"; tint: "#3E2215"; warm: "#FF6A2B"; warmInk: "#FFB08A"; warmTint: "#38231A"
        cool: "#9CCBFF"; good: "#79D6A5"; bad: "#FF93AE"; badTint: "#3F1C28"; topLight: "#3D342F"
        shade: "#59000000"
    }
    readonly property Look signature: Look {
        dark: false; bold: true; bg: "#FFF4EA"; panel: "#FFFFFF"; raised: "#FFFFFF"; sunk: "#FBE3D3"
        tray: "#FDE9DB"; line: "#EFD3C1"; ink: "#2B130A"; soft: "#5F4133"; faint: "#77574A"; brand: "#BC3A06"
        overBrand: "#FFFFFF"; tint: "#FFDCC8"; warm: "#FF6A2B"; warmInk: "#8A3208"; warmTint: "#FFE4D3"
        cool: "#2F6FB3"; good: "#1B7347"; bad: "#B0174B"; badTint: "#FBE0E8"; topLight: "#FFFFFF"
        shade: "#1F2B130A"; field: "#FF6A2B"; fieldInk: "#2B130A"; fieldSoft: "#3F1C0E"; fieldLine: "#FF6A2B"
        here: "#2B130A"; hereInk: "#FFF5EC"; hereMark: "#FF9A6B"; moon: "#FFEBDC"; dot: "#2B130A"
        glow: "#FFC7A6"; hero: "#2B130A"; heroLine: "#472617"; stage: "#FF6A2B"; stageInk: "#2B130A"
        stageSoft: "#3F1C0E"; stageDim: "#4A200B"; stageMark: "#2B130A"; stageLine: "#D9531B"
    }
}
