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
    readonly property var looks: ({ light: day, dark: night, signature: signature, cute: cute, festive: festive,
                                    glass: Application.styleHints.colorScheme === Qt.Dark ? glassNight : glassDay })
    readonly property Look c: looks[shown] ?? day
    readonly property bool dark: c.dark
    readonly property Look deep: c === signature ? signatureDeep : c === cute ? cute : c === festive ? festiveDeep : c.glass ? glassNight : night      // for what stands on the large card of a page
    readonly property color rim: Qt.tint(c.line, Qt.alpha(c.ink, 0.16))      // the edge of a field that is typed in
    // What the answer window wears.
    readonly property Look card: Prefs.v.overlay_theme === "light" ? day : Prefs.v.overlay_theme === "system" ? c : Prefs.v.overlay_theme === "dark" && c === cute ? night : deep

    // True when things may move. Everything still works when it is false.
    readonly property bool motion: !Prefs.v.app_reduce_motion && !Desk.reduce_motion
    function ms(time) { return motion ? time : 0 }

    // A page that was already seen arrives at once instead of card by card.
    property bool calm: false
    property real hinted: 0              // when the last label of a button went away

    readonly property string display: "Google Sans Flex 36pt"     // the same letters, drawn for large sizes
    readonly property string text: "Google Sans Flex"
    readonly property string mono: "Geist Mono"
    readonly property real natural: 1.252      // how far apart the letters themselves put two lines
    readonly property real air: 0.42           // between letters where people read and type
    readonly property int radius: c.plump ? 24 : c.glass ? 20 : 14

    // The liquid of the glass theme. The window lets the time run, moves the near drop and says where it was pressed.
    readonly property QtObject pond: QtObject {
        property real time: 40
        property real x: -400
        property real y: -400
        property point poke
        property real wave: 0
    }

    readonly property Look day: Look {
        dark: false; bg: "#FBF8F5"; panel: "#FFFFFF"; raised: "#FFFFFF"; sunk: "#F3ECE5"; tray: "#F8F3EE"
        line: "#E8DFD7"; ink: "#1A1613"; soft: "#57504C"; faint: "#706864"; brand: "#C43E08"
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
        lightTwo: "#FF9A6B"; lightThree: "#FFEBDC"
    }
    readonly property Look cute: Look {
        dark: false; bold: true; plump: true; bg: "#FFF8F2"; panel: "#FFFEFC"; raised: "#FFFFFF"; sunk: "#FCE6DA"
        tray: "#FFEEE4"; line: "#F6D8C8"; ink: "#3B1A12"; soft: "#6A4337"; faint: "#79513F"; brand: "#B5400E"
        overBrand: "#FFFFFF"; tint: "#FFE0D0"; warm: "#FF8A5C"; warmInk: "#8A3414"; warmTint: "#FFE9DD"
        cool: "#4B78B0"; good: "#1F7348"; bad: "#AE1F50"; badTint: "#FDE3EA"; topLight: "#FFFFFF"
        shade: "#1F3B1A12"; field: "#FFC8B4"; fieldInk: "#3B1A12"; fieldSoft: "#5A2D20"; fieldLine: "#FFC8B4"
        picked: "#3B1A12"; pickedMark: "#FF9D78"; moon: "#FFF4EC"; dot: "#B5400E"
        glow: "#FFD9C4"; hero: "#FFDDCF"; heroInk: "#3B1A12"; heroSoft: "#5A2D20"; heroMark: "#93360B"; heroLine: "#FACBB8"
        stage: "#FFC8B4"; stageInk: "#3B1A12"; stageSoft: "#5A2D20"; stageDim: "#63362A"; stageMark: "#A03A0C"; stageLine: "#F4B394"
        lightOne: "#C2410C"; lightTwo: "#E0622E"; lightThree: "#FF8A5C"
    }
    // Liquid glass. The colours are what the glass is tinted with, and what everything looks like that is not glass.
    readonly property Look glassNight: Look {
        dark: true; glass: true; bg: "#0A0C14"; panel: "#151927"; raised: "#1F2537"; sunk: "#0F121C"; tray: "#10131F"
        line: "#333B52"; ink: "#F4F6FC"; soft: "#C6CCDC"; faint: "#A9B1C5"; brand: "#FF8A57"
        overBrand: "#260E03"; tint: "#3E2215"; warm: "#FF6A2B"; warmInk: "#FFB08A"; warmTint: "#38231A"
        cool: "#9CCBFF"; good: "#79D6A5"; bad: "#FF93AE"; badTint: "#3F1C28"; topLight: "#4A5470"
        shade: "#66000000"; lightTwo: "#E63C8C"; lightThree: "#3E6BFF"; hero: "#10131F"; heroLine: "#333B52"
    }
    readonly property Look glassDay: Look {
        dark: false; glass: true; bg: "#F1F4FA"; panel: "#FFFFFF"; raised: "#FFFFFF"; sunk: "#E6EBF5"; tray: "#F8FAFD"
        line: "#D3DBEA"; ink: "#121622"; soft: "#434A5C"; faint: "#50586B"; brand: "#B93A07"
        overBrand: "#FFFFFF"; tint: "#FFE5D8"; warm: "#FF6A2B"; warmInk: "#8A3A0C"; warmTint: "#FFEDE2"
        cool: "#2F6FB3"; good: "#1B7347"; bad: "#B0174B"; badTint: "#FBE4EB"; topLight: "#FFFFFF"
        shade: "#24121622"; lightTwo: "#F2487A"; lightThree: "#4F7BFF"
    }
    // Success is teal and trouble is amber here, so neither can be mistaken for the green and red around them.
    readonly property Look festive: Look {
        dark: false; bold: true; festive: true; bg: "#FBF6EC"; panel: "#FFFEFB"; raised: "#FFFFFF"; sunk: "#EFE6D3"
        tray: "#F4ECDC"; line: "#E2D6BE"; ink: "#17281F"; soft: "#45564B"; faint: "#566459"; brand: "#A3203C"
        overBrand: "#FFF8EE"; tint: "#F7E6C4"; warm: "#E5AE43"; warmInk: "#74480A"; warmTint: "#FBEFD6"
        cool: "#2C6390"; done: "#17657A"; good: "#17657A"; bad: "#8A4300"; badTint: "#FBE3CC"; topLight: "#FFFFFF"
        shade: "#1F17281F"; field: "#1D4A38"; fieldInk: "#FBF1E1"; fieldSoft: "#D9E4D8"; fieldLine: "#1D4A38"
        here: "#FBF1E1"; hereInk: "#17281F"; hereMark: "#A3203C"; pickedMark: "#F2C465"; moon: "#A3203C"; dot: "#EDB84F"; chipHue: "#8A6A1F"
        glow: "#D5E4D7"; hero: "#12352A"; heroInk: "#FBF1E1"; heroSoft: "#BFD0C4"; heroMark: "#F2C465"; heroLine: "#2A5644"
        stage: "#1D4A38"; stageInk: "#FBF1E1"; stageSoft: "#D9E4D8"; stageDim: "#B9CBBF"; stageMark: "#EDB84F"; stageLine: "#2F6350"
        lightOne: "#EDB84F"; lightTwo: "#F2D79A"; lightThree: "#FBF1E1"
    }
    // The same themes on their dark cards. The soft one has a light card instead.
    readonly property Look signatureDeep: Look {
        dark: true; bg: "#2B130A"; panel: "#391B0F"; raised: "#4A2718"; sunk: "#210D06"; tray: "#331709"
        line: "#573222"; ink: "#FFF5EC"; soft: "#D3BFB4"; faint: "#B79F92"; brand: "#FF8A57"
        overBrand: "#260E03"; tint: "#4A2212"; warm: "#FF6A2B"; warmInk: "#FFB48F"; warmTint: "#43200F"
        cool: "#9CCBFF"; good: "#79D6A5"; bad: "#FF9DB6"; badTint: "#4A1C26"; topLight: "#5E3826"; shade: "#59000000"
    }
    readonly property Look festiveDeep: Look {
        dark: true; bg: "#12352A"; panel: "#194436"; raised: "#235545"; sunk: "#0D2A21"; tray: "#153C30"
        line: "#2F6350"; ink: "#FBF1E1"; soft: "#BFD0C4"; faint: "#B6C8BD"; brand: "#F2C465"
        overBrand: "#17281F"; tint: "#43300F"; call: "#FBF1E1"; warm: "#EDB84F"; warmInk: "#F6D58C"; warmTint: "#3A3417"
        cool: "#A9D3F2"; good: "#8FD6E0"; bad: "#FFC391"; badTint: "#43300F"; topLight: "#326856"; shade: "#59000000"
    }
}
