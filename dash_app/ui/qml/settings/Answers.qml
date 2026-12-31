import QtQuick
import Dash

Scroll {
    readonly property bool stays: true
    function arrived() { contentY = 0 }
    lead: 16; spacing: 26; side: 20
    Column {
        width: parent.width; spacing: 10
        Row { spacing: 9; Chip { name: "message-circle"; width: 26; height: 26 } Txt { text: "Style"; kind: "heading"; anchors.verticalCenter: parent.verticalCenter } }
        Cards {
            id: styles
            width: parent.width; columns: 3
            Repeater {
                model: [["spoken", "Spoken", "Sentences you can say out loud."], ["points", "Key points", "Short lines to glance at."], ["detailed", "Detailed", "Reasons and trade-offs, with an example."]]
                ChoiceCard { required property var modelData; width: styles.share; height: styles.tallest; title: modelData[1]; note: modelData[2]; chosen: Prefs.v.answer_style === modelData[0]; onPicked: Prefs.set("answer.style", modelData[0]) }
            }
        }
        Rectangle {
            width: parent.width; height: sample.implicitHeight + 40; radius: Theme.radius
            color: Theme.c.hero; border { width: 1; color: Theme.c.heroLine }
            Behavior on height { enabled: Theme.motion; NumberAnimation { duration: 260; easing.type: Easing.OutCubic } }
            Column {
                id: sample
                x: 20; y: 18; width: parent.width - 40; spacing: 5
                Txt { text: "Why do we have leap years?"; kind: "small"; color: Theme.c.heroSoft }
                Answer {
                    width: parent.width; pal: Theme.deep
                    readonly property var examples: ({
                        spoken: ["The Earth needs about six hours more than 365 days to go round the sun, so every fourth year gets one more day.", "Without that day the calendar would slip by about a month every hundred years, and the seasons would drift.", "I like to picture a clock that loses a little time each day until somebody sets it right again."],
                        points: ["- A year is 365 days and about 6 hours\n- Four of those make one extra day", "- Without it, the seasons drift", "- Century years skip it, unless 400 divides them\n- Example: 2000 was one, 1900 was not"],
                        detailed: ["**Why:** a year lasts about 365.24 days, and a calendar can only count whole ones.\n\n**How:** every fourth year gets one more day in February.", "**The catch:** that is slightly too much, so most century years skip it.", "**Example:** 2000 had the extra day because 400 divides it. 1900 did not."] })
                    pieces: [{ code: false, text: examples[Prefs.v.answer_style].slice(0, ["short", "medium", "long"].indexOf(Prefs.v.answer_length) + 1).join(({ spoken: " ", points: "\n", detailed: "\n\n" })[Prefs.v.answer_style]) }]
                }
            }
        }
        Panel {
            width: parent.width; pad: 0; implicitHeight: 62
            Txt { x: 20; text: "How long"; kind: "strong"; font.weight: Font.Medium; anchors.verticalCenter: parent.verticalCenter }
            Segments { anchors { right: parent.right; rightMargin: 20; verticalCenter: parent.verticalCenter } small: true; name: "How long"; options: [{ id: "short", label: "Short" }, { id: "medium", label: "Medium" }, { id: "long", label: "Long" }]; value: Prefs.v.answer_length; onPicked: id => Prefs.set("answer.length", id) }
        }
    }
    Group {
        title: "When to answer"; icon: "ear"
        SettingRow { title: "Answer questions by itself"; note: "Off: you press Ask."; Flip { name: "Answer questions by itself"; on: Prefs.v.answer_auto; onToggled: v => Prefs.set("answer.auto", v) } }
        SettingRow { title: "Answer meeting questions too"; note: "Such as \"when is the next release?\""; Flip { name: "Answer meeting questions too"; on: Prefs.v.question_meetings; onToggled: v => Prefs.set("question.meetings", v) } }
        SettingRow {
            title: "Look at my screen when asked"
            note: "For \"what does this chart show?\" One picture of the screen goes with the question, faces included." + (!["ollama", "other"].includes(Prefs.v.provider) ? "" : " Your model must be able to read pictures. If it can't, Dash uses the words alone.")
            Flip { name: "Look at my screen when asked"; on: Prefs.v.screen_look; onToggled: v => { Prefs.set("screen.look", v); if (v && Desk.permissions.screen === false) Desk.ask_permission("screen") } }
        }
        SettingRow { title: "How sure it must be"; note: "Higher ignores more small talk."; Slide { name: "How sure it must be"; unit: "%"; value: Prefs.v.question_confidence; onMoved: v => Prefs.set("question.confidence", v) } }
        SettingRow { last: true; title: "Pause before answering"; Slide { name: "Pause before answering"; low: 0.3; high: 6; step: 0.1; unit: " s"; value: Prefs.v.question_pause; onMoved: v => Prefs.set("question.pause", v) } }
    }
    Group {
        title: "Advanced"; icon: "sliders-horizontal"
        SettingRow { title: "Creativity"; note: "Low stays close to the facts."; Slide { name: "Creativity"; low: 0; high: 1; step: 0.05; value: Prefs.v.answer_creativity; onMoved: v => Prefs.set("answer.creativity", v) } }
        SettingRow { title: "Longest answer"; Slide { name: "Longest answer"; unit: " words"; low: 100; high: 6000; step: 100; value: Math.round(Prefs.v.answer_max_tokens * 0.0075) * 100; onMoved: v => Prefs.set("answer.max_tokens", Math.min(8192, Math.round(v / 0.75))) } }
        SettingRow { title: "Answers to remember"; note: "For follow-up questions."; Slide { name: "Answers to remember"; low: 0; high: 20; value: Prefs.v.memory_turns; onMoved: v => Prefs.set("memory.turns", v) } }
        SettingRow { title: "Screenshots to remember"; Slide { name: "Screenshots to remember"; low: 0; high: 6; value: Prefs.v.memory_images; onMoved: v => Prefs.set("memory.images", v) } }
        SettingRow { title: "Carry on after a restart"; enabled: Prefs.v.memory_resume; Slide { name: "Carry on after a restart, within"; low: 5; high: 1440; step: 5; unit: " min"; value: Prefs.v.memory_resume_minutes; onMoved: v => Prefs.set("memory.resume_minutes", v) } }
        SettingRow { last: true; title: "Give up after"; Slide { name: "Give up after"; low: 5; high: 180; step: 5; unit: " s"; value: Prefs.v.answer_timeout; onMoved: v => Prefs.set("answer.timeout", v) } }
    }
}
