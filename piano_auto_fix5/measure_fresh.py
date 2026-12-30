import serial,time,numpy as np
with serial.Serial('COM6',1000000,timeout=1) as s:
 s.write(bytes([33,255,0]));time.sleep(.1)
 for d in [.18,.5,1.0]:
  s.write(b'!\xff\x00');time.sleep(.03);s.write(bytes([175,96,96,96,97]));time.sleep(d);s.write(b'Z');b=s.read(1033);x=np.frombuffer(b[8:-1],'<i2').astype(float);print(d,round(max(abs(x))),round(np.sqrt(np.mean(x*x))))
 s.write(b'!\xff\x00')
