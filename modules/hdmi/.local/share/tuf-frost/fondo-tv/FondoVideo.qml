// TUF Frost | Fondo TV v1.4
import QtQuick
import QtMultimedia
Item {
    id: viewport
    property string movieUrl: ""
    readonly property bool playingNow: movie.playbackState === MediaPlayer.PlayingState && movie.position > 0 && movie.error === MediaPlayer.NoError
    VideoOutput {
        id: screenVideo
        anchors.fill: parent
        fillMode: VideoOutput.PreserveAspectCrop
        visible: viewport.playingNow
    }
    MediaPlayer {
        id: movie
        videoOutput: screenVideo
        loops: MediaPlayer.Infinite
        source: viewport.movieUrl
        onSourceChanged: if (viewport.movieUrl) play()
        onErrorOccurred: console.warn("Fondo de video: " + errorString)
    }
}
