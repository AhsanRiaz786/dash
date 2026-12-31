import QtQuick

// What the person wants help with. Several can be chosen. It only shapes the start page and stays on this computer.
Cards {
    id: root
    readonly property var all: [["interviews", "Interviews", "briefcase"], ["meetings", "Meetings", "users"], ["classes", "Classes", "pencil"], ["calls", "Customer calls", "headphones"], ["speaking", "Speaking", "messages-square"], ["questions", "Any question", "message-circle"]]
    readonly property var picked: Prefs.v.profile_uses ? Prefs.v.profile_uses.split(",") : []
    function flip(id) { Prefs.set("profile.uses", all.map(one => one[0]).filter(one => one === id ? !picked.includes(one) : picked.includes(one)).join(",")) }
    columns: width > 640 ? 3 : 2       // the longest title has to fit beside its tick
    Repeater {
        model: root.all
        ChoiceCard { required property var modelData; width: root.share; height: 66; many: true; icon: modelData[2]; title: modelData[1]; chosen: root.picked.includes(modelData[0]); onPicked: root.flip(modelData[0]) }
    }
}
