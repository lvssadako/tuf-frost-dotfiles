-- rpmlua tests/focus.lua (from the repo root). Exercise the actual bindings.
local f = assert(io.open("modules/hyprland/.config/hypr/hyprland.lua", "r"))
local src = f:read("*a")
f:close()
local block = assert(src:match("%-%- >>> TUF Frost | Cambio de ventana 1%.3(.-)%-%- <<< TUF Frost | Cambio de ventana 1%.3"))
local bindings, active, nextWindow, direction, requested = {}
local hl = {
    unbind = function() end,
    bind = function(key, fn) bindings[key] = fn end,
    get_active_window = function() return active end,
    dsp = {window = {
        cycle_next = function(opts) return function() direction = opts.next; active = nextWindow end end,
        fullscreen = function(opts) return function() requested = opts end end,
    }},
    dispatch = function(fn) fn() end
}
assert(load(block, "focus", "t", {hl = hl}))()
local function window(id,state,ws)
    return { address = id, fullscreen = state, workspace = {id = ws or 1} }
end
local function check(first, second, expect)
    for _, forward in ipairs({true, false}) do
        active, nextWindow, requested, direction = first, second, nil, nil
        bindings[forward and "ALT + Tab" or "ALT + SHIFT + Tab"]()
        assert(direction == forward)
        if expect then
            assert(requested and requested.mode == "maximized" and requested.action == "set")
        else
            assert(requested == nil)
        end
    end
end
local max = window("first",1)
local normal = window("second",0)
local full = window("game",2)
local dialog = window("dialog",0)
dialog.floating = true
check(max, normal, true)
check(max, full, false)
check(full, normal, false)
check(window("video",3), normal, false)
check(normal, window("other",0), false)
check(max, dialog, false)
check(max, window("other",0,2), false)
check(max, nil, false)
check(nil, normal, false)
check(max, max, false)
print("20 cambios de ventana simulados OK")
