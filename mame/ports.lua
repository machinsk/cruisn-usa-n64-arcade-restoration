local done=false
emu.register_frame_done(function()
  if done then return end
  done=true
  for tag, port in pairs(manager.machine.ioport.ports) do
    for name, field in pairs(port.fields) do
      print("field", tag, name, field.mask, field.defvalue, field.is_analog and "analog" or "digital", field.minvalue or "", field.maxvalue or "")
    end
  end
  manager.machine:exit()
end)
