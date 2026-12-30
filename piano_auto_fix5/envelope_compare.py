import wave,numpy as np
b=np.frombuffer(wave.open('fpga_c4_capture.wav','rb').readframes(512),'<i2').astype(float)
with wave.open('../piano_refine/C4_real_harmonics.wav','rb') as w:r=np.frombuffer(w.readframes(w.getnframes()),'<i2').astype(float)
t=.008+np.arange(len(b))/23437.5;rr=np.interp(t,np.arange(len(r))/48000,r)
def env(x):return np.sqrt(np.convolve(x*x,np.ones(32)/32,'same'))
eb=env(b);er=env(rr);eb/=max(eb);er/=max(er)
print('env corr',np.corrcoef(eb,er)[0,1]);print('board env first/mid/end',eb[32],eb[128],eb[256],eb[480]);print('wav env first/mid/end',er[32],er[128],er[256],er[480])
