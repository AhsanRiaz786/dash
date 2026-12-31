import QtQuick

// The colours of one theme. What is not given follows from the others.
QtObject {
    property bool dark: false
    property bool bold: false            // a theme with coloured fields and one large circle
    property bool plump: false           // rounder, softer, and a button gives when it is pressed
    property bool glass: false           // see-through cards over drops of liquid that drift and give
    readonly property bool soft_: plump || glass      // things are squeezed when they are pressed, and spring back
    property bool festive: false         // a few small lights, and a gold ball that swings
    property color bg; property color panel; property color raised; property color sunk; property color tray; property color line
    property color ink; property color soft; property color faint
    property color brand; property color overBrand: "#FFFFFF"; property color tint
    property color warm: "#FF6A2B"; property color warmInk; property color warmTint; property color cool
    property color call: warm            // the main button of a dark card
    property color done: brand           // the tick of something that went well
    property color good; property color bad; property color badTint
    property color topLight; property color shade
    // Everything the agent shows: its container, and the small buttons on it.
    readonly property color ring: dark ? Qt.rgba(44 / 255, 47 / 255, 54 / 255, 0.52) : Qt.rgba(0, 0, 0, 0.08)
    readonly property color halo: dark ? Qt.rgba(1, 1, 1, 0.02) : Qt.rgba(0, 0, 0, 0.015)
    property color chipHue: brand        // a bold theme warms its small buttons with it
    readonly property color chip: dark ? Qt.rgba(1, 1, 1, 0.06) : bold ? Qt.alpha(chipHue, 0.08) : Qt.rgba(0, 0, 0, 0.04)
    readonly property color chipLine: dark ? Qt.rgba(1, 1, 1, 0.04) : bold ? Qt.alpha(chipHue, 0.06) : Qt.rgba(0, 0, 0, 0.03)
    readonly property color chipTop: dark ? Qt.rgba(1, 1, 1, 0.04) : Qt.rgba(1, 1, 1, 0.6)
    // The tab, the pill or the row that is chosen, and the tile behind an icon: a full dark ground, or a light one on dark.
    property color picked: ink; property color pickedInk: dark ? "#1A1613" : "#FFFFFF"; property color pickedMark: dark ? "#C43E08" : "#FF8A45"
    // The side bar, and the row of the page you are on.
    property color field: panel; property color fieldInk: ink; property color fieldSoft: soft; property color fieldLine: line
    property color here: picked; property color hereInk: pickedInk; property color hereMark: pickedMark
    // The large circle, the small one, and the circle behind an empty page.
    property color moon: tint; property color dot: brand; property color glow: tint
    // Dark cards: listening, a practice question, an example answer.
    property color lightOne: "#FF6A2B"; property color lightTwo: "#F2487A"; property color lightThree: "#9CCBFF"      // the line and the ring of light
    property color hero: "#17120F"; property color heroInk: "#F5F2F0"; property color heroSoft: "#BDB3AC"; property color heroMark: "#FF8A57"; property color heroLine: "#362F2B"
    // The side of the setup.
    property color stage: hero; property color stageInk: heroInk; property color stageSoft: heroSoft; property color stageDim: "#8C807A"; property color stageMark: heroMark; property color stageLine: heroLine
}
