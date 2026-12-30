import wave,numpy as np
b=np.frombuffer(wave.open('fpga_c4_capture.wav','rb').readframes(512),'<i2').astype(float)
with wave.open('C4_fpga_model.wav','rb') as w:m=np.frombuffer(w.readframes(w.getnframes()),'<i2').astype(float)
def e(x):return np.sqrt(np.convolve(x*x,np.ones(32)/32,'same'))
eb=e(b)
best=(-9,None)
for off in range(0,1000):
 x=m[off:off+len(b)]
 if len(x)<len(b):break
 c=np.corrcoef(eb,e(x))[0,1]
 if c>best[0]:best=(c,off)
print('best envelope corr',best,'offset_ms',best[1]/23438*1000)
