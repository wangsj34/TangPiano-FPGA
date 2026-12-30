import wave,numpy as np
b=np.frombuffer(wave.open('fpga_c4_capture.wav','rb').readframes(512),'<i2').astype(float)
with wave.open('../piano_refine/C4_real_harmonics.wav','rb') as w:r=np.frombuffer(w.readframes(w.getnframes()),'<i2').astype(float)
t=0.008+np.arange(len(b))/23437.5; rr=np.interp(t,np.arange(len(r))/48000,r)
for name,x in [('board',b),('wav',rr)]:
 env=np.convolve(np.abs(x),np.ones(16)/16,'same'); print(name,'peak',round(max(abs(x))),'rms',round(np.sqrt(np.mean(x*x))), 'first64',round(np.sqrt(np.mean(x[:64]**2))), 'last64',round(np.sqrt(np.mean(x[-64:]**2))))
print('corr normalized',round(np.corrcoef((b-b.mean())/max(abs(b)),(rr-rr.mean())/max(abs(rr)))[0,1],3))

