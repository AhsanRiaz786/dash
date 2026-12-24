pragma Singleton
import QtQuick

// Colours, type and motion for every window.
QtObject {
    id: theme

    readonly property bool dark: Prefs.v.app_theme === "dark"
        || (Prefs.v.app_theme === "system" && Application.styleHints.colorScheme === Qt.Dark)
    readonly property QtObject c: dark ? night : day

    // True when things may move. Everything still works when it is false.
    readonly property bool motion: !Prefs.v.app_reduce_motion && !Desk.reduce_motion
    function ms(time) { return motion ? time : 0 }

    readonly property string display: "Funnel Display"
    readonly property string text: "Inter Tight"
    readonly property string mono: "Geist Mono"
    readonly property int radius: 14

    readonly property QtObject day: QtObject {
        readonly property bool dark: false
        readonly property color bg: "#EFF3F2"
        readonly property color panel: "#FAFCFB"
        readonly property color raised: "#FFFFFF"
        readonly property color sunk: "#E4EBE9"
        readonly property color line: "#D5DEDC"
        readonly property color ink: "#0E1B1F"
        readonly property color soft: "#44565A"
        readonly property color faint: "#5E7074"
        readonly property color brand: "#0B5C63"
        readonly property color overBrand: "#FFFFFF"
        readonly property color tint: "#D3EAE5"
        readonly property color warm: "#FF9A5B"
        readonly property color warmInk: "#96460F"
        readonly property color warmTint: "#FFEBDD"
        readonly property color good: "#1B7347"
        readonly property color bad: "#AE3429"
        readonly property color badTint: "#FAE5E1"
        readonly property color deep: "#0B2226"
        readonly property color topLight: "#FFFFFF"
        readonly property color shade: "#1A0B2226"
    }
    readonly property QtObject night: QtObject {
        readonly property bool dark: true
        readonly property color bg: "#0B1A1D"
        readonly property color panel: "#11262A"
        readonly property color raised: "#183238"
        readonly property color sunk: "#0A171A"
        readonly property color line: "#224148"
        readonly property color ink: "#EAF2F0"
        readonly property color soft: "#B0C3C2"
        readonly property color faint: "#8BA1A2"
        readonly property color brand: "#7FD1C7"
        readonly property color overBrand: "#06272A"
        readonly property color tint: "#173D41"
        readonly property color warm: "#FF9A5B"
        readonly property color warmInk: "#FFBE94"
        readonly property color warmTint: "#3B2A20"
        readonly property color good: "#79D6A5"
        readonly property color bad: "#FF9F93"
        readonly property color badTint: "#3B2322"
        readonly property color deep: "#071315"
        readonly property color topLight: "#2B4C53"
        readonly property color shade: "#59000000"
    }
}
