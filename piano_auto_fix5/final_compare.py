import wave,numpy as np
b=np.frombuffer(wave.open('fpga_c4_capture.wav','rb').readframes(512),'<i2').astype(float)
with wave.open('C4_fpga_model.wav','rb') as w:m=np.frombuffer(w.readframes(w.getnframes()),'<i2').astype(float)
for off in [21]:
 x=m[off:off+len(b)];print('wave corr',np.corrcoef((b-b.mean())/max(abs(b)),(x-x.mean())/max(abs(x)))[0,1]);print('scale',np.dot(b,x)/np.dot(x,x),'rms',np.sqrt(np.mean(b*b)),np.sqrt(np.mean(x*x)))
