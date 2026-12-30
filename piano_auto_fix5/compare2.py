import wave,numpy as np
cap=np.frombuffer(wave.open('fpga_c4_capture.wav','rb').readframes(512),'<i2').astype(float)
with wave.open('C4_refine2.wav','rb') as w: ref=np.frombuffer(w.readframes(w.getnframes()),'<i2').astype(float)
t=np.arange(len(cap))/23437.5; rr=np.interp(t,np.arange(len(ref))/48000,ref)
for name,x in [('board',cap),('target',rr)]:
 N=8192;sp=np.abs(np.fft.rfft((x-x.mean())*np.hanning(len(x)),N));
 out=[]
 for f in [262.25,524.5,787.125,1050.625,1315.25,1581.375]:out.append(round(float(sp[round(f*N/23437.5)]/max(sp)),3))
 print(name,'harm',out,'peak',round(max(abs(x))),'rms',round(np.sqrt(np.mean(x*x)),1))
