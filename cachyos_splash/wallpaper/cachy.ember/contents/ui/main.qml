// Ember wallpaper: the glass C in a dark void. Each time it appears (lock screen, login screen)
// its glow dials up from nothing, then holds on the last frame.
import QtQuick
import org.kde.plasma.plasmoid

WallpaperItem {
    id: root

    readonly property int frames: 40        // ../images/ember-000.png .. ember-039.png
    property real pos: 0                    // 0 .. frames - 1, fractional while fading
    readonly property int base: Math.min(Math.floor(pos), frames - 1)

    function frameUrl(i) {
        return Qt.resolvedUrl("../images/ember-" + String(Math.min(i, frames - 1)).padStart(3, "0") + ".png")
    }

    Rectangle {
        anchors.fill: parent
        color: "#020203"                    // the frames' own near-black
    }

    Item {
        id: logo
        anchors.centerIn: parent
        width: Math.round(Math.min(root.width, root.height) * 0.62)
        height: width
        // Blend both frames before dimming, or the overlap brightens once per frame.
        layer.enabled: true
        opacity: 0.72                       // held below full glow so the clock and buttons over it stay readable

        Image {                             // current frame
            anchors.fill: parent
            source: root.frameUrl(root.base)
            asynchronous: false
            smooth: true
            mipmap: true
        }
        Image {                             // next frame, fading in over it
            anchors.fill: parent
            source: root.frameUrl(root.base + 1)
            opacity: root.pos - root.base
            asynchronous: false
            smooth: true
            mipmap: true
        }
    }

    SequentialAnimation {
        running: true
        PauseAnimation { duration: 250 }
        NumberAnimation { target: root; property: "pos"; from: 0; to: root.frames - 1; duration: 2600 }
    }
}
