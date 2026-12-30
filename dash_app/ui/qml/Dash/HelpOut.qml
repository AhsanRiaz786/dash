import QtQuick

// The last step of the welcome: may Dash send a report when it breaks? A no is asked about once,
// and then it is fine. Both answers look the same and lead on.
Scroll {
    id: root
    signal settled()
    property string scene: !Prefs.v.help_asked ? "ask" : Prefs.v.help_reports ? "yes" : "fine"     // ask, sure, cry, fine, yes
    property bool open: false
    readonly property bool low: height < 560
    readonly property var words: ({
        ask: ["Help make Dash better?", "When something breaks, Dash can send us a short report, so we can fix it. Never your voice, questions, notes or keys."],
        sure: ["Are you sure?", "Every report helps this small community grow, and fixes Dash for the next person too."],
        cry: ["Oh… okay.", "Give me a second."],
        fine: ["No worries. We’ve got your back anyway.", "Dash works exactly the same. If you change your mind: Settings, then Privacy."],
        yes: ["Thank you. You just made Dash better.", "Nothing is sent unless something breaks. You can stop any time: Settings, then Privacy."]
    })
    side: 40; lead: low ? 14 : 34; most: 600; spacing: 14
    function answer(yes) {
        Prefs.set("help.reports", yes)
        Prefs.set("help.asked", true)
        open = false
        scene = yes ? "yes" : "fine"
        root.settled()
    }
    function no() {
        if (scene === "ask" && !Prefs.v.help_asked) { open = false; scene = "sure"; return }
        if (scene === "ask") { answer(false); return }
        Prefs.set("help.reports", false)
        Prefs.set("help.asked", true)       // the answer counts at once, whatever happens to the show
        scene = "cry"
    }
    Timer { running: root.scene === "cry"; interval: Theme.motion ? 2600 : 1400; onTriggered: root.answer(false) }

    Item {
        width: parent.width; height: (root.low ? 150 : 214) + (cloud.here ? 34 : 0)
        Behavior on height { enabled: Theme.motion; NumberAnimation { duration: 320; easing.type: Easing.OutCubic } }
        Puff {
            id: puff
            size: root.low ? 140 : 196; looks: root.scene === "ask"
            anchors { horizontalCenter: parent.horizontalCenter; horizontalCenterOffset: -size * 0.06; bottom: parent.bottom; bottomMargin: 6 }
            mode: ({ ask: "idle", sure: "gloomy", cry: "crying" })[root.scene] ?? (settle.done ? "idle" : "success")
            Timer { id: settle; property bool done: false; interval: 3200; running: root.scene === "fine" || root.scene === "yes"; onTriggered: done = true; onRunningChanged: if (running) done = false }
        }
        RainCloud {
            id: cloud
            z: -1       // the rain falls behind the puff, so its tears stay its own
            x: puff.x + puff.width * 0.585 - width / 2; y: 0
            scale: root.low ? 0.8 : 1; floor: puff.height * 0.72
            mood: ({ sure: "here", cry: "rain", fine: "burst", yes: "burst" })[root.scene] ?? ""
        }
        MouseArea { anchors.fill: parent; enabled: root.scene === "ask" || root.scene === "yes" || root.scene === "fine"; onClicked: puff.hop() }
    }
    Repeater {
        // The words of a scene arrive together with its face.
        model: [root.scene]
        Column {
            id: said
            required property string modelData
            width: parent?.width ?? 0; spacing: 8
            Accessible.role: Accessible.AlertMessage
            Accessible.name: root.words[modelData].join(" ")
            Rise { width: parent.width; Txt { width: said.width; kind: "display"; font.pixelSize: 29; horizontalAlignment: Text.AlignHCenter; text: root.words[said.modelData][0] } }
            Rise { width: parent.width; order: 2; Txt { x: (said.width - width) / 2; width: Math.min(said.width, 460); horizontalAlignment: Text.AlignHCenter; color: Theme.c.soft; font.pixelSize: 15; text: root.words[said.modelData][1] } }
        }
    }
    Row {
        // Two buttons of one kind and one width: neither is the right answer.
        visible: root.scene === "ask" || root.scene === "sure"
        anchors.horizontalCenter: parent.horizontalCenter; topPadding: 6; spacing: 12
        Push { width: 186; text: root.scene === "sure" ? "Okay, I’ll help" : "Yes, help"; icon: "heart"; onClicked: root.answer(true) }
        Push { width: 186; text: root.scene === "sure" ? "I’m sure, no thanks" : "No thanks"; onClicked: root.no() }
    }
    Push {
        visible: root.scene !== "cry"
        anchors.horizontalCenter: parent.horizontalCenter; small: true; kind: "ghost"
        text: root.scene === "ask" || root.scene === "sure" ? (root.open ? "Hide the example" : "See what is sent") : "Change my answer"
        icon: root.scene === "ask" || root.scene === "sure" ? "eye" : "rotate-ccw"
        onClicked: if (root.scene === "ask" || root.scene === "sure") root.open = !root.open; else root.scene = "ask"
    }
    Fold { width: parent.width; open: root.open; SentReport { width: parent.width } }
}
