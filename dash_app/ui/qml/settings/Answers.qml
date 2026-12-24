import QtQuick
import Dash

Scroll {
    lead: 16; spacing: 26
    Column {
        width: parent.width; spacing: 10
        Row { spacing: 9; Chip { name: "message-circle"; width: 22; height: 22; radius: 7 } Txt { text: "Style"; kind: "heading"; anchors.verticalCenter: parent.verticalCenter } }
        Row {
            id: styles
            width: parent.width; spacing: 12
            Repeater {
                model: [["spoken", "Spoken", "Sentences you can say as they are."], ["points", "Key points", "Short lines to glance at."], ["detailed", "Detailed", "Reasons, trade-offs and an example."]]
                ChoiceCard { required property var modelData; width: (styles.width - 24) / 3; height: 92; title: modelData[1]; note: modelData[2]; chosen: Prefs.v.answer_style === modelData[0]; onPicked: Prefs.set("answer.style", modelData[0]) }
            }
        }
        Rectangle {
            width: parent.width; height: sample.implicitHeight + 40; radius: Theme.radius
            color: Theme.day.deep; border { width: 1; color: Theme.night.line }
            Behavior on height { enabled: Theme.motion; NumberAnimation { duration: 260; easing.type: Easing.OutCubic } }
            Column {
                id: sample
                x: 20; y: 18; width: parent.width - 40; spacing: 5
                Txt { text: "What is a hash table?"; kind: "small"; color: "#8BA1A2" }
                Answer {
                    width: parent.width; pal: Theme.night
                    readonly property var examples: ({
                        spoken: { short: "It turns a key into a position, so finding a value takes about the same short time however much you store.", medium: "It turns a key into a position, so finding a value takes about the same short time however much you store. When two keys land in the same place, it keeps both in a small list there.", long: "It turns a key into a position, so finding a value takes about the same short time however much you store. When two keys land in the same place, it keeps both in a small list there. I used one to spot duplicate bookings while they came in, instead of comparing every pair." },
                        points: { short: "- Key becomes a position\n- Constant-time lookups on average", medium: "- Key becomes a position\n- Constant-time lookups on average\n- Collisions: keep a list, or try the next slot", long: "- Key becomes a position\n- Constant-time lookups on average\n- Collisions: keep a list, or try the next slot\n- Grow it before it gets crowded\n- Example: spotting duplicate bookings" },
                        detailed: { short: "**What it is:** a key is turned into a position in an array.\n\n**Cost:** constant on average, linear at worst.", medium: "**What it is:** a key is turned into a position in an array.\n\n**Cost:** constant on average, linear at worst.\n\n**Trade-off:** fast lookups, but no order and some spare memory.", long: "**What it is:** a key is turned into a position in an array.\n\n**Cost:** constant on average, linear at worst.\n\n**Trade-off:** fast lookups, but no order and some spare memory.\n\n**Example:** checking each new booking against the ones already seen." } })
                    pieces: [{ code: false, text: examples[Prefs.v.answer_style][Prefs.v.answer_length] }]
                }
            }
        }
        Row { spacing: 12; Txt { text: "Length"; kind: "strong"; font.weight: Font.Medium; anchors.verticalCenter: parent.verticalCenter } Segments { small: true; name: "Length"; options: [{ id: "short", label: "Short" }, { id: "medium", label: "Medium" }, { id: "long", label: "Long" }]; value: Prefs.v.answer_length; onPicked: id => Prefs.set("answer.length", id) } }
    }
    Group {
        title: "When to answer"; icon: "ear"
        SettingRow { title: "Answer questions by itself"; note: "Off: Dash shows what it heard and waits for you to press Ask."; Flip { name: "Answer questions by itself"; on: Prefs.v.answer_auto; onToggled: v => Prefs.set("answer.auto", v) } }
        SettingRow { title: "How sure it must be"; note: "Higher ignores more small talk. Lower misses fewer questions."; Slide { name: "How sure it must be"; unit: "%"; value: Prefs.v.question_confidence; onMoved: v => Prefs.set("question.confidence", v) } }
        SettingRow { last: true; title: "Pause before answering"; note: "How long to wait in case the question goes on."; Slide { name: "Pause before answering"; low: 0.3; high: 6; step: 0.1; unit: " s"; value: Prefs.v.question_pause; onMoved: v => Prefs.set("question.pause", v) } }
    }
    Group {
        title: "Fine tuning"; icon: "sliders-horizontal"
        SettingRow { title: "Creativity"; note: "Low stays close to the facts. Some models ignore this."; Slide { name: "Creativity"; low: 0; high: 1; step: 0.05; value: Prefs.v.answer_creativity; onMoved: v => Prefs.set("answer.creativity", v) } }
        SettingRow { title: "Longest answer"; note: "In tokens. 1,000 is about 750 words."; Slide { name: "Longest answer"; low: 128; high: 8192; step: 128; value: Prefs.v.answer_max_tokens; onMoved: v => Prefs.set("answer.max_tokens", v) } }
        SettingRow { last: true; title: "Give up after"; note: "Then Dash tries the next provider."; Slide { name: "Give up after"; low: 5; high: 180; step: 5; unit: " s"; value: Prefs.v.answer_timeout; onMoved: v => Prefs.set("answer.timeout", v) } }
    }
}
