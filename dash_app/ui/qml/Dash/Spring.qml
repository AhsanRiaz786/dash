import QtQuick

// How everything that glides moves: quick, with a small give at the end. Icons are livelier.
SpringAnimation {
    property bool lively: false
    spring: lively ? 5 : 4.6
    damping: lively ? 0.27 : Theme.c.soft_ ? 0.34 : 0.43
    mass: lively ? 0.62 : 0.7
}
