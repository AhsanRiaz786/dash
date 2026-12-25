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

    // A page that was already seen arrives at once instead of card by card.
    property bool calm: false

    readonly property string display: "Roundo Variable"
    readonly property string text: "Inter Tight"
    readonly property string mono: "Geist Mono"
    readonly property int radius: 14

    readonly property QtObject day: QtObject {
        readonly property bool dark: false
        readonly property color bg: "#F3F3F4"
        readonly property color panel: "#FBFBFC"
        readonly property color raised: "#FFFFFF"
        readonly property color sunk: "#E8E8EB"
        readonly property color tray: "#EDEDEF"
        readonly property color line: "#DBDADF"
        readonly property color ink: "#1A1613"
        readonly property color soft: "#57504C"
        readonly property color faint: "#706864"
        readonly property color brand: "#C43E08"
        readonly property color overBrand: "#FFFFFF"
        readonly property color tint: "#FFE5D8"
        readonly property color warm: "#FF6A2B"
        readonly property color warmInk: "#8A3A0C"
        readonly property color warmTint: "#FFEDE2"
        readonly property color cool: "#2F6FB3"
        readonly property color good: "#1B7347"
        readonly property color bad: "#B0174B"
        readonly property color badTint: "#FBE4EB"
        readonly property color deep: "#17120F"
        readonly property color topLight: "#FFFFFF"
        readonly property color shade: "#1A17120F"
    }
    readonly property QtObject night: QtObject {
        readonly property bool dark: true
        readonly property color bg: "#131010"
        readonly property color panel: "#1D1917"
        readonly property color raised: "#2A2421"
        readonly property color sunk: "#0F0C0B"
        readonly property color tray: "#181413"
        readonly property color line: "#362F2B"
        readonly property color ink: "#F5F0EC"
        readonly property color soft: "#C2B8B1"
        readonly property color faint: "#A0958E"
        readonly property color brand: "#FF8A57"
        readonly property color overBrand: "#260E03"
        readonly property color tint: "#3E2215"
        readonly property color warm: "#FF6A2B"
        readonly property color warmInk: "#FFB08A"
        readonly property color warmTint: "#38231A"
        readonly property color cool: "#9CCBFF"
        readonly property color good: "#79D6A5"
        readonly property color bad: "#FF93AE"
        readonly property color badTint: "#3F1C28"
        readonly property color deep: "#0D0A09"
        readonly property color topLight: "#3D342F"
        readonly property color shade: "#59000000"
    }
}
