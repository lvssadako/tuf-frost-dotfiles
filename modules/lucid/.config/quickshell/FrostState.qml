pragma Singleton
import QtQuick
import Quickshell
import Quickshell.Io

Singleton {
    id: cc
    property var snapshot: ({})
    property double tick: Date.now()
    readonly property bool ready: !!snapshot.time && tick/1000-snapshot.time < 24
    readonly property bool busy: ready && !!snapshot.busy
    readonly property string script: Quickshell.env("HOME") + "/.local/share/tuf-frost/control-2/frost.py"
    function send(k,v) { Quickshell.execDetached(["python3",script,k,String(v||"")]) }
    Process {
        id: server
        command: ["python3",cc.script,"daemon"]
        running: true
        onExited: retry.restart()
    }
    Timer { id:retry; interval:5000; onTriggered: server.running=true }
    Timer {
        interval:5500; running:true; repeat:true
        onTriggered:{ cc.tick=Date.now(); if(!cc.ready) stateFile.reload() }
    }
    FileView {
        id:stateFile
        path:Quickshell.env("XDG_RUNTIME_DIR")+"/tuf-cc2/estado.json"
        watchChanges:true
        printErrors:false
        onFileChanged:reload()
        onLoaded:{try {cc.snapshot=JSON.parse(text());cc.tick=Date.now()} catch(e) {}}
        onLoadFailed:cc.snapshot=({})
    }
}
