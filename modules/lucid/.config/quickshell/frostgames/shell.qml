import "FrostProfiles.js" as Profiles
import QtQuick
import QtQuick.Window
import QtCore as Core
import QtQuick.Controls.Basic as C
import Quickshell
import Quickshell.Io
import Quickshell.Widgets

ShellRoot {
    Window {
        id: win
        title: "TUF Frost · Games"
        visible: true
        visibility: Window.Maximized
        width: 1440; height: 900
        minimumWidth: 880; minimumHeight: 570
        color: ui.bg
        // Lucid reserves its own space on the monitor through layer-shell.
        // Leave that work area to Hyprland, including after a monitor change.
        function toggleSize() {
            if (visibility===Window.Maximized) showNormal()
            else showMaximized()
        }
        onClosing: Qt.quit()
        onActiveChanged: if (active && ui.ready && !job.running) ui.scan()
        IpcHandler {
            target: "frostGames"
            function openGame(appid: string): void {
                win.showMaximized()
                win.raise()
                win.requestActivate()
                ui.requested=appid
                ui.scan()
            }
        }
        FileView {
            path: Quickshell.env("HOME")+"/.cache/current_theme"
            watchChanges: true; printErrors:false
            onFileChanged: reload()
            onLoaded: ui.frostMode=text().trim()
            onLoadFailed: ui.frostMode=""
        }
        FileView {
            path: (Quickshell.env("XDG_RUNTIME_DIR") || "/tmp")+"/tuf-cc2/estado.json"
            watchChanges:true; printErrors:false
            onFileChanged: reload()
            onLoaded: { try { const state=JSON.parse(text()); const names={"Automático": "Automatic", "Juego": "Game", "Escritorio": "Desktop", "Música": "Music", "Streaming · salida actual": "Streaming · current output"}; if (typeof names[state.title] === "string") state.title=names[state.title]; ui.frost=state } catch(e) {} }
            onLoadFailed: ui.frost=({})
        }
        Process {
            id: job
            stdout: StdioCollector {
                onStreamFinished: {
                    try {
                        ui.update(JSON.parse(this.text))
                    } catch(e) {
                        console.warn(e)
                        ui.notice("Could not read the library. Scan again.")
                    }
                }
            }
            onExited: (code,status) => {
                if (code!==0) {ui.ready=true;ui.notice("Could not load games. Press F5.")}
                if (ui.pendingScan) {ui.pendingScan=false; Qt.callLater(ui.scan)}
            }
        }
        Timer { interval:60000; running:win.active; repeat:true; onTriggered:if(!job.running) ui.scan() }
        Core.Settings {
            id: layoutPrefs
            location: "file://"+(Quickshell.env("XDG_STATE_HOME") || Quickshell.env("HOME")+"/.local/state")+"/tuf-frost/gaming/view.ini"
            property int coverColumns: 8
            property bool collapseGlobal: false
            property bool collapseTeto: true
            property bool collapseMiku: true
            property bool collapseAsuka: true
            property bool collapseRei: true
        }
        Timer { id: dismiss; interval:3800; onTriggered:message.text="" }
        Item {
            id: ui
            Rectangle {anchors.fill:parent;color:ui.bg;z:-1}
            readonly property real zoom: Math.min(win.width/1420,win.height/920)
            width: win.width/zoom; height:win.height/zoom
            scale:zoom; transformOrigin:Item.TopLeft
            focus:true
            property string frostMode:""
            readonly property bool teto:frostMode==="tuf-kasane-teto"
            readonly property var profile:Profiles.lookup(frostMode)
            readonly property string picture:profile?url(home+profile.art):url(share+"lucid-centers/"+(teto?"Teto":"Fuji")+".png")
            readonly property color bg:profile?profile.bg:teto?"#150c16":"#060f20"
            readonly property color surface:profile?profile.surface:teto?"#271321":"#101e34"
            readonly property color muted:profile?profile.muted:teto?"#d4b7c8":"#b0c0d8"
            readonly property color accent:profile?profile.accent:teto?"#ff88ae":"#78dcff"
            readonly property color selected:profile?profile.selected:teto?"#572136":"#183e64"
            readonly property color rim:profile?profile.rim:teto?"#66334a":"#294866"
            readonly property string home:Quickshell.env("HOME")
            readonly property string share:home+"/.local/share/tuf-frost/"
            readonly property string backend:home+"/.config/quickshell/frostgames/steam.py"
            property var frost:({})
            property bool ready:false
            property bool found:false
            property bool pendingScan:false
            property var games:[]
            property var missing:[]
            property var mountable:[]
            readonly property bool collapsed:profile ? [layoutPrefs.collapseMiku, layoutPrefs.collapseAsuka, layoutPrefs.collapseRei][profile.slot] : teto?layoutPrefs.collapseTeto:layoutPrefs.collapseGlobal
            readonly property bool menuOpen:contextMenu.visible
            readonly property var featured:shown[Math.max(0,grid.currentIndex)] || null
            property string shelfId:""
            readonly property var shelfGame:games.find(g=>g.id===shelfId) || null
            function focusGrid() { grid.forceActiveFocus() }
            function toggleRail() {
                if(profile) layoutPrefs[["collapseMiku","collapseAsuka","collapseRei"][profile.slot]]=!collapsed
                else if(teto) layoutPrefs.collapseTeto=!collapsed
                else layoutPrefs.collapseGlobal=!collapsed
                layoutPrefs.sync()
            }
            function editShelf(id) { shelfId=id; dialog="shelf" }
            onDialogChanged:if(!dialog) {shelfId=""; if(!game)focusGrid()}
            onTetoChanged:if(ready && !game && !dialog && !menuOpen && page===0 && !filter && !order && !search.text && grid.atYBeginning && grid.currentIndex<grid.columns)
                selectFeaturedGame()
            function selectFeaturedGame() {
                const i=shown.slice(0,grid.columns).findIndex(g=>teto?/^silver palace$/i.test(g.name):g.id==="1462040")
                if(i>=0)grid.currentIndex=i
            }
            property string requested:Quickshell.env("FROST_GAME_ID") || "0"
            property string selection:""
            readonly property var game:games.find(g=>g.id===selection) || null
            property int page:0
            readonly property var titles:["My games","Recent","Favorites","Collections","Steam cache","Steam","Epic Games","Minecraft"]
            readonly property var counts:["steam","epic","minecraft"].map(platform=>{
                const games=ui.games.filter(g=>g.platform===platform && !g.cached)
                return [games.filter(g=>g.installed).length,games.length]
            })
            property int filter:0
            property int order:0
            property string collection:""
            property bool listMode:false
            property string dialog:""
            property int savedRow:0
            property real savedY:0
            readonly property var collections: Array.from(new Set(games.map(g=>g.shelf).filter(Boolean))).sort()
            readonly property var shown: {
                const key=clean(search.text.trim())
                let a=games.filter(g=>(page!==0 || !g.cached) && (page!==4 || g.cached)
                    && (page!==5 || (g.platform==="steam" && !g.cached)) && (page!==6 || g.platform==="epic") && (page!==7 || g.platform==="minecraft")
                    && (page!==1 || g.lastPlayed>0) && (page!==2 || g.favorite)
                    && (page!==3 || (g.shelf && (!collection || g.shelf===collection)))
                    && (filter===0 || (filter===1 && g.installed) || (filter===2 && g.pending))
                    && (!key || clean(g.name).includes(key)))
                if (page===1) a=a.slice(0,20)
                if (order===1) a.sort((x,y)=>x.name.localeCompare(y.name))
                if (order===2) a.sort((x,y)=>y.playtime-x.playtime)
                if (order===3) a.sort((x,y)=>y.size-x.size)
                return a
            }
            function alpha(c,a) { return Qt.rgba(c.r,c.g,c.b,a) }
            function clean(s) { return s.normalize("NFD").replace(/[\u0300-\u036f]/g,"").toLowerCase() }
            function url(file) { return file ? "file://"+file.split("/").map(encodeURIComponent).join("/") : "" }
            function duration(g) {
                const min=g.playtime
                if(!min) return "No history"
                return min<60 ? min+" min" : Math.floor(min/60)+" h"+(min%60?" "+min%60+" min":"")
            }
            function notice(txt) { message.text=txt; dismiss.restart() }
            function run(args) {
                if(job.running) {notice("Wait for the scan to finish");return}
                job.command=["python3","-B",backend].concat(args)
                job.running=true
            }
            function scan() { if(job.running) {pendingScan=true;return} run([]) }
            function update(d) {
                if(d.error) {ready=true;notice(d.error);return}
                if(d.action) {
                    notice("Request sent to "+(d.platform==="minecraft"?"Minecraft Launcher":d.platform==="epic"?"Heroic":"Steam"))
                    win.showMinimized()
                    return
                }
                const i=grid.currentIndex, y=grid.contentY, before=featured?.id, first=!ready
                ready=true; found=d.found; missing=d.missing || []; mountable=d.mountable || []
                if(d.mounted) notice(missing.includes(d.mounted)?"Drive mounted. Check the library path.":"Drive mounted · Library refreshed")
                if(JSON.stringify(games)!==JSON.stringify(d.games)) {
                    games=d.games || []
                    if (collection && !collections.includes(collection)) collection=""
                    if(selection && !game) { selection="";dialog="" }
                    if(dialog==="shelf" && !shelfGame)dialog=""
                    if(contextMenu.targetId && !contextMenu.target)contextMenu.close()
                    const next=shown.findIndex(g=>g.id===before)
                    grid.restore(next>=0?next:i,y)
                }
                if(requested) {
                    const id=requested; requested=""
                    if(menuOpen)contextMenu.close()
                    if(id==="0") {
                        if(game || dialog || first)backToGrid()
                        else focusGrid()
                        if(first && !search.text && page===0)Qt.callLater(selectFeaturedGame)
                    }
                    else if(games.some(g=>g.id===id)) open(id)
                    else notice("This game is not in the local catalog")
                }
            }
            function open(id) {
                savedRow=grid.currentIndex; savedY=grid.contentY
                selection=id; dialog=""
                ui.forceActiveFocus()
            }
            function backToGrid() {
                selection=""; dialog=""
                grid.restore(savedRow,savedY)
                grid.forceActiveFocus()
            }
            function choose(index) {
                selection="";dialog="";page=index;filter=0;collection=""
                search.text=""; order=0; grid.currentIndex=0;grid.positionViewAtBeginning()
                grid.forceActiveFocus()
            }
            function changeColumns(delta) {
                const next=Math.max(5,Math.min(grid.maxColumns,grid.columns+delta))
                if(listMode || next===grid.columns) return
                const topIndex=Math.max(0,Math.floor((grid.contentY-grid.originY+0.5)/grid.cellHeight))*grid.columns
                const visible=grid.currentIndex>=topIndex && grid.currentIndex<topIndex+grid.columns*Math.ceil(grid.height/grid.cellHeight)
                const anchor=visible?grid.currentIndex:topIndex
                layoutPrefs.coverColumns=next
                layoutPrefs.sync()
                Qt.callLater(()=>{
                    if(grid.count>0) grid.positionViewAtIndex(Math.min(grid.count-1,anchor),visible?GridView.Contain:GridView.Beginning)
                })
            }
            function toggleView() {
                listMode=!listMode
                Qt.callLater(()=>grid.positionViewAtIndex(Math.max(0,grid.currentIndex),GridView.Contain))
            }
            function change(name,val,item=game) {
                if(item)run([name,item.id,val || ""])
            }
            function actionFor(item) {
                return item?.installed?"play":(item?.offline || item?.cached || item?.unavailable)?"open":"install"
            }
            function actionLabel(item) {
                if(item?.platform==="minecraft")return "Launch"
                const action=actionFor(item)
                return action==="play"?"Play":action==="open"?(item?.platform==="epic"?"Open Heroic":"Open Steam"):"Install"
            }
            function actionIcon(item) {
                return ({play:"play_arrow",open:"open_in_new",install:"download"})[actionFor(item)]
            }
            function play(item=game) {
                if(item)run([actionFor(item),item.id])
            }
            function closeStep() {
                if(menuOpen)contextMenu.close()
                else if(dialog) dialog=""
                else if(game) backToGrid()
                else if(search.text || search.activeFocus) {search.text="";grid.forceActiveFocus()}
                else Qt.quit()
            }
            Component.onCompleted:scan()
            Shortcut {sequence:"Esc";onActivated:ui.closeStep()}
            Shortcut {sequence:"Alt+Left";onActivated:if(ui.game || ui.dialog || ui.menuOpen)ui.closeStep()}
            Shortcut {sequence:"F5";onActivated:ui.scan()}
            Shortcut {sequence:"Ctrl+Shift+M";onActivated:win.toggleSize()}
            Shortcut {sequence:"Ctrl+F";enabled:!ui.dialog && !ui.menuOpen;onActivated:{if(ui.game)ui.backToGrid();search.forceActiveFocus();search.selectAll()}}
            Shortcut {sequence:"Ctrl+D";enabled:!ui.menuOpen && !ui.dialog && (!!ui.game || !!ui.featured);onActivated:ui.change("favorite","",ui.game || ui.featured)}
            GameRail { id:rail; app:ui }
            Item {
                id: main
                x:rail.width;width:ui.width-x;height:ui.height
                readonly property int toolbar:60
                readonly property int bannerHeight:ui.game?138:190
                Image {
                    id: header
                    visible:!!ui.game && ui.game.platform!=="minecraft"
                    clip:true; verticalAlignment:ui.profile?Image.AlignVCenter:Image.AlignTop
                    sourceClipRect:ui.profile ? Qt.rect(0,0,0,0) : Qt.rect(0,ui.teto?330:348,1800,272)
                    width:parent.width;height:main.bannerHeight
                    source:ui.picture
                    fillMode:Image.PreserveAspectCrop
                    sourceSize.width:1800
                    Rectangle {
                        anchors.fill:parent
                        gradient:Gradient {
                            orientation:Gradient.Horizontal
                            GradientStop {position:0;color:ui.bg}
                            GradientStop {position:0.28;color:ui.alpha(ui.bg,0.92)}
                            GradientStop {position:0.70;color:"transparent"}
                        }
                    }
                    Rectangle {
                        anchors.fill:parent
                        gradient:Gradient {
                            GradientStop {position:0.5;color:"transparent"}
                            GradientStop {position:1;color:ui.bg}
                        }
                    }
                }
                Row {
                    x:26;y:32;spacing:6;visible:!!ui.game
                    Action {glyph:"arrow_back";text:ui.titles[ui.page];px:29;strong:true;height:56;onClicked:ui.backToGrid()}
                    Glyph {name:"chevron_right";anchors.verticalCenter:parent.verticalCenter}
                    Caption {width:Math.min(610,main.width*0.53);height:56;text:ui.game?.name || "";px:24}
                }
                Row {
                    anchors.right:parent.right;anchors.rightMargin:15;y:ui.game?20:8;spacing:8;z:10
                    Action {width:44;height:44;rounding:22;paint:ui.game?"#aa080e20":"transparent";glyph:"refresh";hint:"Refresh · F5";onClicked:ui.scan()}
                    Action {width:44;height:44;rounding:22;paint:ui.game?"#aa080e20":"transparent";glyph:"close";hint:"Close library";onClicked:Qt.quit()}
                }
                Item {
                    visible:!ui.game; anchors.fill:parent
                    Rectangle {
                        width:parent.width; height:main.toolbar
                        gradient:Gradient {
                            orientation:Gradient.Horizontal
                            GradientStop {position:0;color:ui.bg}
                            GradientStop {position:1;color:ui.surface}
                        }
                        Action {
                            x:16; y:8; width:44; height:44; glyph:"menu"; glyphSize:26
                            hint:ui.collapsed?"Show sidebar":"Collapse sidebar"
                            onClicked:ui.toggleRail()
                        }
                        Caption {x:74; height:parent.height; px:28; strong:true; text:ui.titles[ui.page]}
                    }
                    GameBanner { id:banner; app:ui; y:main.toolbar; width:parent.width; height:main.bannerHeight }
                    C.TextField {
                        id: search
                        anchors.horizontalCenter:parent.horizontalCenter;y:10;width:Math.min(534,main.width*.41);height:40;leftPadding:46;rightPadding:45
                        color:"white";selectionColor:ui.selected;placeholderText:"Search games";placeholderTextColor:ui.muted
                        font.pixelSize:17;font.family:"Noto Sans"
                        background:Rectangle {radius:13;color:ui.alpha(ui.surface,.88);border.color:search.activeFocus?ui.accent:ui.rim}
                        Glyph {x:14;size:22;anchors.verticalCenter:parent.verticalCenter;name:"search";color:ui.muted}
                        Action {visible:!!search.text;anchors.right:parent.right;width:42;height:40;glyph:"close";hint:"Clear";onClicked:search.clear()}
                        onTextChanged:{grid.currentIndex=0;grid.positionViewAtBeginning()}
                        onAccepted:if(ui.shown.length)ui.open(ui.shown[0].id)
                        Keys.onDownPressed:grid.forceActiveFocus()
                    }
                    Row {
                        x:26;y:banner.y+banner.height+10;spacing:10
                        Repeater {
                            model:ui.page===4?["All"]:["All","Installed","Backlog"]
                            Action {
                                required property int index
                                required property string modelData
                                text:modelData;px:18;height:42
                                ink:ui.filter===index?ui.bg:"#f3f4fe"
                                paint:ui.filter===index?ui.accent:"transparent"
                                strong:ui.filter===index;rounding:26
                                onClicked:{ui.filter=index;grid.currentIndex=0;grid.positionViewAtBeginning()}
                            }
                        }
                        Caption {
                            visible:ui.page===4;height:42;px:16;color:ui.muted
                            text:"Local titles · Check availability in Steam"
                        }
                        Action {
                            visible:ui.page===3;width:183;height:42;px:17;glyph:"folder";text:ui.collection || "Collections"
                            paint:ui.surface;onClicked:ui.dialog="collections"
                        }
                    }
                    Row {
                        anchors.right:parent.right;anchors.rightMargin:25;y:banner.y+banner.height+10;spacing:10
                        Action {
                            height:42;px:18;glyph:"sort";text:["Recent","Name","Most played","Size"][ui.order]
                            hint:"Sort by"
                            onClicked:{ui.order=(ui.order+1)%4;grid.currentIndex=0;grid.positionViewAtBeginning()}
                        }
                        Rectangle {
                            visible:!ui.listMode; width:148;height:42;radius:14
                            color:ui.surface;border.color:ui.rim
                            Action {
                                width:43;height:42;text:"−";px:25;ink:ui.accent;enabled:grid.columns>5
                                hint:"Fewer columns · Larger covers"
                                onClicked:ui.changeColumns(-1)
                            }
                            Caption {
                                anchors.centerIn:parent;text:grid.columns+" col.";px:17;strong:true
                            }
                            Action {
                                anchors.right:parent.right;width:43;height:42;text:"+";px:24;ink:ui.accent
                                enabled:grid.columns<grid.maxColumns
                                hint:"More columns · Smaller covers"
                                onClicked:ui.changeColumns(1)
                            }
                        }
                        Repeater {
                            model:["grid_view","view_list"]
                            Action {
                                required property int index
                                required property string modelData
                                glyph:modelData; width:48;height:42;glyphSize:25
                                hint:index?"List":"Grid"
                                paint:ui.listMode===!!index?ui.selected:ui.surface
                                edge:ui.listMode===!!index?ui.accent:"transparent"
                                onClicked:if(ui.listMode!==!!index)ui.toggleView()
                            }
                        }
                    }
                    GridView {
                        id:grid
                        x:19;y:banner.y+banner.height+58;width:parent.width-38;height:parent.height-y-14
                        clip:true;focus:true;model:ui.shown
                        readonly property int maxColumns:Math.max(5,Math.min(10,Math.floor(width/120)))
                        readonly property int columns:ui.listMode?1:Math.min(maxColumns,Math.max(5,layoutPrefs.coverColumns))
                        cellWidth:Math.floor(width/columns)
                        readonly property int posterHeight:Math.round((cellWidth-16)*1.48)+16
                        cellHeight:ui.listMode?100:columns===8?Math.floor(height/3):Math.min(posterHeight,Math.floor(height/(columns>8?3:2)))
                        boundsBehavior:Flickable.StopAtBounds
                        keyNavigationEnabled:true
                        highlightMoveDuration:110
                        C.ScrollBar.vertical:C.ScrollBar {policy:C.ScrollBar.AsNeeded}
                        Keys.onPressed:event=>{
                            if(currentItem && (event.key===Qt.Key_Menu || (event.key===Qt.Key_F10 && (event.modifiers & Qt.ShiftModifier)))) {
                                contextMenu.show(ui.featured,currentItem.mapToItem(ui,currentItem.width*.7,currentItem.height*.4))
                                event.accepted=true
                            } else event.accepted=false
                        }
                        Keys.onReturnPressed:if(ui.featured)ui.open(ui.featured.id)
                        Keys.onEnterPressed:if(ui.featured)ui.open(ui.featured.id)
                        function restore(i,y) {
                            Qt.callLater(()=>{
                                if(count>0) currentIndex=Math.max(0,Math.min(count-1,i))
                                contentY=Math.max(originY,Math.min(y,originY+contentHeight-height))
                            })
                        }
                        delegate: GameTile {
                            required property int index
                            width:grid.cellWidth;height:grid.cellHeight
                            app:ui; highlighted:grid.currentIndex===index
                            onSelectGame:{grid.currentIndex=index; grid.forceActiveFocus()}
                            onContextRequested:point=>{
                                grid.currentIndex=index
                                contextMenu.show(modelData,point)
                            }
                            onActivate:{grid.currentIndex=index;ui.open(modelData.id)}
                        }
                    }
                    Caption {
                        visible:grid.count===0;px:22;color:ui.muted
                        width:parent.width-120;horizontalAlignment:Text.AlignHCenter;wrapMode:Text.WordWrap
                        anchors.centerIn:grid
                        text: !ui.ready?"Scanning libraries…":ui.page===6 && !ui.counts[1][1]?"Open Heroic, sync Epic Games and press F5.":ui.page===5 && !ui.counts[0][1]?"Open Steam and press F5.":!ui.found?"Open Steam or Heroic and press F5.":!ui.games.length?"No local games. Connect your drive and press F5.":search.text?"No matches.":ui.filter===1?"No accessible installations. Connect your drive and press F5.":ui.filter===2?"Open game details and use ••• to add it to your backlog.":ui.page===2?"Click the heart on a game to add it to your favorites.":ui.page===3?"Open game details and use ••• to choose a collection.":"No results"
                    }
                }
                Loader {
                    anchors.fill:parent
                    active:!!ui.game
                    sourceComponent:Component { GameDetails {app:ui} }
                }
            }
            GameMenu { id:contextMenu; app:ui; backdrop:main }
            Loader {
                anchors.fill:parent
                active:!!ui.dialog
                sourceComponent:Component { GameDialog { app:ui } }
            }
            Rectangle {
                visible:!!message.text;color:ui.selected;radius:18;border.color:ui.accent
                anchors.horizontalCenter:parent.horizontalCenter;y:parent.height-height-34
                width:Math.min(ui.width-60,message.implicitWidth+50);height:60
                Caption {id:message;anchors.centerIn:parent;width:parent.width-40;horizontalAlignment:Text.AlignHCenter}
            }
        }
    }
}
