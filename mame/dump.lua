-- Run headless, then dump every memory share and take a snapshot at chosen emulated times.
local times = {}
for t in string.gmatch(os.getenv("DUMP_AT") or "30", "[^,]+") do times[#times+1] = tonumber(t) end
local idx = 1
local listed = false
emu.register_frame_done(function()
  local m = manager.machine
  if not listed then
    listed = true
    for tag, share in pairs(m.memory.shares) do print("share", tag, share.size, share.bitwidth) end
    for tag, region in pairs(m.memory.regions) do print("region", tag, region.size) end
  end
  if idx <= #times and m.time:as_double() >= times[idx] then
    local t = times[idx]; idx = idx + 1
    for tag, share in pairs(m.memory.shares) do
      local name = "dump/" .. string.format("%04d", t) .. tag:gsub(":", "_") .. ".bin"
      local f = io.open(name, "wb")
      local chunk = {}
      for i = 0, share.size - 1 do
        chunk[#chunk+1] = string.char(share:read_u8(i))
        if #chunk == 65536 then f:write(table.concat(chunk)); chunk = {} end
      end
      f:write(table.concat(chunk)); f:close()
    end
    m.video:snapshot()
    print("dumped at", t)
    if idx > #times then m:exit() end
  end
end)
