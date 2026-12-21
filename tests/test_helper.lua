-- Test helper loaded next to open-on-youtube.lua by tests/run_tests.py.
-- After the file is loaded it saves what the script detected, presses the
-- "open" binding and quits.
local utils = require "mp.utils"

-- Streams: like mpv's ytdl_hook, keep the web address as "path" but play a
-- local test file instead, so no network is needed.
local stream_media = os.getenv("OOY_TEST_STREAM")
if stream_media and stream_media ~= "" then
    mp.add_hook("on_load", 50, function()
        if mp.get_property("path", ""):match("^https?://") then
            mp.set_property("stream-open-filename", stream_media)
        end
    end)
end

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
