import serial,time,numpy as np
with serial.Serial("COM6",1000000,timeout=1) as s:
 time.sleep(.25);s.reset_input_buffer()
 def state():
  s.write(b'Z');d=s.read(1033)
  assert len(d)==1033 and not np.bitwise_xor.reduce(np.frombuffer(d,'u1'))
  flag=d[6];mask=int.from_bytes(d[2:4],'little');peak=max(abs(np.frombuffer(d[8:-1],'<i2')))
  print(hex(flag),d[7],mask,peak)
  return flag,d[7],mask,peak
 assert state()[:2]==(0x88,0)
 for cmd,flag,mask in [(b'T',0xc8,133),(b'K',0xcc,145),(b'J',0xc8,133)]:
  s.write(cmd);time.sleep(.2);v=state()
  assert v[:3]==(flag,0,mask) and v[3]>0
  s.write(b'T');time.sleep(.06);v=state();assert v[0]==flag+32 and v[3]==0
  s.write(b'T');time.sleep(.12);v=state();assert v[0]==flag and v[3]>0
 s.write(b'!');time.sleep(.08);assert state()[0]==0x88
