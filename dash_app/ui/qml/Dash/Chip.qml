import QtQuick

// The dark tile behind a heading's icon. A provider's own mark sits on white, in light and dark.
Rectangle {
    id: root
    property string name: ""
    property string maker: ""          // a company whose mark is in makers
    property bool on: false
    property bool lively: false        // the pointer is on what it belongs to
    property color tone: Theme.c.picked     // another colour says how something went
    readonly property bool plain: !on && Qt.colorEqual(tone, Theme.c.picked)
    width: 28; height: 28; radius: Math.round(width * 0.32)
    property color ground: maker ? "#FFFFFF" : on ? Theme.c.brand : tone
    gradient: Gradient {
        GradientStop { position: 0; color: root.maker ? root.ground : Qt.lighter(Qt.tint(root.ground, "#1AFFFFFF"), 1.12) }
        GradientStop { position: 1; color: root.ground }
    }
    border { width: maker ? 1 : 0; color: Theme.c.line }
    Behavior on ground { ColorAnimation { duration: Theme.ms(180) } }
    Rectangle { visible: !root.maker; x: root.radius * 0.8; y: 1; width: parent.width - 2 * x; height: 1; color: "#40FFFFFF" }
    Item {
        // A streak of light runs over it.
        anchors.fill: parent; clip: true; visible: !root.maker && streak.running
        Rectangle {
            id: flash
            property real t: 0
            x: root.width * (-0.7 + 2.1 * t); y: -root.height * 0.3; width: root.width * 0.34; height: root.height * 1.6; rotation: 18
            gradient: Gradient { orientation: Gradient.Horizontal; GradientStop { position: 0; color: "#00FFFFFF" } GradientStop { position: 0.5; color: "#55FFFFFF" } GradientStop { position: 1; color: "#00FFFFFF" } }
        }
    }
    NumberAnimation { id: streak; target: flash; property: "t"; from: 0; to: 1; duration: 620; easing.type: Easing.InOutQuad }
    onLivelyChanged: if (lively && Theme.motion) streak.restart()
    scale: lively && Theme.motion ? 1.08 : 1
    Behavior on scale { enabled: Theme.motion; Spring { lively: true } }
    LiveIcon { lively: root.lively; visible: !root.maker; anchors.centerIn: parent; name: root.name; size: Math.round(root.width * 0.6); color: root.plain ? Theme.c.pickedInk : Theme.c.overBrand; second: root.plain ? Theme.c.pickedMark : color }
    Image { visible: root.maker !== ""; anchors.centerIn: parent; width: Math.round(root.width * 0.64); height: width; source: root.maker ? "makers/" + root.maker + ".svg" : ""; sourceSize: Qt.size(width * 2, width * 2); smooth: true }
}
