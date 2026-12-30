import wave,numpy as np
b=np.frombuffer(wave.open('fpga_c4_capture.wav','rb').readframes(512),'<i2').astype(float)
with wave.open('../piano_refine/C4_real_harmonics.wav','rb') as w:r=np.frombuffer(w.readframes(w.getnframes()),'<i2').astype(float)
t=.008+np.arange(len(b))/23437.5;rr=np.interp(t,np.arange(len(r))/48000,r)
def h(x):
 N=8192;sp=np.abs(np.fft.rfft((x-x.mean())*np.hanning(len(x)),N));return [round(float(sp[round(f*N/23437.5)]/max(sp)),3) for f in [262.25,524.5,787.125,1050.625,1315.25,1581.375]]
print('board',h(b),'wav',h(rr),'peak',round(max(abs(b))),round(max(abs(rr))))
