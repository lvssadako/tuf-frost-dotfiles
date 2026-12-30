------------------
---- MONITORS ----
------------------
require("modules.monitors")
-------------------
---- AUTOSTART ----
-------------------
require("modules.autostart")
-------------------------------
---- ENVIRONMENT VARIABLES ----
-------------------------------
require("modules.env")
-- what Settings > Startup sets: variables, apps opened at login, XDG autostart
require("modules.startup")
-----------------------
---- LOOK AND FEEL ----
-----------------------
require("modules.decorations")
require("modules.animations")
----------------
----  MISC  ----
----------------
require("modules.misc")
---------------
---- INPUT ----
---------------
require("modules.input")
require("modules.layout")
require("modules.gestures")
---------------------
---- KEYBINDINGS ----
---------------------
require("modules.binds")
--------------------------------
---- WINDOWS AND WORKSPACES ----
--------------------------------
require("modules.windowrules")
require("modules.layerrules")
-- lumen's file dialogs: the variable gtk 3 needs to ask for them, and their rule
require("modules.lumen")
require("modules.glass")
-- plugin options; each block only applies while its plugin is loaded
require("modules.plugins")
-------------------------------
---- SETTINGS FROM LUCID   ----
-------------------------------
-- what Settings > Windows changes; anything required after this line wins
require("modules.settings")
-- TUF Frost · Fedora
hl.config({ input = { kb_layout = "latam", kb_variant = "" } })
hl.bind("CTRL + ALT + Return", hl.dsp.exec_cmd("kitty"))
hl.bind("SUPER + ALT + Z", hl.dsp.exec_cmd("flatpak run app.zen_browser.zen"))
hl.bind("SUPER + ALT + E", hl.dsp.exec_cmd("rustyfiles"))
hl.bind("SUPER + ALT + P", hl.dsp.exec_cmd("spotifast"))
hl.bind("SUPER + ALT + G", hl.dsp.exec_cmd("flatpak run com.valvesoftware.Steam"))
hl.bind("SUPER + ALT + B", hl.dsp.exec_cmd("python3 ~/.config/hypr/fondo.py --elegir"))
hl.on("hyprland.start", function()
    hl.exec_cmd("python3 ~/.config/hypr/fondo.py")
end)
-- >>> TUF Frost 1.2 | Navegación
do
    local lastWorkspace
    local function frostDesktop()
        local ws = hl.get_active_workspace()
        if not ws then return end
        if ws.name == "FrostDesktop" then
            hl.dispatch(hl.dsp.focus({ workspace = lastWorkspace or "1" }))
        else
            lastWorkspace = ws.id > 0 and tostring(ws.id) or ("name:" .. ws.name)
            hl.dispatch(hl.dsp.focus({ workspace = "name:FrostDesktop" }))
        end
    end
    -- >>> TUF Frost | Cambio de ventana 1.3
    -- Hyprland reports 1 for maximized, 2 for actual fullscreen.
    local function frostCycle(forward)
        local before = hl.get_active_window()
        local maximize = before and before.fullscreen == 1 and not before.floating
        local workspace = maximize and before.workspace
        local origin = maximize and before.address
        hl.dispatch(hl.dsp.window.cycle_next({ next = forward }))
        if not workspace then return end
        local target = hl.get_active_window()
        if target and target.address ~= origin and not target.floating and not target.pinned
            and (target.fullscreen or 0) == 0 and target.workspace and target.workspace.id == workspace.id then
            hl.dispatch(hl.dsp.window.fullscreen({ mode = "maximized", action = "set" }))
        end
    end
    hl.unbind("ALT + TAB")
    hl.unbind("ALT + Tab")
    hl.unbind("ALT + tab")
    hl.bind("ALT + Tab", function() frostCycle(true) end, { description = "Frost | Ventana siguiente" })
    hl.unbind("ALT + SHIFT + TAB")
    hl.unbind("ALT + SHIFT + Tab")
    hl.unbind("ALT + SHIFT + tab")
    hl.bind("ALT + SHIFT + Tab", function() frostCycle(false) end, { description = "Frost | Ventana anterior" })
    -- <<< TUF Frost | Cambio de ventana 1.3
    hl.unbind("ALT + F4")
    hl.unbind("ALT + f4")
    hl.bind("ALT + F4", hl.dsp.window.close(), { description = "Frost | Cerrar ventana" })
    hl.unbind("SUPER + TAB")
    hl.unbind("SUPER + Tab")
    hl.unbind("SUPER + tab")
    hl.bind("SUPER + Tab", hl.dsp.exec_cmd("qs ipc call -- workspaces toggle"), { description = "Frost | Vista general" })
    hl.unbind("SUPER + S")
    hl.unbind("SUPER + s")
    hl.bind("SUPER + S", hl.dsp.exec_cmd("qs ipc call -- launcher open"), { description = "Frost | Buscar" })
    hl.unbind("SUPER + E")
    hl.unbind("SUPER + e")
    hl.bind("SUPER + E", hl.dsp.exec_cmd("rustyfiles"), { description = "Frost | Explorador de archivos" })
    hl.unbind("SUPER + I")
    hl.unbind("SUPER + i")
    hl.bind("SUPER + I", hl.dsp.exec_cmd("qs ipc call -- settings toggle"), { description = "Frost | Ajustes de Lucid" })
    hl.unbind("SUPER + R")
    hl.unbind("SUPER + r")
    hl.bind("SUPER + R", hl.dsp.exec_cmd("if command -v krunner >/dev/null; then krunner; else qs ipc call -- launcher command; fi"), { description = "Frost | Ejecutar" })
    hl.unbind("SUPER + L")
    hl.unbind("SUPER + l")
    hl.bind("SUPER + L", hl.dsp.exec_cmd("qs ipc call -- lock lock"), { description = "Frost | Bloquear mediante Lucid" })
    hl.unbind("SUPER + D")
    hl.unbind("SUPER + d")
    hl.bind("SUPER + D", frostDesktop, { description = "Frost | Mostrar o recuperar escritorio" })
    hl.unbind("SUPER + M")
    hl.unbind("SUPER + m")
    hl.bind("SUPER + M", frostDesktop, { description = "Frost | Mostrar o recuperar escritorio" })
    hl.unbind("SUPER + V")
    hl.unbind("SUPER + v")
    hl.bind("SUPER + V", hl.dsp.exec_cmd("qs ipc call -- launcher clipboard"), { description = "Frost | Portapapeles" })
    hl.unbind("SUPER + SHIFT + S")
    hl.unbind("SUPER + SHIFT + s")
    hl.bind("SUPER + SHIFT + S", hl.dsp.exec_cmd("qs ipc call -- snap toggle"), { description = "Frost | Recorte" })
    hl.unbind("SUPER + UP")
    hl.unbind("SUPER + Up")
    hl.unbind("SUPER + up")
    hl.bind("SUPER + Up", hl.dsp.window.fullscreen({ mode = "maximized", action = "set" }), { description = "Frost | Maximizar" })
    hl.unbind("SUPER + DOWN")
    hl.unbind("SUPER + Down")
    hl.unbind("SUPER + down")
    hl.bind("SUPER + Down", hl.dsp.window.fullscreen({ mode = "maximized", action = "unset" }), { description = "Frost | Restaurar tamaño" })
    hl.unbind("CTRL + SHIFT + ESCAPE")
    hl.unbind("CTRL + SHIFT + Escape")
    hl.unbind("CTRL + SHIFT + escape")
    hl.bind("CTRL + SHIFT + Escape", hl.dsp.exec_cmd("flatpak run io.missioncenter.MissionCenter"), { description = "Frost | Monitor del sistema" })
end
-- <<< TUF Frost 1.2 | Navegación
-- >>> TUF Teclas ASUS 1
do
hl.unbind("F1")
hl.unbind("F10")
hl.unbind("F11")
hl.unbind("F12")
hl.unbind("F2")
hl.unbind("F3")
hl.unbind("F4")
hl.unbind("F5")
hl.unbind("F6")
hl.unbind("F7")
hl.unbind("F8")
hl.unbind("F9")
hl.unbind("XF86AudioLowerVolume")
hl.unbind("XF86AudioMicMute")
hl.unbind("XF86AudioRaiseVolume")
hl.unbind("code:122")
hl.unbind("code:123")
hl.unbind("code:198")
hl.unbind("code:256")
hl.unbind("code:67")
hl.unbind("code:68")
hl.unbind("code:69")
hl.unbind("code:70")
hl.unbind("code:71")
hl.unbind("code:72")
hl.unbind("code:73")
hl.unbind("code:74")
hl.unbind("code:75")
hl.unbind("code:76")
hl.unbind("code:95")
hl.unbind("code:96")
hl.bind("F1", hl.dsp.exec_cmd("wpctl set-mute @DEFAULT_AUDIO_SINK@ toggle"), { description = "TUF tecla F1 · Silenciar altavoces" })
hl.bind("F2", hl.dsp.exec_cmd("python3 \"$HOME/.local/share/tuf-frost/teclas/teclas-directas.py\" --bajar"), { description = "TUF tecla F2 · Bajar luz del teclado" })
hl.bind("F3", hl.dsp.exec_cmd("python3 \"$HOME/.local/share/tuf-frost/teclas/teclas-directas.py\" --subir"), { description = "TUF tecla F3 · Subir luz del teclado" })
hl.bind("F4", hl.dsp.exec_cmd("/usr/bin/python3 \"$HOME/.local/share/tuf-frost/aura-f4/colores-v1.py\""), { description = "TUF tecla F4 · AURA" })
hl.bind("F5", hl.dsp.exec_cmd("/usr/bin/python3 \"$HOME/.local/share/tuf-frost/asus/perfil-fedora.py\""), { description = "TUF tecla F5 · Ventilador / perfil" })
hl.bind("F6", hl.dsp.exec_cmd("qs ipc call -- snap toggle"), { description = "TUF tecla F6 · Recorte de pantalla" })
hl.bind("F7", hl.dsp.exec_cmd("brightnessctl -c backlight set 5%-"), { description = "TUF tecla F7 · Bajar brillo de pantalla", repeating = true })
hl.bind("F8", hl.dsp.exec_cmd("brightnessctl -c backlight set +5%"), { description = "TUF tecla F8 · Subir brillo de pantalla", repeating = true })
hl.bind("F9", hl.dsp.exec_cmd("qs ipc call -- settings show displays"), { description = "TUF tecla F9 · Ajustes de pantallas" })
local padOn = true
hl.bind("F10", function() padOn = not padOn; hl.device({name = "asup1205:00-093a:2008-touchpad", enabled = padOn}) end, { description = "TUF tecla F10 · Activar o desactivar panel táctil" })
hl.bind("F11", hl.dsp.exec_cmd("systemctl suspend"), { description = "TUF tecla F11 · Suspender" })
hl.bind("F12", hl.dsp.exec_cmd("python3 \"$HOME/.local/share/tuf-frost/teclas/teclas-directas.py\" --avion"), { description = "TUF tecla F12 · Modo avión" })
hl.bind("XF86AudioLowerVolume", hl.dsp.exec_cmd("wpctl set-volume @DEFAULT_AUDIO_SINK@ 5%-"), { description = "TUF tecla Superior 1 · Bajar volumen", repeating = true })
hl.bind("XF86AudioRaiseVolume", hl.dsp.exec_cmd("wpctl set-volume -l 1 @DEFAULT_AUDIO_SINK@ 5%+"), { description = "TUF tecla Superior 2 · Subir volumen", repeating = true })
hl.bind("XF86AudioMicMute", hl.dsp.exec_cmd("wpctl set-mute @DEFAULT_AUDIO_SOURCE@ toggle"), { description = "TUF tecla Superior 3 · Silenciar micrófono" })
end
-- <<< TUF Teclas ASUS 1
-- >>> TUF Frost | Mantener maximización al cambiar de ventana
hl.config({
    misc = { on_focus_under_fullscreen = 2, exit_window_retains_fullscreen = 0 },
    layers = { allow_new_top_layers_over_existing_fullscreen = false },
})
-- <<< TUF Frost | Mantener maximización al cambiar de ventana

-- >>> TUF Frost Gaming
hl.bind("SUPER + G", hl.dsp.exec_cmd("python3 ~/.config/quickshell/frostgames/launcher.py"), { description = "TUF Frost | Biblioteca de juegos" })
-- <<< TUF Frost Gaming

-- >>> TUF Frost Performance
hl.bind("ALT + R", hl.dsp.exec_cmd("python3 ~/.config/quickshell/frosthud/toggle.py"), { description = "TUF Frost | Rendimiento en pantalla" })
-- <<< TUF Frost Performance
