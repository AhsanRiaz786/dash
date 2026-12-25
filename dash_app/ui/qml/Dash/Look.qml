import QtQuick

// The colours of one theme. What is not given follows from the others.
QtObject {
    property bool dark: false
    property bool bold: false            // a theme with coloured fields and one large circle
    property bool plump: false           // rounder, softer, and a button gives when it is pressed
    property color bg; property color panel; property color raised; property color sunk; property color tray; property color line
    property color ink; property color soft; property color faint
    property color brand; property color overBrand: "#FFFFFF"; property color tint
    property color warm: "#FF6A2B"; property color warmInk; property color warmTint; property color cool
    property color good; property color bad; property color badTint
    property color topLight; property color shade
    // The side bar, and the row of the page you are on.
    property color field: panel; property color fieldInk: ink; property color fieldSoft: soft; property color fieldLine: line
    property color here: raised; property color hereInk: ink; property color hereMark: brand
    // The large circle, the small one, and the circle behind an empty page.
    property color moon: tint; property color dot: brand; property color glow: tint
    // Dark cards: listening, a practice question, an example answer.
    property color lightOne: "#FF6A2B"; property color lightTwo: "#F2487A"; property color lightThree: "#9CCBFF"      // the line and the ring of light
    property color hero: "#17120F"; property color heroInk: "#F5F2F0"; property color heroSoft: "#BDB3AC"; property color heroMark: "#FF8A57"; property color heroLine: "#362F2B"
    // The side of the setup.
    property color stage: hero; property color stageInk: heroInk; property color stageSoft: heroSoft; property color stageDim: "#8C807A"; property color stageMark: heroMark; property color stageLine: heroLine
}
