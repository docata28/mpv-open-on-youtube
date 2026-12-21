-- Test helper loaded next to open-on-youtube.lua by tests/run_tests.py.
-- After the file is loaded it saves what the script detected, presses the
-- "open" binding and quits.
local utils = require "mp.utils"

mp.register_event("file-loaded", function()
    -- give open-on-youtube.lua time to handle the same event first
    mp.add_timeout(0.5, function()
        local result = {
            available = mp.get_property_native("user-data/open_on_youtube/available"),
            url = mp.get_property_native("user-data/open_on_youtube/url"),
        }
        local f = assert(io.open(os.getenv("OOY_TEST_RESULT"), "w"))
        f:write(utils.format_json(result))
        f:close()
        mp.command("script-binding open_on_youtube/open")
        mp.add_timeout(1.5, function() mp.command("quit") end)
    end)
end)
