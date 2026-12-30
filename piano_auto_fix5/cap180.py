import serial,time,numpy as np,wave,struct
p='COM6'
with serial.Serial(p,1000000,timeout=1) as s:
 time.sleep(.2)
 # volume 32, C4 key bit 0
 s.write(bytes([33,255,0]));time.sleep(.05)
 s.write(bytes([175,96,96,96,97]));time.sleep(.18)
 s.write(b'Z');buf=s.read(1033)
 print('bytes',len(buf),'head',buf[:8].hex())
 if len(buf)>=1033:
  y=np.frombuffer(buf[8:-1],'<i2').copy()
  print('samples',len(y),'peak',int(np.max(np.abs(y))),'rms',float(np.sqrt(np.mean(y.astype(float)**2))))
  with wave.open('fpga_c4_capture.wav','wb') as w:
   w.setnchannels(1);w.setsampwidth(2);w.setframerate(48000);w.writeframes(y.tobytes())
 s.write(b'!\xff\x00')




