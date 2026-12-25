import QtQuick
import QtQuick.Dialogs
import Dash

Scroll {
    id: page
    lead: 16; spacing: 26
    property var found: null
    FileDialog { id: env; title: "Choose your old settings file"; nameFilters: ["Settings (.env *.env *.txt)", "Everything (*)"]; onAccepted: page.found = Accounts.preview_env(selectedFile) }
    Group {
        title: "Appearance"; icon: "sun"
        SettingRow { title: "Theme"; note: "The answer window has its own."; Segments { small: true; name: "Theme"; options: [{ id: "system", label: "System" }, { id: "light", label: "Light", icon: "sun" }, { id: "dark", label: "Dark", icon: "moon" }]; value: Prefs.v.app_theme; onPicked: id => Prefs.set("app.theme", id) } }
        SettingRow { last: true; title: "Less movement"; note: "Everything appears in place, without animation."; Flip { name: "Less movement"; on: Prefs.v.app_reduce_motion; onToggled: v => Prefs.set("app.reduce_motion", v) } }
    }
    Group {
        title: "Running"; icon: "power"
        SettingRow { title: "Start when I sign in"; note: Desk.can_start_at_sign_in ? "Dash waits " + Desk.tray_place + " and does not listen until you ask it to." : "Works in the installed app, not when Dash runs from its source code."; enabled: Desk.can_start_at_sign_in; Flip { name: "Start when I sign in"; on: Desk.at_sign_in; onToggled: v => Desk.start_at_sign_in(v) } }
        SettingRow { last: true; title: "Keep running when the window closes"; note: "Dash stays " + Desk.tray_place + "."; Flip { name: "Keep running when the window closes"; on: Prefs.v.app_keep_running; onToggled: v => Prefs.set("app.keep_running", v) } }
    }
    Permissions { visible: Desk.mac }
    Group {
        title: "Move or start over"; icon: "folder"
        SettingRow {
            title: "Bring settings from an older Dash"
            note: !page.found ? "Only if you used Dash before it was an app. Choose its old settings file. Dash reads it and leaves it as it is." : !page.found.ok ? "Dash could not read that file." :
                  "Found " + page.found.keys + (page.found.keys === 1 ? " key" : " keys") + " and " + page.found.settings + (page.found.settings === 1 ? " setting." : " settings.") + (page.found.notes.length ? "\n" + page.found.notes.join("\n") : "")
            Row { spacing: 8; Push { small: true; text: page.found?.ok ? "Another file" : "Choose the file"; icon: "folder"; onClicked: env.open() } Push { visible: page.found?.ok ?? false; small: true; kind: "main"; text: "Bring them in"; icon: "check"; onClicked: { const all = Accounts.apply_env(); page.found = null; Window.window.say(all ? "Your settings are in" : "Your settings are in, but not your keys. Add them under Keys.", all ? "check" : "triangle-alert") } } }
        }
        SettingRow { title: "Run the welcome again"; note: "Your settings stay as they are."; Push { small: true; text: "Start"; next: true; onClicked: { Prefs.set("app.welcome_step", 0); Prefs.set("app.welcomed", false) } } }
        SettingRow { last: true; title: "Reset every setting"; note: "Keys, who answers, documents, history and About you stay."; Push { small: true; kind: "bad"; text: "Reset"; icon: "rotate-ccw"; onClicked: Window.window.ask("Reset every setting?", "Shortcuts, the answer window, sound and answers go back to how they came. Who answers stays as you chose it.", "Reset", () => { Prefs.reset(""); Desk.claim(); Window.window.say("Settings are back to how they came", "check") }, "rotate-ccw") } }
    }
    Group {
        title: "About"; icon: "info"
        SettingRow { title: "Dash " + Desk.version; note: Desk.about_system; Row { spacing: 8; Push { small: true; text: "What's new"; icon: "star"; onClicked: Prefs.set("app.seen_edition", "") } Push { small: true; text: "Source code"; icon: "external-link"; onClicked: Desk.open("source") } } }
        SettingRow { title: "Licences"; note: "Dash is open source under the MIT licence and uses open source parts."; Push { small: true; text: "Read them"; icon: "file-text"; onClicked: Desk.open("licences") } }
        SettingRow { last: true; title: "Something not working?"; note: "The log holds technical messages only. It never contains your questions, answers or keys."; Row { spacing: 8; Push { small: true; text: "Open the log"; icon: "file-text"; onClicked: Desk.open("logs") } Push { small: true; text: "Report it"; icon: "bug"; onClicked: Window.window.feedback("problem") } } }
    }
}
