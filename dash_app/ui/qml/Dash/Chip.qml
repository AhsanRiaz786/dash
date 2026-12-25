import QtQuick

// The small coloured square behind a heading's icon. A provider's own mark sits on white, in light and dark.
Rectangle {
    id: root
    property string name: ""
    property string maker: ""          // groq, gemini or ollama
    property bool on: false
    property color tone: Theme.c.brand
    width: 26; height: 26; radius: 8
    color: maker ? "#FFFFFF" : on ? tone : Qt.alpha(tone, 0.14)
    border { width: maker ? 1 : 0; color: Theme.c.line }
    Behavior on color { ColorAnimation { duration: Theme.ms(180) } }
    Icon { visible: !root.maker; anchors.centerIn: parent; name: root.name; size: 15; color: root.on ? Theme.c.overBrand : root.tone }
    Image { visible: root.maker !== ""; anchors.centerIn: parent; width: Math.round(root.width * 0.64); height: width; source: root.maker ? "makers/" + root.maker + ".svg" : ""; sourceSize: Qt.size(width * 2, width * 2); smooth: true }
}
