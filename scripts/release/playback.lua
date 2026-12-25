-- Logs the real time at which each frame is shown. mpv --script=playback.lua --script-opts=playback-out=FILE
local o = { out = "playback.txt" }; require("mp.options").read_options(o, "playback")
local f = io.open(o.out, "w")
mp.observe_property("time-pos", "number", function(_, n) if n then f:write(string.format("%.5f %.4f\n", mp.get_time(), n)) end end)
mp.add_timeout(32, function() f:write("dropped " .. tostring(mp.get_property_number("frame-drop-count")) .. " decoder " .. tostring(mp.get_property_number("decoder-frame-drop-count")) .. " hwdec " .. tostring(mp.get_property("hwdec-current")) .. " audio " .. tostring(mp.get_property("aid")) .. "\n"); f:close(); mp.command("quit") end)
