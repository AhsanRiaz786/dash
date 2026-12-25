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
    readonly property var looks: ({ light: day, dark: night, signature: signature, cute: cute, festive: festive })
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
    readonly property int radius: c.plump ? 20 : 14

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
    readonly property Look cute: Look {
        dark: false; bold: true; plump: true; bg: "#FFF8F2"; panel: "#FFFEFC"; raised: "#FFFFFF"; sunk: "#FCE6DA"
        tray: "#FFEEE4"; line: "#F6D8C8"; ink: "#3B1A12"; soft: "#6A4337"; faint: "#79513F"; brand: "#B5400E"
        overBrand: "#FFFFFF"; tint: "#FFE0D0"; warm: "#FF8A5C"; warmInk: "#8A3414"; warmTint: "#FFE9DD"
        cool: "#4B78B0"; good: "#1F7348"; bad: "#AE1F50"; badTint: "#FDE3EA"; topLight: "#FFFFFF"
        shade: "#1F3B1A12"; field: "#FFC9AD"; fieldInk: "#3B1A12"; fieldSoft: "#5A2D20"; fieldLine: "#FFC9AD"
        here: "#FFFFFF"; hereInk: "#3B1A12"; hereMark: "#B5400E"; moon: "#FFF1E6"; dot: "#B5400E"
        glow: "#FFD9C4"; hero: "#4A2419"; heroInk: "#FFF3EA"; heroSoft: "#E3C9BD"; heroMark: "#FFB08A"; heroLine: "#6A3A2B"
        stage: "#FFC9AD"; stageInk: "#3B1A12"; stageSoft: "#5A2D20"; stageDim: "#63362A"; stageMark: "#A03A0C"; stageLine: "#F4B394"
    }
    // Success is teal and trouble is amber here, so neither can be mistaken for the green and red around them.
    readonly property Look festive: Look {
        dark: false; bold: true; bg: "#FBF6EC"; panel: "#FFFEFB"; raised: "#FFFFFF"; sunk: "#EFE6D3"
        tray: "#F4ECDC"; line: "#E2D6BE"; ink: "#17281F"; soft: "#45564B"; faint: "#566459"; brand: "#A3203C"
        overBrand: "#FFF8EE"; tint: "#F7E6C4"; warm: "#E5AE43"; warmInk: "#74480A"; warmTint: "#FBEFD6"
        cool: "#2C6390"; good: "#17657A"; bad: "#8A4300"; badTint: "#FBE3CC"; topLight: "#FFFFFF"
        shade: "#1F17281F"; field: "#1D4A38"; fieldInk: "#FBF1E1"; fieldSoft: "#D9E4D8"; fieldLine: "#1D4A38"
        here: "#FBF1E1"; hereInk: "#17281F"; hereMark: "#A3203C"; moon: "#A3203C"; dot: "#EDB84F"
        glow: "#F3DDB0"; hero: "#12352A"; heroInk: "#FBF1E1"; heroSoft: "#BFD0C4"; heroMark: "#F2C465"; heroLine: "#2A5644"
        stage: "#1D4A38"; stageInk: "#FBF1E1"; stageSoft: "#D9E4D8"; stageDim: "#B9CBBF"; stageMark: "#EDB84F"; stageLine: "#2F6350"
    }
}
