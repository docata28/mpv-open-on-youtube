-- open-on-youtube.lua – open the YouTube page of the video playing in mpv.
-- https://github.com/docata28/mpv-open-on-youtube
--
-- The YouTube video ID is detected from:
--   1) the URL being played (watch?v=, youtu.be/, shorts/, live/, embed/),
--   2) local files: metadata written by yt-dlp --embed-metadata (purl, comment, url);
--      a non-YouTube web address there means "not a YouTube video",
--   3) local files: yt-dlp style file name "Title [VIDEO_ID].ext" (only when the
--      metadata has no web address and the ID looks like a YouTube ID).
--
-- Script binding:  open_on_youtube/open   (e.g. in input.conf: Ctrl+y script-binding open_on_youtube/open)
-- Properties for UIs (e.g. a uosc button):
--   user-data/open_on_youtube/available   true when a YouTube video was detected
--   user-data/open_on_youtube/url         https://www.youtube.com/watch?v=ID or ""
--
-- Options (script-opts/open_on_youtube.conf or --script-opts=open_on_youtube-opener=...):
--   opener   program used to open the page; empty = system default
--            (Linux/BSD: xdg-open, Windows: rundll32 url.dll,FileProtocolHandler,
--            macOS: open).
--            A plain command (firefox) or a JSON array with arguments
--            (["flatpak", "run", "org.mozilla.firefox"]); the URL is appended.

local mp_options = require "mp.options"
local utils = require "mp.utils"

local options = {
    opener = "",
}
mp_options.read_options(options, "open_on_youtube")

local ID = "([%w_-]+)"

-- A YouTube ID has 11 characters and encodes 64 bits in base64, so its last
-- character can only be one of 16 values. This filters out many IDs from other sites.
local function is_youtube_id(id)
    return id ~= nil and #id == 11 and id:sub(11, 11):find("[AEIMQUYcgkosw048]") ~= nil
end

local function id_from_url(s)
    if not s or s == "" then return nil end
    local patterns = {
        "youtube%.com/watch%?.-v=" .. ID,
        "youtube%.com/shorts/" .. ID,
        "youtube%.com/live/" .. ID,
        "youtube%.com/embed/" .. ID,
        "youtube%-nocookie%.com/embed/" .. ID,
        "youtu%.be/" .. ID,
    }
    for _, pattern in ipairs(patterns) do
        local id = s:match(pattern)
        if is_youtube_id(id) then return id end
    end
    local id = s:match("^ytdl://" .. ID .. "$")   -- e.g. ytdl://dQw4w9WgXcQ
    if is_youtube_id(id) then return id end
    return nil
end

local function find_video_id()
    local path = mp.get_property("path", "")
    local id = id_from_url(path)
    if id then return id end

    -- local file: metadata from yt-dlp (purl/comment = page address)
    local metadata = mp.get_property_native("metadata") or {}
    local other_site = false
    for key, value in pairs(metadata) do
        local k = key:lower()
        if k == "purl" or k == "comment" or k == "url" then
            local text = tostring(value)
            id = id_from_url(text)
            if id then return id end
            if text:match("^%s*https?://") then other_site = true end
        end
    end
    -- the file comes from another website → no button
    if other_site then return nil end

    -- file name "Title [ID].ext" – yt-dlp uses this template for every site,
    -- so it is only trusted when the metadata has no address and the ID is valid
    if not path:match("^%a[%w+.-]*://") then
        local name = mp.get_property("filename", "")
        id = name:match("%[" .. ID .. "%]%.[%w]+$")
        if is_youtube_id(id) then return id end
    end
    return nil
end

-- "platform" property exists since mpv 0.36; older versions: guess like uosc does
local function platform()
    local p = mp.get_property_native("platform")
    if p == "windows" or p == "darwin" then return p end
    if p then return "linux" end
    if os.getenv("windir") then return "windows" end
    local home = os.getenv("HOME")
    if home and home:sub(1, 7) == "/Users/" then return "darwin" end
    return "linux"
end

-- Windows: not explorer.exe, which reads "=" in "watch?v=" as its own syntax and
-- opens the Documents folder instead of the browser
local DEFAULT_OPENER = ({
    windows = {"rundll32", "url.dll,FileProtocolHandler"},
    darwin = {"open"},
})[platform()] or {"xdg-open"}

local function default_opener()
    local copy = {}
    for i, v in ipairs(DEFAULT_OPENER) do copy[i] = v end
    return copy
end

local function opener_args()
    local o = options.opener
    if o == nil or o:match("^%s*$") then return default_opener() end
    if o:match("^%s*%[") then
        local list = utils.parse_json(o)
        if type(list) == "table" and #list > 0 then return list end
        mp.msg.error("opener: invalid JSON array, using " .. table.concat(DEFAULT_OPENER, " "))
        return default_opener()
    end
    return {o}
end

mp.msg.verbose("default opener: " .. table.concat(DEFAULT_OPENER, " "))

local current_url = nil

local function update()
    local id = find_video_id()
    current_url = id and ("https://www.youtube.com/watch?v=" .. id) or nil
    mp.set_property_native("user-data/open_on_youtube/available", current_url ~= nil)
    mp.set_property_native("user-data/open_on_youtube/url", current_url or "")
end

local function open_page()
    if not current_url then
        mp.osd_message("Not a YouTube video")
        return
    end
    local args = opener_args()
    args[#args + 1] = current_url
    mp.command_native_async({
        name = "subprocess",
        args = args,
        playback_only = false,
        -- detached: closing mpv does not close a browser it has just started
        detach = true,
    }, function(ok, result)
        if not ok or (result and result.error_string and result.error_string ~= "") then
            mp.msg.warn("could not start " .. args[1] .. ": " ..
                tostring(result and result.error_string))
            mp.osd_message("Could not open the browser (" .. args[1] .. ")")
        end
    end)
    mp.osd_message("Opening in browser: " .. current_url)
    mp.msg.info("opening " .. current_url .. " with " .. args[1])
end

mp.set_property_native("user-data/open_on_youtube/available", false)
mp.register_event("file-loaded", update)
mp.register_event("end-file", function()
    current_url = nil
    mp.set_property_native("user-data/open_on_youtube/available", false)
    mp.set_property_native("user-data/open_on_youtube/url", "")
end)
mp.add_key_binding(nil, "open", open_page)
