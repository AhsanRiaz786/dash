import QtQuick

// A small grey cloud. It drifts in, it rains, and in the end it bursts into hearts.
Item {
    id: root
    property string mood: ""        // nothing, here, rain or burst
    property real floor: 200        // how far the rain falls
    readonly property bool here: mood === "here" || mood === "rain"
    readonly property bool runs: visible && Theme.motion && (Window.window?.active ?? false)
    property bool was: false
    width: 132; height: 66
    Accessible.ignored: true
    onMoodChanged: { if (mood === "burst" && was && Theme.motion) burst.restart(); was = here }

    Repeater {
        model: root.mood === "rain" ? 7 : 0
        Rectangle {
            id: drop
            required property int index
            property real way: (index * 0.37) % 1
            width: 3; height: 13; radius: 1.5; color: "#5FB4EC"; antialiasing: true
            x: 20 + index * 15; y: 50 + root.floor * way
            opacity: 0.75 * Math.min(1, way * 7) * Math.min(1, (1 - way) * 4)
            SequentialAnimation on way {
                running: root.runs && root.mood === "rain"; loops: Animation.Infinite
                NumberAnimation { to: 1; duration: 720 * (1 - (drop.index * 0.37) % 1) }
                PropertyAction { value: 0 }
                NumberAnimation { to: (drop.index * 0.37) % 1; duration: 720 * ((drop.index * 0.37) % 1) }
            }
        }
    }
    Item {
        id: cloud
        width: parent.width; height: parent.height
        opacity: root.here ? 1 : 0; scale: root.here ? 1 : root.mood === "burst" ? 1.35 : 0.7
        Behavior on opacity { NumberAnimation { duration: Theme.ms(root.mood === "burst" ? 140 : 260) } }
        Behavior on scale { enabled: Theme.motion; Spring {} }
        transform: Translate {
            x: root.here ? 0 : root.mood === "burst" ? 0 : -46
            Behavior on x { enabled: Theme.motion; Spring {} }
        }
        SequentialAnimation on y {
            running: root.runs && root.here; loops: Animation.Infinite
            NumberAnimation { to: -5; duration: 1500; easing.type: Easing.InOutSine }
            NumberAnimation { to: 0; duration: 1500; easing.type: Easing.InOutSine }
        }
        Repeater {
            // [x, y, width], the lower half a little darker.
            model: [[0, 24, 46, 1], [26, 4, 58, 0], [66, 12, 50, 0], [92, 28, 40, 1], [22, 30, 92, 1]]
            Rectangle {
                required property var modelData
                x: modelData[0]; y: modelData[1]; width: modelData[2]; height: modelData[2] > 80 ? 36 : modelData[2]; radius: height / 2; antialiasing: true
                color: modelData[3] ? "#8E98A6" : "#A5AEBA"
            }
        }
    }
    Repeater {
        model: [[-70, -34], [-36, -64], [0, -76], [38, -62], [72, -32], [-54, 22], [56, 24]]
        Icon {
            id: bit
            required property var modelData
            required property int index
            property real way: 1
            name: "heart"; fill: true; size: 15 + index % 3 * 5; color: index % 2 ? "#FF6A2B" : "#FF9E73"
            x: root.width / 2 - width / 2 + modelData[0] * way; y: root.height / 2 - height / 2 + modelData[1] * way + 26 * way * way
            rotation: modelData[0] * 0.4 * way; scale: Math.min(1, way * 4); opacity: way >= 1 ? 0 : Math.min(1, (1 - way) * 2.6); visible: opacity > 0
            NumberAnimation { id: fly; target: bit; property: "way"; from: 0; to: 1; duration: 1300; easing.type: Easing.OutCubic }
            Connections { target: burst; function onStarted() { fly.restart() } }
        }
    }
    PauseAnimation { id: burst; duration: 1 }
}
