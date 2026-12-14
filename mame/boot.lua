-- Get through first-boot calibration by sweeping the analog controls and pulsing Enter; snapshot along the way.
local function fld(port, name) return manager.machine.ioport.ports[port].fields[name] end
local nextsnap = 0
local stop = tonumber(os.getenv("STOP_AT") or "90")
local cal = tonumber(os.getenv("CAL_UNTIL") or "40")
emu.register_frame_done(function()
  local m = manager.machine; local t = m.time:as_double()
  local enter, wheel, gas, brake = fld(":IN0","Enter"), fld(":WHEEL","Paddle"), fld(":ACCEL","P1 Pedal 1"), fld(":BRAKE","P1 Pedal 2")
  if t > 8 and t < cal then
    local ph = (t % 4) / 4                       -- 4 s cycle
    if ph < 0.25 then wheel:set_value(16) gas:set_value(255) brake:set_value(255)
    elseif ph < 0.5 then wheel:set_value(240) gas:set_value(0) brake:set_value(0)
    else wheel:set_value(128) gas:set_value(0) brake:set_value(0) end
    enter:set_value((ph > 0.8 and ph < 0.9) and 1 or 0)
  else
    wheel:set_value(128) gas:set_value(0) brake:set_value(0) enter:set_value(0)
  end
  if t >= nextsnap then m.video:snapshot(); nextsnap = nextsnap + 6 end
  if t >= stop then m:exit() end
end)
