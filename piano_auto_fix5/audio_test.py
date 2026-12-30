import numpy as np, time, serial
from mix import chord
g=[0,2,4,6,7,9,11,14]
mask=sum(1<<i for i in g)
cmd=bytes([175]+[96+((mask>>k)&15) for k in (12,8,4,0)])
with serial.Serial('COM6',1000000,timeout=.7) as s:
 def get():
  s.write(b'Z');buf=s.read(1033)
  assert len(buf)==1033 and not np.bitwise_xor.reduce(np.frombuffer(buf,'u1'))
  assert int.from_bytes(buf[2:4],'little')==mask
  return np.frombuffer(buf[8:-1],'<i2')
 try:
  time.sleep(.18)
  x=chord(g).astype(int)
  for v in (64,32,0):
   s.write(bytes([33,192+min(v,63),0]));time.sleep(.04);s.write(cmd);time.sleep(.12)
   y=get()
   z=(x*v)>>6
   av=((z[1:]+z[:-1])>>1).astype('<i2')
   assert any(y.tobytes() in av[i::2].tobytes() for i in range(2))
   print(v,abs(y).max(),'exact')
  s.write(b'!\xff\x1f');time.sleep(.05);s.write(cmd);time.sleep(.15)
  y=get()
  av=((x[1:]+x[:-1])>>1).astype("<i2")
  assert abs(y).max()>100 and not any(y.tobytes() in av[i::2].tobytes() for i in range(2))
  print('wet peak',abs(y).max())
 finally:s.write(b'!\xff\x00')
