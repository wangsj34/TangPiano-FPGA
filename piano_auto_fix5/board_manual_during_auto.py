import serial,time,struct
with serial.Serial('COM6',1000000,timeout=1) as s:
 s.write(b'!');time.sleep(.05);s.write(b'P');time.sleep(.15)
 s.write(bytes([128]));time.sleep(.05);s.write(b'Z');b=s.read(1033)
 print('packet',len(b),'mask',hex(struct.unpack_from('<H',b,2)[0]&0x7fff),'hits',hex(struct.unpack_from('<H',b,4)[0]&0x7fff),'flags',b[6])
 s.write(b'!')
