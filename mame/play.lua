-- Scripted play. EVENTS="t:name:value;..." (names: coin,start,enter,gas,brake,wheel,view1,view2,view3,radio); SNAP_EVERY, DUMP_AT (comma list), STOP_AT.
local map = { coin={":IN0","Coin 1"}, start={":IN0","1 Player Start"}, enter={":IN0","Enter"}, gas={":ACCEL","P1 Pedal 1"},
  brake={":BRAKE","P1 Pedal 2"}, wheel={":WHEEL","Paddle"}, view1={":IN1","View 1"}, view2={":IN1","View 2"}, view3={":IN1","View 3"}, radio={":IN1","Radio"} }
local events = {}
for t,n,v in string.gmatch(os.getenv("EVENTS") or "", "([%d%.]+):(%a+%d?):(%d+)") do events[#events+1] = {tonumber(t), n, tonumber(v)} end
table.sort(events, function(a,b) return a[1] < b[1] end)
local dumps = {}
for t in string.gmatch(os.getenv("DUMP_AT") or "", "[^,]+") do dumps[#dumps+1] = tonumber(t) end
local snapevery = tonumber(os.getenv("SNAP_EVERY") or "5")
local snapfrom = tonumber(os.getenv("SNAP_FROM") or "0")
local stop = tonumber(os.getenv("STOP_AT") or "60")
local ei, di, nextsnap = 1, 1, snapfrom
local state = {}
emu.register_frame_done(function()
  local m = manager.machine; local t = m.time:as_double()
  while ei <= #events and t >= events[ei][1] do state[events[ei][2]] = events[ei][3]; ei = ei + 1 end
  for n, v in pairs(state) do local f = m.ioport.ports[map[n][1]].fields[map[n][2]]; f:set_value(v) end
  local pk = os.getenv("POKE")   -- "from:to:value": hold the track-number words at value during the window
  if pk then
    local a,b,v = pk:match("([%d%.]+):([%d%.]+):(%d+)")
    if t >= tonumber(a) and t <= tonumber(b) then
      local sh = m.memory.shares[":ram_base"]
      sh:write_u32(0xe481*4, tonumber(v)); sh:write_u32(0xe634*4, tonumber(v))
    end
  end
  local pks = os.getenv("POKES")   -- "from:to:wordaddr(hex):value;..." held every frame inside the window
  if pks then
    local sh = m.memory.shares[":ram_base"]
    for a,b,ad,v in pks:gmatch("([%d%.]+):([%d%.]+):(%x+):(%d+)") do
      if t >= tonumber(a) and t <= tonumber(b) then sh:write_u32(tonumber(ad,16)*4, tonumber(v)) end
    end
  end
  if t >= nextsnap then m.video:snapshot(); nextsnap = nextsnap + snapevery end
  if di <= #dumps and t >= dumps[di] then
    for tag, share in pairs(m.memory.shares) do
      if tag == ":ram_base" or (not os.getenv("RAM_ONLY") and (tag == ":textureram" or tag == ":paletteram")) then
        local f = io.open(string.format("dump/%s_%04d%s.bin", os.getenv("TAG") or "run", dumps[di], tag:gsub(":", "_")), "wb")
        local chunk = {}
        for i = 0, share.size - 1 do
          chunk[#chunk+1] = string.char(share:read_u8(i))
          if #chunk == 65536 then f:write(table.concat(chunk)); chunk = {} end
        end
        f:write(table.concat(chunk)); f:close()
      end
    end
    print("dumped", dumps[di]); di = di + 1
  end
  if t >= stop then m:exit() end
end)
