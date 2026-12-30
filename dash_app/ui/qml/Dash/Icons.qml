pragma Singleton
import QtQuick

// What the parts of an icon are and how they move. Made by tools/icon_set.py, shared with the website.
QtObject {
    readonly property var moves: IconSet.moves
    readonly property var still: ({ x: 0, y: 0, r: 0, w: 1, h: 1, o: 1 })
    function parts(name) { return IconSet.icons[name] ?? [] }
    function whole(step) { return { x: step.x ?? 0, y: step.y ?? 0, r: step.r ?? 0, w: step.s ?? step.w ?? 1, h: step.s ?? step.h ?? 1, o: step.o ?? 1 } }
    // Where a part is at a moment between 0 and 1.
    function moment(steps, at) {
        const times = Object.keys(steps).map(Number).sort((a, b) => a - b)
        const all = times.map(time => [time, whole(steps[time])])
        if (times[0] !== 0) all.unshift([0, still])
        if (times[times.length - 1] !== 1) all.push([1, still])
        let n = 1
        while (n < all.length - 1 && all[n][0] < at) n++
        const [from, a] = all[n - 1], [to, b] = all[n]
        const t = Math.max(0, Math.min(1, (at - from) / (to - from || 1))), k = t * t * (3 - 2 * t), now = {}
        for (const key in still) now[key] = a[key] + (b[key] - a[key]) * k
        return now
    }
}
