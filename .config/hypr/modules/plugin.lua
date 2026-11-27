-----------------
---- PLUGINS ----
-----------------

local mainMod = "SUPER"

-- SplitMonitorWorkspaces
package.path = package.path .. ";./?.lua;./?/init.lua"
local smw = require("plugins.split-monitor-workspaces")

smw.setup({
    workspace_count = 5, -- This will create 5 persistent workspaces on each monitor at startup
})

for i = 1, smw.get_amount_of_workspaces() do
    local n = tostring(i)
    if n == "10" then n = "0" end -- Optional if you configured 10 workspaces: bind workspace 10 to SUPER + 0
    -- Switch to the Nth workspace on the currently focused monitor.
    hl.bind(mainMod .. " +" .. n, smw.workspace(n))
    -- Move the active window to the Nth workspace on the currently focused monitor silently (no focus change).
    hl.bind(mainMod .. " + SHIFT +" .. n, smw.move_to_workspace_silent(n))
end


-- ScrollOverview
hl.config({
    plugin = {
        scrolloverview = {
            gesture_distance = 300, -- how far is the "max" for the gesture
            scale = 0.5, -- preferred overview scale
            workspace_gap = 50,
            layout = "vertical", -- vertical, horizontal, or auto (per-monitor orientation)
            wallpaper = 2, -- 0: global only, 1: per-workspace only, 2: both
            blur = true, -- blur only the main overview wallpaper

            shadow = {
                enabled = false,
                range = 50,
            },
        },
    },
})

--[[
-- Toggle ScrollOverview with SUPER+g
hl.bind(mainMod .. " + g", function()
    hl.plugin.scrolloverview.overview("toggle all")
end)
]]
hl.define_submap("scrolloverview", function()
    hl.bind("left", hl.plugin.scrolloverview.navigate("left"))
    hl.bind("right", hl.plugin.scrolloverview.navigate("right"))
    hl.bind("up", hl.plugin.scrolloverview.navigate("up"))
    hl.bind("down", hl.plugin.scrolloverview.navigate("down"))
    hl.bind("return", hl.plugin.scrolloverview.overview("select"))
    hl.bind("escape", hl.plugin.scrolloverview.overview("off"))
    hl.bind(mainMod .. "+ G", hl.plugin.scrolloverview.overview("off"))
end)

local function hide_waybar()
    hl.exec_cmd("pkill -SIGUSR2 waybar")
end

local function show_waybar()
    hl.exec_cmd("pkill -SIGUSR1 waybar")
end

hl.bind(mainMod .. " + G", function()
    hide_waybar()
    hl.plugin.scrolloverview.overview("toggle all")
end)

local overview_open = false

hl.on("keybinds.submap", function(submap)
    if submap == "scrolloverview" then
        overview_open = true
    elseif overview_open then
        overview_open = false
        show_waybar()
    end
end)

hl.on("layer.closed", function(layer)
    if layer.namespace == "scrolloverview" then
        show_waybar()
    end
end)
