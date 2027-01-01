.pragma library
const profiles = {
  "tuf-miku": {
    "name": "Hatsune Miku",
    "slot": 0,
    "bg": "#09191e",
    "surface": "#102a30",
    "muted": "#abcdd0",
    "accent": "#77d9cc",
    "selected": "#184d4a",
    "rim": "#34615d",
    "ink": "#10252b",
    "on": "#053731",
    "rgb": "16,37,43",
    "art": "/Pictures/wallpapers/tuf-miku/miku-2.webp"
  },
  "tuf-asuka": {
    "name": "Asuka Langley",
    "slot": 1,
    "bg": "#1c1010",
    "surface": "#321c19",
    "muted": "#e3c3b1",
    "accent": "#ffac78",
    "selected": "#653323",
    "rim": "#784336",
    "ink": "#2b1715",
    "on": "#4c210b",
    "rgb": "43,23,21",
    "art": "/Pictures/wallpapers/tuf-asuka/asuka-2.webp"
  },
  "tuf-rei": {
    "name": "Rei Ayanami",
    "slot": 2,
    "bg": "#0f1423",
    "surface": "#1b243a",
    "muted": "#c1cce4",
    "accent": "#a8bcff",
    "selected": "#31436d",
    "rim": "#475982",
    "ink": "#192138",
    "on": "#142650",
    "rgb": "25,33,56",
    "art": "/Pictures/wallpapers/tuf-rei/rei-2.webp"
  }
}
function lookup(name) { return profiles[name] || null }
