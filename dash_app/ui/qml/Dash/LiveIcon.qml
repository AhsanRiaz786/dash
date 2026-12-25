import QtQuick

// An icon on something you can press. It makes one small move of its own, then settles back.
Icon {
    id: root
    property bool lively: false     // the pointer is on it, or it is held down
    readonly property var go: lively && Theme.motion ? moves[name] ?? { s: 1.14 } : ({})
    readonly property var moves: ({
        "refresh-cw": { r: 120 }, "rotate-ccw": { r: -120 }, "history": { r: -50 }, "settings": { r: 60 }, "plus": { r: 90 }, "x": { r: 90 }, "star": { r: 72, s: 1.12 }, "sun": { r: 45 },
        "pencil": { r: -14, x: 1 }, "trash-2": { r: -9, y: -1 }, "key-round": { r: -20 }, "ear": { r: 10, s: 1.08 }, "moon": { r: -18 }, "search": { r: -14, s: 1.08 }, "plug": { r: -12 }, "hand": { r: 14 }, "pin": { r: -16 }, "bug": { r: 12 },
        "download": { y: 2.4 }, "upload": { y: -2.4 }, "external-link": { x: 1.6, y: -1.6 }, "play": { x: 1.6, s: 1.06 }, "chevron-right": { x: 2.6 }, "chevron-left": { x: -2.6 }, "chevron-down": { y: 2 }, "chevron-up": { y: -2 }, "corner-down-left": { x: -1.8 },
        "copy": { x: 1.2, y: 1.2 }, "folder": { y: -1.6 }, "file-text": { y: -1.6, r: -4 }, "messages-square": { r: -7, s: 1.06 }, "message-circle": { r: -10 }, "audio-lines": { s: 1.18 }, "mouse-pointer-2": { x: -1.6, y: -1.6 }, "square": { s: 0.84 }, "megaphone": { r: -12, s: 1.06 }, "lightbulb": { y: -1.6, s: 1.06 }
    })
    transform: [
        Scale { origin { x: root.width / 2; y: root.height / 2 } xScale: root.go.s ?? 1; yScale: xScale; Behavior on xScale { enabled: Theme.motion; SpringAnimation { spring: 5; damping: 0.26; mass: 0.6 } } },
        Rotation { origin { x: root.width / 2; y: root.height / 2 } angle: root.go.r ?? 0; Behavior on angle { enabled: Theme.motion; SpringAnimation { spring: 4; damping: 0.28; mass: 0.7 } } },
        Translate {
            x: root.go.x ?? 0; y: root.go.y ?? 0
            Behavior on x { enabled: Theme.motion; SpringAnimation { spring: 5; damping: 0.26; mass: 0.6 } }
            Behavior on y { enabled: Theme.motion; SpringAnimation { spring: 5; damping: 0.26; mass: 0.6 } }
        }
    ]
}
