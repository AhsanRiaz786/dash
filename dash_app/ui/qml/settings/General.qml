import QtQuick
import QtQuick.Dialogs
import Dash

Scroll {
    readonly property bool stays: true
    function arrived() { contentY = 0 }
    id: page
    lead: 16; spacing: 26; side: 20
    property var found: null
    FileDialog { id: env; title: "Choose your old settings file"; nameFilters: ["Settings (.env *.env *.txt)", "Everything (*)"]; onAccepted: page.found = Accounts.preview_env(selectedFile) }
    Group {
        title: "Appearance"; icon: "sun"
        SettingRow { below: true; title: "Theme"; ThemePicker { width: parent.width } }
        SettingRow { title: "Sounds"; note: "A few soft ones. Never while Dash listens."; Flip { name: "Sounds"; on: Prefs.v.app_sounds; onToggled: v => { Prefs.set("app.sounds", v); if (v) Window.window.chime("ready") } } }
        SettingRow { last: true; title: "Less movement"; Flip { name: "Less movement"; on: Prefs.v.app_reduce_motion; onToggled: v => Prefs.set("app.reduce_motion", v) } }
    }
    Group {
        title: "Running"; icon: "power"
        SettingRow { last: !Desk.has_tray; title: "Start when I sign in"; note: Desk.can_start_at_sign_in ? "Dash waits " + Desk.tray_place + " and does not listen until you ask it to." : "Works once Dash is installed."; enabled: Desk.can_start_at_sign_in; Flip { name: "Start when I sign in"; on: Desk.at_sign_in; onToggled: v => Desk.start_at_sign_in(v) } }
        SettingRow { visible: Desk.has_tray; last: true; title: "Keep running when the window closes"; note: "Dash stays " + Desk.tray_place + ". It listens only after you press Start listening."; Flip { name: "Keep running when the window closes"; on: Prefs.v.app_keep_running; onToggled: v => Prefs.set("app.keep_running", v) } }
    }
    Permissions { visible: Desk.mac }
    Group {
        title: "Move or start over"; icon: "folder"
        SettingRow {
            title: "Bring settings from an older Dash"
            note: !page.found ? "Only if you used Dash before it was an app. Choose its old settings file. Dash reads it and leaves it as it is." : !page.found.ok ? "Dash could not read that file." :
                  "Found " + page.found.keys + (page.found.keys === 1 ? " key" : " keys") + " and " + page.found.settings + (page.found.settings === 1 ? " setting." : " settings.") + (page.found.notes.length ? "\n" + page.found.notes.join("\n") : "")
            Row { spacing: 8; Push { small: true; text: page.found?.ok ? "Another file" : "Choose the file"; icon: "folder"; onClicked: env.open() } Push { visible: page.found?.ok ?? false; small: true; kind: "main"; text: "Bring them in"; icon: "check"; onClicked: { const all = Accounts.apply_env(); page.found = null; Window.window.say(all ? "Your settings are in" : "Your settings are in, but not your keys. Add them under AI account.", all ? "check" : "triangle-alert") } } }
        }
        SettingRow { title: "Run the welcome again"; Push { small: true; text: "Start"; next: true; onClicked: { Prefs.set("app.welcome_step", 0); Prefs.set("app.welcomed", false) } } }
        SettingRow { last: true; title: "Reset every setting"; note: "Your keys and documents stay."; Push { small: true; kind: "bad"; text: "Reset"; icon: "rotate-ccw"; onClicked: Window.window.ask("Reset every setting?", "Shortcuts, the answer window, sound and answers go back to how they came. Who answers, and what Dash keeps, stay as you chose them.", "Reset", () => { Prefs.reset(""); Desk.claim(); Window.window.say("Settings are back to how they came", "check") }, "rotate-ccw", "Keep my settings") } }
    }
    Group {
        title: "About"; icon: "info"
        SettingRow { title: "Dash " + Desk.version; note: Desk.about_system; Row { spacing: 8; Push { small: true; text: "What's new"; icon: "star"; onClicked: Prefs.set("app.seen_edition", "") } Push { small: true; text: "Source code"; icon: "external-link"; onClicked: Desk.open("source") } } }
        SettingRow {
            visible: Updates.possible
            title: "Update by itself"
            note: Updates.state === "ready" ? "Dash " + Updates.version + " is here. It goes in when you close Dash." : Updates.state === "loading" ? "Dash " + Updates.version + " is on its way." : Updates.version ? "Dash " + Updates.version + " is out." : "New versions go in when you close Dash."
            Row {
                spacing: 12
                Push { small: true; icon: Updates.version ? "download" : "rotate-ccw"; text: Updates.version ? "Update now" : "Look now"; busy: Updates.state === "looking" || Updates.busy; onClicked: Updates.version ? Updates.go() : Updates.ask() }
                Flip { name: "Update by itself"; on: Prefs.v.app_updates; onToggled: v => Prefs.set("app.updates", v); anchors.verticalCenter: parent.verticalCenter }
            }
        }
        SettingRow { title: "Licences"; note: "Free to use. Not to copy, change or sell."; Push { small: true; text: "Read them"; icon: "file-text"; onClicked: Desk.open("licences") } }
        SettingRow { last: true; title: "Something not working?"; note: "The log never holds your questions or keys."; Row { spacing: 8; Push { small: true; text: "Open the log"; icon: "file-text"; onClicked: Desk.open("logs") } Push { small: true; text: "Report it"; icon: "bug"; onClicked: Window.window.feedback("problem") } } }
    }
}
