#!/usr/bin/env python3
"""Preajustes de salida y migración del selector TUF Frost 1.0."""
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
            preserve=[x for x in protected if key not in ('speech','phones') or x.lower() not in ('mpv','vlc','vlc media player')]
            v['output']['blocklist']=list(dict.fromkeys(preserve+old))
            additions[p]=(json.dumps(v,indent=2,ensure_ascii=False)+'\n').encode()
        names[key]=name
    return names,additions

