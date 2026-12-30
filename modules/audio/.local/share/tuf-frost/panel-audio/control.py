#!/usr/bin/env python3
"""Selector de salida para TUF Frost y Lucid 1.21.2. No usa sudo."""
import argparse, fcntl, json, os, re, shutil, socket, subprocess, sys, tempfile, time
from pathlib import Path
HOME=Path.home()
CFG=Path(os.environ.get("XDG_CONFIG_HOME") or HOME/".config")
DATA=Path(os.environ.get("XDG_DATA_HOME") or HOME/".local/share")
STATE=Path(os.environ.get("XDG_STATE_HOME") or HOME/".local/state")/"tuf-frost/panel-audio"
QS=CFG/"quickshell"
PANEL=QS/"lucidbar/System.qml"
WIDGET=PANEL.with_name("TufAudio.qml")
HELPER=DATA/"tuf-frost/panel-audio/control.py"
PRESETS=DATA/"easyeffects/output"
SOCK=Path(os.environ.get("XDG_RUNTIME_DIR") or f"/run/user/{os.getuid()}")/"EasyEffectsServer"
SAVE=STATE/"System.qml.original"
META=STATE/"panel.json"
LABELS={"mix":"Juego + música","game":"Juegos","film":"Cine","music":"Música","night":"Noche","flat":"Sin efectos"}
NAMES={"mix":"TUF-Frost-Gaming-Music","game":"TUF Frost - Gaming","film":"TUF Frost - Cinema","music":"TUF Frost - Music","night":"TUF Frost - Night","flat":"TUF Frost - Plano"}
MARK="// TUF_FROST_AUDIO_PANEL_v1"
QML=r'''import QtQuick
import qs
import qs.lucidui
import Quickshell.Io

Item {
    id: bar
    property var host: null
    property bool opened: false
    property string chosen: ""
    property string caption: "Elegir perfil"
    property string failure: ""
    property bool saving: false
    readonly property bool live: !!host && host.expanded && !host.inSubView
    readonly property bool activeMic: !!host && !host.micMuted
    readonly property int unit: Theme.dp(62)
    readonly property int gap: Theme.dp(8)
    readonly property var catalog: [
        ["mix","Juego + música","headphones"],["game","Juegos","sports_esports"],
        ["film","Cine","movie"],["music","Música","music_note"],
        ["night","Noche","bedtime"],["flat","Sin efectos","volume_up"]
    ]
    implicitHeight: unit + (opened ? gap + options.height : 0)
    height: implicitHeight
    onLiveChanged: {
        if (live) bar.request("status")
        else bar.opened = false
    }
    function request(id) {
        if (job.running) return
        failure = ""
        saving = id !== "status"
        job.command = ["python3", __HELPER__, "--accion", id]
        job.running = true
    }
    function receive(text) {
        try {
            const obj = JSON.parse(text)
            if (obj.error) { failure = obj.error; return }
            chosen = obj.key || ""
            caption = obj.name || "Elegir perfil"
            if (saving) opened = false
        } catch (e) { failure = "Comprueba el instalador" }
        finally { saving = false }
    }
    Process {
        id: job
        stdout: StdioCollector {
            onStreamFinished: bar.receive(this.text)
        }
        onExited: (code) => { if (code !== 0) { bar.saving=false; bar.failure="Revisa el estado del panel" } }
    }
    component Tap: Rectangle {
        id: btn
        property string hint
        property color normal: Theme.surfaceHigh
        property color over: Theme.surfaceHighest
        signal fired()
        radius: Theme.shapeLgInc
        color: hit.containsMouse ? over : normal
        opacity: enabled ? (hit.pressed ? 0.79 : 1) : 0.6
        activeFocusOnTab:true
        border.width:activeFocus?2:0
        border.color:Theme.primary
        Keys.onReturnPressed:fired()
        Keys.onEnterPressed:fired()
        Keys.onSpacePressed:fired()
        Accessible.role:Accessible.Button
        Accessible.name:hint
        Accessible.onPressAction:if(enabled)fired()
        MouseArea {
            id:hit
            anchors.fill:parent;hoverEnabled:true
            cursorShape:Qt.PointingHandCursor
            onClicked:btn.fired()
        }
    }
    component Label:Text {
        font.family:Theme.fontFamily
        font.pixelSize:Theme.fontTitle
        color:Theme.text
        textFormat:Text.PlainText
        elide:Text.ElideRight
        verticalAlignment:Text.AlignVCenter
    }
    Tap {
        id:mic
        width:bar.unit;height:bar.unit
        enabled:!!bar.host && !!bar.host.source && !!bar.host.source.audio
        normal:bar.activeMic ? Theme.primary : Theme.surfaceHighest
        over:bar.activeMic ? Theme.accentHover : Theme.bgBright
        hint:bar.activeMic?"Silenciar micrófono":"Activar micrófono"
        onFired:bar.host.tileAct("mic")
        Icon {
            anchors.horizontalCenter:parent.horizontalCenter
            y:Theme.dp(10);size:Theme.dp(22)
            name:bar.activeMic?"mic":"mic_off"
            color:bar.activeMic?Theme.fgPrimary:Theme.text
        }
        Label {
            anchors.horizontalCenter:parent.horizontalCenter
            y:Theme.dp(33);height:Theme.dp(20)
            text:"Mic";font.pixelSize:Theme.fontBody
            font.weight:Font.Medium
            color:bar.activeMic?Theme.fgPrimary:Theme.text
        }
    }
    Tap {
        id:selector
        x:mic.width+bar.gap
        width:Math.max(0,bar.width-x);height:bar.unit
        hint:"Perfil de audio, "+bar.caption
        onFired:{
            bar.opened=!bar.opened
            if (bar.opened) bar.request("status")
        }
        Rectangle {
            x:Theme.dp(10);anchors.verticalCenter:parent.verticalCenter
            width:Theme.dp(40);height:width;radius:width/2
            color:Theme.alpha(Theme.primary,.15)
            Icon {anchors.centerIn:parent;name:"graphic_eq";color:Theme.primary;size:Theme.dp(23)}
        }
        Label {
            x:Theme.dp(61);width:parent.width-x-Theme.dp(34)
            y:Theme.dp(9);height:Theme.dp(19)
            font.pixelSize:Theme.fontBody;color:Theme.subtext
            text:"Perfil de audio"
        }
        Label {
            x:Theme.dp(61);width:parent.width-x-Theme.dp(34)
            y:Theme.dp(27);height:Theme.dp(26)
            font.pixelSize:Theme.fontHeadline; font.weight:Font.DemiBold
            text:bar.failure || (bar.saving?"Aplicando…":bar.caption)
        }
        Icon {
            anchors.right:parent.right;anchors.rightMargin:Theme.dp(10)
            anchors.verticalCenter:parent.verticalCenter
            name:"expand_more";size:Theme.dp(21);color:Theme.subtext
            rotation:bar.opened?180:0
        }
    }
    Grid {
        id:options
        visible:bar.opened
        y:bar.unit+bar.gap
        columns:2; spacing:Theme.dp(6)
        Repeater {
            model:bar.catalog
            Tap {
                id:pick
                required property var modelData
                readonly property bool selected:bar.chosen===modelData[0]
                hint:modelData[1]
                width:Math.floor((bar.width-options.spacing)/2);height:Theme.dp(39)
                radius:Theme.dp(14)
                normal:pick.selected?Theme.primary:Theme.surfaceHigh
                over:pick.selected?Theme.accentHover:Theme.surfaceHighest
                enabled:!job.running
                onFired:bar.request(modelData[0])
                Icon {
                    x:Theme.dp(12);size:Theme.dp(18)
                    anchors.verticalCenter:parent.verticalCenter
                    color:pick.selected?Theme.fgPrimary:Theme.primary
                    name:pick.selected?"check":pick.modelData[2]
                }
                Label {
                    x:Theme.dp(37);width:parent.width-x-Theme.dp(6);height:parent.height
                    font.pixelSize:Theme.fontTitle; font.weight:Font.Medium
                    color:pick.selected?Theme.fgPrimary:Theme.text
                    text:pick.modelData[1]
                }
            }
        }
    }
}
'''
PACK={'game': {'output': {'blocklist': ['Spotify', 'spotify', 'Spotifast', 'spotifast', 'mpv', 'MPV'], 'plugins_order': ['equalizer#0'], 'equalizer#0': {'bypass': False, 'input-gain': -3.8, 'output-gain': 0.0, 'mode': 'IIR', 'decramp': 'Off', 'split-channels': False, 'balance': 0.0, 'pitch-left': 0.0, 'pitch-right': 0.0, 'num-bands': 8, 'left': {'band0': {'type': 'Lo-shelf', 'mode': 'RLC (BT)', 'slope': 'x1', 'solo': False, 'mute': False, 'gain': -3.0, 'frequency': 90.0, 'q': 0.71, 'width': 4.0}, 'band1': {'type': 'Bell', 'mode': 'RLC (BT)', 'slope': 'x1', 'solo': False, 'mute': False, 'gain': -1.6, 'frequency': 170.0, 'q': 1.05, 'width': 4.0}, 'band2': {'type': 'Bell', 'mode': 'RLC (BT)', 'slope': 'x1', 'solo': False, 'mute': False, 'gain': -1.1, 'frequency': 340.0, 'q': 1.05, 'width': 4.0}, 'band3': {'type': 'Bell', 'mode': 'RLC (BT)', 'slope': 'x1', 'solo': False, 'mute': False, 'gain': 0.0, 'frequency': 680.0, 'q': 1.05, 'width': 4.0}, 'band4': {'type': 'Bell', 'mode': 'RLC (BT)', 'slope': 'x1', 'solo': False, 'mute': False, 'gain': 1.1, 'frequency': 1400.0, 'q': 1.05, 'width': 4.0}, 'band5': {'type': 'Bell', 'mode': 'RLC (BT)', 'slope': 'x1', 'solo': False, 'mute': False, 'gain': 1.8, 'frequency': 2800.0, 'q': 1.05, 'width': 4.0}, 'band6': {'type': 'Bell', 'mode': 'RLC (BT)', 'slope': 'x1', 'solo': False, 'mute': False, 'gain': 0.5, 'frequency': 5500.0, 'q': 1.05, 'width': 4.0}, 'band7': {'type': 'Hi-shelf', 'mode': 'RLC (BT)', 'slope': 'x1', 'solo': False, 'mute': False, 'gain': -0.4, 'frequency': 9800.0, 'q': 0.71, 'width': 4.0}}, 'right': {'band0': {'type': 'Lo-shelf', 'mode': 'RLC (BT)', 'slope': 'x1', 'solo': False, 'mute': False, 'gain': -3.0, 'frequency': 90.0, 'q': 0.71, 'width': 4.0}, 'band1': {'type': 'Bell', 'mode': 'RLC (BT)', 'slope': 'x1', 'solo': False, 'mute': False, 'gain': -1.6, 'frequency': 170.0, 'q': 1.05, 'width': 4.0}, 'band2': {'type': 'Bell', 'mode': 'RLC (BT)', 'slope': 'x1', 'solo': False, 'mute': False, 'gain': -1.1, 'frequency': 340.0, 'q': 1.05, 'width': 4.0}, 'band3': {'type': 'Bell', 'mode': 'RLC (BT)', 'slope': 'x1', 'solo': False, 'mute': False, 'gain': 0.0, 'frequency': 680.0, 'q': 1.05, 'width': 4.0}, 'band4': {'type': 'Bell', 'mode': 'RLC (BT)', 'slope': 'x1', 'solo': False, 'mute': False, 'gain': 1.1, 'frequency': 1400.0, 'q': 1.05, 'width': 4.0}, 'band5': {'type': 'Bell', 'mode': 'RLC (BT)', 'slope': 'x1', 'solo': False, 'mute': False, 'gain': 1.8, 'frequency': 2800.0, 'q': 1.05, 'width': 4.0}, 'band6': {'type': 'Bell', 'mode': 'RLC (BT)', 'slope': 'x1', 'solo': False, 'mute': False, 'gain': 0.5, 'frequency': 5500.0, 'q': 1.05, 'width': 4.0}, 'band7': {'type': 'Hi-shelf', 'mode': 'RLC (BT)', 'slope': 'x1', 'solo': False, 'mute': False, 'gain': -0.4, 'frequency': 9800.0, 'q': 0.71, 'width': 4.0}}}}}, 'music': {'output': {'blocklist': ['Spotify', 'spotify', 'Spotifast', 'spotifast', 'mpv', 'MPV'], 'plugins_order': ['equalizer#0'], 'equalizer#0': {'bypass': False, 'input-gain': -2.3, 'output-gain': 0.0, 'mode': 'IIR', 'decramp': 'Off', 'split-channels': False, 'balance': 0.0, 'pitch-left': 0.0, 'pitch-right': 0.0, 'num-bands': 8, 'left': {'band0': {'type': 'Lo-shelf', 'mode': 'RLC (BT)', 'slope': 'x1', 'solo': False, 'mute': False, 'gain': -0.8, 'frequency': 90.0, 'q': 0.71, 'width': 4.0}, 'band1': {'type': 'Bell', 'mode': 'RLC (BT)', 'slope': 'x1', 'solo': False, 'mute': False, 'gain': 0.4, 'frequency': 170.0, 'q': 1.05, 'width': 4.0}, 'band2': {'type': 'Bell', 'mode': 'RLC (BT)', 'slope': 'x1', 'solo': False, 'mute': False, 'gain': -0.7, 'frequency': 340.0, 'q': 1.05, 'width': 4.0}, 'band3': {'type': 'Bell', 'mode': 'RLC (BT)', 'slope': 'x1', 'solo': False, 'mute': False, 'gain': 0.0, 'frequency': 680.0, 'q': 1.05, 'width': 4.0}, 'band4': {'type': 'Bell', 'mode': 'RLC (BT)', 'slope': 'x1', 'solo': False, 'mute': False, 'gain': 0.4, 'frequency': 1400.0, 'q': 1.05, 'width': 4.0}, 'band5': {'type': 'Bell', 'mode': 'RLC (BT)', 'slope': 'x1', 'solo': False, 'mute': False, 'gain': 0.3, 'frequency': 2800.0, 'q': 1.05, 'width': 4.0}, 'band6': {'type': 'Bell', 'mode': 'RLC (BT)', 'slope': 'x1', 'solo': False, 'mute': False, 'gain': -0.2, 'frequency': 5500.0, 'q': 1.05, 'width': 4.0}, 'band7': {'type': 'Hi-shelf', 'mode': 'RLC (BT)', 'slope': 'x1', 'solo': False, 'mute': False, 'gain': 0.6, 'frequency': 9800.0, 'q': 0.71, 'width': 4.0}}, 'right': {'band0': {'type': 'Lo-shelf', 'mode': 'RLC (BT)', 'slope': 'x1', 'solo': False, 'mute': False, 'gain': -0.8, 'frequency': 90.0, 'q': 0.71, 'width': 4.0}, 'band1': {'type': 'Bell', 'mode': 'RLC (BT)', 'slope': 'x1', 'solo': False, 'mute': False, 'gain': 0.4, 'frequency': 170.0, 'q': 1.05, 'width': 4.0}, 'band2': {'type': 'Bell', 'mode': 'RLC (BT)', 'slope': 'x1', 'solo': False, 'mute': False, 'gain': -0.7, 'frequency': 340.0, 'q': 1.05, 'width': 4.0}, 'band3': {'type': 'Bell', 'mode': 'RLC (BT)', 'slope': 'x1', 'solo': False, 'mute': False, 'gain': 0.0, 'frequency': 680.0, 'q': 1.05, 'width': 4.0}, 'band4': {'type': 'Bell', 'mode': 'RLC (BT)', 'slope': 'x1', 'solo': False, 'mute': False, 'gain': 0.4, 'frequency': 1400.0, 'q': 1.05, 'width': 4.0}, 'band5': {'type': 'Bell', 'mode': 'RLC (BT)', 'slope': 'x1', 'solo': False, 'mute': False, 'gain': 0.3, 'frequency': 2800.0, 'q': 1.05, 'width': 4.0}, 'band6': {'type': 'Bell', 'mode': 'RLC (BT)', 'slope': 'x1', 'solo': False, 'mute': False, 'gain': -0.2, 'frequency': 5500.0, 'q': 1.05, 'width': 4.0}, 'band7': {'type': 'Hi-shelf', 'mode': 'RLC (BT)', 'slope': 'x1', 'solo': False, 'mute': False, 'gain': 0.6, 'frequency': 9800.0, 'q': 0.71, 'width': 4.0}}}}}, 'film': {'output': {'blocklist': ['Spotify', 'spotify', 'Spotifast', 'spotifast', 'mpv', 'MPV'], 'plugins_order': ['equalizer#0', 'compressor#0'], 'equalizer#0': {'bypass': False, 'input-gain': -3.6, 'output-gain': 0.0, 'mode': 'IIR', 'decramp': 'Off', 'split-channels': False, 'balance': 0.0, 'pitch-left': 0.0, 'pitch-right': 0.0, 'num-bands': 8, 'left': {'band0': {'type': 'Lo-shelf', 'mode': 'RLC (BT)', 'slope': 'x1', 'solo': False, 'mute': False, 'gain': -1.8, 'frequency': 90.0, 'q': 0.71, 'width': 4.0}, 'band1': {'type': 'Bell', 'mode': 'RLC (BT)', 'slope': 'x1', 'solo': False, 'mute': False, 'gain': 0.5, 'frequency': 170.0, 'q': 1.05, 'width': 4.0}, 'band2': {'type': 'Bell', 'mode': 'RLC (BT)', 'slope': 'x1', 'solo': False, 'mute': False, 'gain': -1.5, 'frequency': 340.0, 'q': 1.05, 'width': 4.0}, 'band3': {'type': 'Bell', 'mode': 'RLC (BT)', 'slope': 'x1', 'solo': False, 'mute': False, 'gain': -0.3, 'frequency': 680.0, 'q': 1.05, 'width': 4.0}, 'band4': {'type': 'Bell', 'mode': 'RLC (BT)', 'slope': 'x1', 'solo': False, 'mute': False, 'gain': 1.2, 'frequency': 1400.0, 'q': 1.05, 'width': 4.0}, 'band5': {'type': 'Bell', 'mode': 'RLC (BT)', 'slope': 'x1', 'solo': False, 'mute': False, 'gain': 1.6, 'frequency': 2800.0, 'q': 1.05, 'width': 4.0}, 'band6': {'type': 'Bell', 'mode': 'RLC (BT)', 'slope': 'x1', 'solo': False, 'mute': False, 'gain': 0.2, 'frequency': 5500.0, 'q': 1.05, 'width': 4.0}, 'band7': {'type': 'Hi-shelf', 'mode': 'RLC (BT)', 'slope': 'x1', 'solo': False, 'mute': False, 'gain': -0.3, 'frequency': 9800.0, 'q': 0.71, 'width': 4.0}}, 'right': {'band0': {'type': 'Lo-shelf', 'mode': 'RLC (BT)', 'slope': 'x1', 'solo': False, 'mute': False, 'gain': -1.8, 'frequency': 90.0, 'q': 0.71, 'width': 4.0}, 'band1': {'type': 'Bell', 'mode': 'RLC (BT)', 'slope': 'x1', 'solo': False, 'mute': False, 'gain': 0.5, 'frequency': 170.0, 'q': 1.05, 'width': 4.0}, 'band2': {'type': 'Bell', 'mode': 'RLC (BT)', 'slope': 'x1', 'solo': False, 'mute': False, 'gain': -1.5, 'frequency': 340.0, 'q': 1.05, 'width': 4.0}, 'band3': {'type': 'Bell', 'mode': 'RLC (BT)', 'slope': 'x1', 'solo': False, 'mute': False, 'gain': -0.3, 'frequency': 680.0, 'q': 1.05, 'width': 4.0}, 'band4': {'type': 'Bell', 'mode': 'RLC (BT)', 'slope': 'x1', 'solo': False, 'mute': False, 'gain': 1.2, 'frequency': 1400.0, 'q': 1.05, 'width': 4.0}, 'band5': {'type': 'Bell', 'mode': 'RLC (BT)', 'slope': 'x1', 'solo': False, 'mute': False, 'gain': 1.6, 'frequency': 2800.0, 'q': 1.05, 'width': 4.0}, 'band6': {'type': 'Bell', 'mode': 'RLC (BT)', 'slope': 'x1', 'solo': False, 'mute': False, 'gain': 0.2, 'frequency': 5500.0, 'q': 1.05, 'width': 4.0}, 'band7': {'type': 'Hi-shelf', 'mode': 'RLC (BT)', 'slope': 'x1', 'solo': False, 'mute': False, 'gain': -0.3, 'frequency': 9800.0, 'q': 0.71, 'width': 4.0}}}, 'compressor#0': {'bypass': False, 'input-gain': 0.0, 'output-gain': 0.0, 'dry': -80.01, 'wet': 0.0, 'mode': 'Downward', 'attack': 20.0, 'release': 230.0, 'release-threshold': -80.01, 'threshold': -18.0, 'ratio': 1.65, 'knee': -6.0, 'makeup': 0.0, 'boost-threshold': -72.0, 'boost-amount': 6.0, 'stereo-split': False, 'sidechain': {'type': 'Feed-forward', 'mode': 'RMS', 'source': 'Max', 'stereo-split-source': 'Left/Right', 'preamp': 0.0, 'reactivity': 10.0, 'lookahead': 0.0}, 'hpf-mode': 'Off', 'hpf-frequency': 10.0, 'lpf-mode': 'Off', 'lpf-frequency': 20000.0, 'sidechain-to-link': -80.01, 'sidechain-to-input': -80.01, 'link-to-sidechain': -80.01, 'link-to-input': -80.01, 'input-to-sidechain': -80.01, 'input-to-link': -80.01}}}, 'night': {'output': {'blocklist': ['Spotify', 'spotify', 'Spotifast', 'spotifast', 'mpv', 'MPV'], 'plugins_order': ['equalizer#0', 'compressor#0'], 'equalizer#0': {'bypass': False, 'input-gain': -4.5, 'output-gain': 0.0, 'mode': 'IIR', 'decramp': 'Off', 'split-channels': False, 'balance': 0.0, 'pitch-left': 0.0, 'pitch-right': 0.0, 'num-bands': 8, 'left': {'band0': {'type': 'Lo-shelf', 'mode': 'RLC (BT)', 'slope': 'x1', 'solo': False, 'mute': False, 'gain': -5.5, 'frequency': 90.0, 'q': 0.71, 'width': 4.0}, 'band1': {'type': 'Bell', 'mode': 'RLC (BT)', 'slope': 'x1', 'solo': False, 'mute': False, 'gain': -2.8, 'frequency': 170.0, 'q': 1.05, 'width': 4.0}, 'band2': {'type': 'Bell', 'mode': 'RLC (BT)', 'slope': 'x1', 'solo': False, 'mute': False, 'gain': -1.0, 'frequency': 340.0, 'q': 1.05, 'width': 4.0}, 'band3': {'type': 'Bell', 'mode': 'RLC (BT)', 'slope': 'x1', 'solo': False, 'mute': False, 'gain': 0.3, 'frequency': 680.0, 'q': 1.05, 'width': 4.0}, 'band4': {'type': 'Bell', 'mode': 'RLC (BT)', 'slope': 'x1', 'solo': False, 'mute': False, 'gain': 1.3, 'frequency': 1400.0, 'q': 1.05, 'width': 4.0}, 'band5': {'type': 'Bell', 'mode': 'RLC (BT)', 'slope': 'x1', 'solo': False, 'mute': False, 'gain': 0.9, 'frequency': 2800.0, 'q': 1.05, 'width': 4.0}, 'band6': {'type': 'Bell', 'mode': 'RLC (BT)', 'slope': 'x1', 'solo': False, 'mute': False, 'gain': -0.8, 'frequency': 5500.0, 'q': 1.05, 'width': 4.0}, 'band7': {'type': 'Hi-shelf', 'mode': 'RLC (BT)', 'slope': 'x1', 'solo': False, 'mute': False, 'gain': -2.3, 'frequency': 9800.0, 'q': 0.71, 'width': 4.0}}, 'right': {'band0': {'type': 'Lo-shelf', 'mode': 'RLC (BT)', 'slope': 'x1', 'solo': False, 'mute': False, 'gain': -5.5, 'frequency': 90.0, 'q': 0.71, 'width': 4.0}, 'band1': {'type': 'Bell', 'mode': 'RLC (BT)', 'slope': 'x1', 'solo': False, 'mute': False, 'gain': -2.8, 'frequency': 170.0, 'q': 1.05, 'width': 4.0}, 'band2': {'type': 'Bell', 'mode': 'RLC (BT)', 'slope': 'x1', 'solo': False, 'mute': False, 'gain': -1.0, 'frequency': 340.0, 'q': 1.05, 'width': 4.0}, 'band3': {'type': 'Bell', 'mode': 'RLC (BT)', 'slope': 'x1', 'solo': False, 'mute': False, 'gain': 0.3, 'frequency': 680.0, 'q': 1.05, 'width': 4.0}, 'band4': {'type': 'Bell', 'mode': 'RLC (BT)', 'slope': 'x1', 'solo': False, 'mute': False, 'gain': 1.3, 'frequency': 1400.0, 'q': 1.05, 'width': 4.0}, 'band5': {'type': 'Bell', 'mode': 'RLC (BT)', 'slope': 'x1', 'solo': False, 'mute': False, 'gain': 0.9, 'frequency': 2800.0, 'q': 1.05, 'width': 4.0}, 'band6': {'type': 'Bell', 'mode': 'RLC (BT)', 'slope': 'x1', 'solo': False, 'mute': False, 'gain': -0.8, 'frequency': 5500.0, 'q': 1.05, 'width': 4.0}, 'band7': {'type': 'Hi-shelf', 'mode': 'RLC (BT)', 'slope': 'x1', 'solo': False, 'mute': False, 'gain': -2.3, 'frequency': 9800.0, 'q': 0.71, 'width': 4.0}}}, 'compressor#0': {'bypass': False, 'input-gain': 0.0, 'output-gain': 0.0, 'dry': -80.01, 'wet': 0.0, 'mode': 'Downward', 'attack': 7.0, 'release': 270.0, 'release-threshold': -80.01, 'threshold': -25.0, 'ratio': 3.2, 'knee': -6.0, 'makeup': 0.0, 'boost-threshold': -72.0, 'boost-amount': 6.0, 'stereo-split': False, 'sidechain': {'type': 'Feed-forward', 'mode': 'RMS', 'source': 'Max', 'stereo-split-source': 'Left/Right', 'preamp': 0.0, 'reactivity': 10.0, 'lookahead': 0.0}, 'hpf-mode': 'Off', 'hpf-frequency': 10.0, 'lpf-mode': 'Off', 'lpf-frequency': 20000.0, 'sidechain-to-link': -80.01, 'sidechain-to-input': -80.01, 'link-to-sidechain': -80.01, 'link-to-input': -80.01, 'input-to-sidechain': -80.01, 'input-to-link': -80.01}}}, 'mix': {'output': {'plugins_order': ['equalizer#0', 'compressor#0'], 'blocklist': ['Spotify', 'spotify', 'Spotifast', 'spotifast', 'Spotifast Soloist', 'Spotifast Soloist processing', 'mpv', 'MPV', 'Discord', 'discord', 'discord-phoenix', 'Discord Phoenix', 'VLC media player', 'vlc'], 'equalizer#0': {'bypass': False, 'input-gain': -3.5, 'output-gain': 0.0, 'mode': 'IIR', 'decramp': 'Off', 'split-channels': False, 'balance': 0.0, 'pitch-left': 0.0, 'pitch-right': 0.0, 'num-bands': 8, 'left': {'band0': {'type': 'Lo-shelf', 'mode': 'RLC (BT)', 'slope': 'x1', 'solo': False, 'mute': False, 'gain': -3.2, 'frequency': 100.0, 'q': 0.71, 'width': 4.0}, 'band1': {'type': 'Bell', 'mode': 'RLC (BT)', 'slope': 'x1', 'solo': False, 'mute': False, 'gain': -1.6, 'frequency': 220.0, 'q': 1.05, 'width': 4.0}, 'band2': {'type': 'Bell', 'mode': 'RLC (BT)', 'slope': 'x1', 'solo': False, 'mute': False, 'gain': -0.6, 'frequency': 410.0, 'q': 1.05, 'width': 4.0}, 'band3': {'type': 'Bell', 'mode': 'RLC (BT)', 'slope': 'x1', 'solo': False, 'mute': False, 'gain': 0.3, 'frequency': 850.0, 'q': 1.05, 'width': 4.0}, 'band4': {'type': 'Bell', 'mode': 'RLC (BT)', 'slope': 'x1', 'solo': False, 'mute': False, 'gain': 1.3, 'frequency': 1650.0, 'q': 1.05, 'width': 4.0}, 'band5': {'type': 'Bell', 'mode': 'RLC (BT)', 'slope': 'x1', 'solo': False, 'mute': False, 'gain': 1.6, 'frequency': 3050.0, 'q': 1.05, 'width': 4.0}, 'band6': {'type': 'Bell', 'mode': 'RLC (BT)', 'slope': 'x1', 'solo': False, 'mute': False, 'gain': 0.45, 'frequency': 5500.0, 'q': 1.05, 'width': 4.0}, 'band7': {'type': 'Hi-shelf', 'mode': 'RLC (BT)', 'slope': 'x1', 'solo': False, 'mute': False, 'gain': -0.8, 'frequency': 9600.0, 'q': 0.71, 'width': 4.0}}, 'right': {'band0': {'type': 'Lo-shelf', 'mode': 'RLC (BT)', 'slope': 'x1', 'solo': False, 'mute': False, 'gain': -3.2, 'frequency': 100.0, 'q': 0.71, 'width': 4.0}, 'band1': {'type': 'Bell', 'mode': 'RLC (BT)', 'slope': 'x1', 'solo': False, 'mute': False, 'gain': -1.6, 'frequency': 220.0, 'q': 1.05, 'width': 4.0}, 'band2': {'type': 'Bell', 'mode': 'RLC (BT)', 'slope': 'x1', 'solo': False, 'mute': False, 'gain': -0.6, 'frequency': 410.0, 'q': 1.05, 'width': 4.0}, 'band3': {'type': 'Bell', 'mode': 'RLC (BT)', 'slope': 'x1', 'solo': False, 'mute': False, 'gain': 0.3, 'frequency': 850.0, 'q': 1.05, 'width': 4.0}, 'band4': {'type': 'Bell', 'mode': 'RLC (BT)', 'slope': 'x1', 'solo': False, 'mute': False, 'gain': 1.3, 'frequency': 1650.0, 'q': 1.05, 'width': 4.0}, 'band5': {'type': 'Bell', 'mode': 'RLC (BT)', 'slope': 'x1', 'solo': False, 'mute': False, 'gain': 1.6, 'frequency': 3050.0, 'q': 1.05, 'width': 4.0}, 'band6': {'type': 'Bell', 'mode': 'RLC (BT)', 'slope': 'x1', 'solo': False, 'mute': False, 'gain': 0.45, 'frequency': 5500.0, 'q': 1.05, 'width': 4.0}, 'band7': {'type': 'Hi-shelf', 'mode': 'RLC (BT)', 'slope': 'x1', 'solo': False, 'mute': False, 'gain': -0.8, 'frequency': 9600.0, 'q': 0.71, 'width': 4.0}}}, 'compressor#0': {'bypass': False, 'input-gain': 0.0, 'output-gain': 0.0, 'dry': -80.01, 'wet': 0.0, 'mode': 'Downward', 'attack': 6.0, 'release': 145.0, 'release-threshold': -80.01, 'threshold': -16.0, 'ratio': 2.1, 'knee': -5.0, 'makeup': 0.0, 'boost-threshold': -72.0, 'boost-amount': 6.0, 'stereo-split': False, 'sidechain': {'type': 'Feed-forward', 'mode': 'RMS', 'source': 'Max', 'stereo-split-source': 'Left/Right', 'preamp': 0.0, 'reactivity': 6.0, 'lookahead': 0.0}, 'hpf-mode': 'Off', 'hpf-frequency': 10.0, 'lpf-mode': 'Off', 'lpf-frequency': 20000.0, 'sidechain-to-link': -80.01, 'sidechain-to-input': -80.01, 'link-to-sidechain': -80.01, 'link-to-input': -80.01, 'input-to-sidechain': -80.01, 'input-to-link': -80.01}}}, 'flat': {'output': {'plugins_order': [], 'blocklist': ['Spotify', 'spotify', 'Spotifast', 'spotifast', 'mpv', 'MPV']}}}

def stop(msg):
    raise RuntimeError(msg)

def write(path,data):
    if path.is_symlink():stop(f'No se modifica un enlace · {path}')
    path.parent.mkdir(parents=True,exist_ok=True)
    with tempfile.NamedTemporaryFile(dir=path.parent,delete=False) as out:
        out.write(data)
        tmp=Path(out.name)
    try:
        tmp.chmod((path.stat().st_mode&0o777) if path.exists() else 0o600)
        os.replace(tmp,path)
    finally:tmp.unlink(missing_ok=True)

def exchange(command,reply=True):
    with socket.socket(socket.AF_UNIX,socket.SOCK_STREAM) as s:
        s.settimeout(1.3)
        s.connect(str(SOCK))
        s.sendall((command+'\n').encode())
        if not reply:return
        data=s.recv(4096)
        if not data:stop('Sin respuesta de EasyEffects')
        return data.decode('utf-8','replace').strip()

def current():
    return exchange('get_last_loaded_preset:output')

def online():
    if not SOCK.exists():return None
    try:return current()
    except (FileNotFoundError,ConnectionRefusedError):return None

def wake():
    if online() is not None:return
    exe=shutil.which('easyeffects')
    if not exe:stop('Falta EasyEffects RPM')
    with (STATE/'inicio.log').open('ab') as log:
        subprocess.Popen([exe,'--hide-window','--service-mode'],stdin=subprocess.DEVNULL,
                         stdout=log,stderr=log,cwd=HOME,start_new_session=True)
    for _ in range(60):
        time.sleep(.12)
        if online() is not None:return
    stop('EasyEffects no inició. Revisa inicio.log')

def control(key):
    if not META.exists():stop('Instala el panel primero')
    names=json.loads(META.read_text())['names']
    if key!='status':
        name=names[key]
        if not (PRESETS/(name+'.json')).is_file():stop('Falta el perfil. Reinstala el panel')
        wake()
        exchange('load_preset:output:'+name,False)
        for i in range(20):
            time.sleep(.09)
            if current()==name:break
        else:stop('No se pudo aplicar el perfil')
    name=online()
    if name is None:return dict(key='',name='Elegir perfil')
    selected=next((k for k,v in names.items() if v==name),'')
    bypass=exchange('get_global_bypass')=='1'
    title=LABELS.get(selected,name or 'Personalizado')
    return dict(key=selected,name=('Omitido · ' if bypass else '')+title,bypass=bypass)

def patch(src):
    if MARK in src:stop('Ya hay un selector TUF en el panel.')
    old='keys: root.blockPieces(modelData)'
    for anchor in [old,'return Prefs.systemBigTileKeys;','return Prefs.systemSmallTileKeys;',
                   'function tileAct(', 'id: blockRepeater','id: mainColumn']:
        if src.count(anchor)!=1:stop('Esta variante de Lucid difiere de la probada. No modifiqué el panel. Falta · '+anchor)
    if not all(x in src for x in ['root.micMuted','property bool inSubView','CcBlock {','case "mic":']):
        stop('Esta versión del panel no expone los controles esperados.')
    src=src.replace('return Prefs.systemBigTileKeys;','return ["wifi", "bluetooth"];')
    src=src.replace('return Prefs.systemSmallTileKeys;','return ["mic"];')
    pos=src.index(old)
    indent=src[src.rfind('\n',0,pos)+1:pos]
    if indent.strip():stop('Formato QML inesperado.')
    insert="""// TUF_FROST_AUDIO_PANEL_v1
readonly property bool tufReady: modelData === "tiles" && tufAudio.status === Loader.Ready && !!tufAudio.item
keys: tufReady ? [] : root.blockPieces(modelData)
implicitHeight: tufReady ? tufAudio.item.implicitHeight : natural + padY * 2
Loader {
    id: tufAudio
    active: !!parent && parent.modelData === "tiles"
    width: parent.width
    anchors.verticalCenter: parent.verticalCenter
    source: active ? "TufAudio.qml" : ""
    onLoaded: item.host = root
}"""
    return src.replace(old,insert.replace('\n','\n'+indent))

def old_exclusions():
    p=CFG/'easyeffects/db/easyeffectsrc'
    if not p.is_file():return []
    section=''
    for line in p.read_text(errors='replace').splitlines():
        if line.startswith('['):section=line.strip()
        elif section=='[StreamOutputs]' and line.startswith('blocklist='):
            return [t.replace('\\,',',') for t in re.split(r'(?<!\\),',line.partition('=')[2]) if t]
    return []

def profiles():
    names={}
    additions={}
    protected=old_exclusions()
    for key,name in NAMES.items():
        p=PRESETS/(name+'.json')
        if p.exists():
            v=json.loads(p.read_text())
            if not isinstance(v.get('output',{}).get('plugins_order'),list):
                stop(f'El preajuste {p.name} ya existe con otro formato. Se conserva sin cambios.')
            if key=='flat' and v['output']['plugins_order']:
                stop('Ya hay otro preajuste llamado TUF Frost - Plano.')
        else:
            v=json.loads(json.dumps(PACK[key]))
            old=v['output']['blocklist']
            v['output']['blocklist']=list(dict.fromkeys(protected+old))
            additions[p]=(json.dumps(v,indent=2,ensure_ascii=False)+'\n').encode()
        names[key]=name
    return names,additions

def render():
    return QML.replace('__HELPER__',json.dumps(str(HELPER))).encode()

def install():
    if not shutil.which('easyeffects'):stop('Falta el ejecutable easyeffects de Fedora.')
    if not PANEL.is_file() or PANEL.is_symlink():stop('No encontré el panel regular de Lucid en '+str(PANEL))
    if META.exists():
        if MARK not in PANEL.read_text():stop('Lucid cambió desde la instalación. Revisa --estado.')
        if WIDGET.read_bytes()!=render():stop('El componente instalado es diferente. Se conserva.')
        names,added=profiles()
        for p,b in added.items():write(p,b)
        print('Selector ya instalado. Perfiles repuestos ·',len(added))
        return
    if WIDGET.exists() or HELPER.exists() or SAVE.exists():
        stop('Existe otra copia del selector o del respaldo. No se reemplaza.')
    original=PANEL.read_bytes()
    revised=patch(original.decode()).encode()
    cc=(QS/'lucidcc/CcBlock.qml').read_text()
    if not all(k in cc for k in ['property real natural:', 'property real padY:', 'block.natural + block.padY * 2']):
        stop('La estructura de CcBlock cambió. No se modificó el panel.')
    pref=QS/'lucidprefs/prefs.json'
    if pref.is_file():
        try:opts=json.loads(pref.read_text())
        except ValueError:opts={}
        if isinstance(opts,dict):
            blocks=[b.strip() for b in str(opts.get('systemBlocks','sliders,bigtiles,tiles,media,gauges')).split(',')]
            if 'toggles' not in blocks and not {'tiles','bigtiles'}.issubset(blocks):
                stop('Activa los bloques de botones grandes y pequeños en Lucid antes de instalar.')
    names,added=profiles()
    metadata={'names':names,'created':[p.name for p in added]}
    files={SAVE:original,**added,HELPER:Path(__file__).read_bytes(),WIDGET:render(),
           META:json.dumps(metadata,indent=2).encode()}
    made=[]
    try:
        for p,b in files.items():
            if p.exists() or p.is_symlink():stop('Ya existe '+str(p))
            write(p,b);made.append(p)
        if PANEL.read_bytes()!=original:stop('Lucid cambió durante la instalación. Vuelve a intentarlo.')
        write(PANEL,revised)
    except BaseException:
        if PANEL.read_bytes()==original:
            for p in reversed(made):
                if p.read_bytes()==files[p]:p.unlink()
        raise
    print('Se instaló el selector. No se ha cambiado el perfil activo.')
    print('Se añadieron',len(added),'preajustes sin reemplazar los existentes.')
    print('Respaldo ·',SAVE)
    print('Abre el centro de control. Si no se actualizó, guarda tu trabajo y vuelve a iniciar sesión.')

def restore():
    if not META.is_file() or not SAVE.is_file():stop('No hay una instalación con respaldo.')
    original=SAVE.read_bytes()
    if PANEL.read_bytes()!=patch(original.decode()).encode():
        stop('El panel cambió después de instalar. No se sobrescribirá. Respaldo · '+str(SAVE))
    if WIDGET.read_bytes()!=render():stop('El selector fue modificado. Se conserva tu edición.')
    write(PANEL,original)
    WIDGET.unlink()
    if HELPER.is_file() and HELPER.read_bytes()==Path(__file__).read_bytes():HELPER.unlink()
    SAVE.unlink()
    META.unlink()
    print('Se restauró el panel. Se conservan los preajustes y el perfil actual de EasyEffects.')

def main():
    cli=argparse.ArgumentParser(description=__doc__)
    group=cli.add_mutually_exclusive_group()
    for name in ['instalar','estado','restaurar']:group.add_argument('--'+name,action='store_true')
    group.add_argument('--accion',choices=['status',*NAMES],help=argparse.SUPPRESS)
    group.add_argument('--perfil',choices=list(NAMES))
    a=cli.parse_args()
    try:
        if os.geteuid()==0:stop('Ejecuta este programa sin sudo.')
        STATE.mkdir(parents=True,exist_ok=True)
        with (STATE/'panel.lock').open('a') as lock:
            try:fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
            except BlockingIOError:stop('Hay otra operación en curso')
            if a.instalar:install()
            elif a.restaurar:restore()
            elif a.accion:print(json.dumps(control(a.accion)))
            elif a.perfil:print('Perfil de salida ·',control(a.perfil)['name'])
            else:
                print('Panel de Lucid ·',PANEL)
                print('Selector instalado ·',bool(META.exists() and WIDGET.exists() and PANEL.exists() and MARK in PANEL.read_text()))
                print('EasyEffects ·',shutil.which('easyeffects') or 'ausente')
                print('Perfil de salida ·',online() or 'sin perfil activo o sin iniciar')
                print('Ruta de perfiles ·',PRESETS)
                for key,n in NAMES.items():print('✓' if (PRESETS/(n+'.json')).is_file() else '·',LABELS[key])
                if SAVE.exists():print('Respaldo ·',SAVE)
    except (OSError,ValueError,KeyError,RuntimeError,subprocess.SubprocessError) as e:
        if a.accion:print(json.dumps({'error':str(e)}))
        else:sys.exit('Aviso · '+str(e))
if __name__=='__main__':main()
