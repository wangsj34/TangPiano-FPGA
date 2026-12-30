import wave,numpy as np
b=np.frombuffer(wave.open('fpga_c4_capture.wav','rb').readframes(512),'<i2').astype(float)
with wave.open('C4_fpga_model.wav','rb') as w:r=np.frombuffer(w.readframes(w.getnframes()),'<i2').astype(float)
# capture window is approximately 8-30 ms after trigger
rr=r[round(.008*23438):round(.008*23438)+len(b)]
def e(x):return np.sqrt(np.convolve(x*x,np.ones(32)/32,'same'))
for name,x in [('board',b),('model',rr)]:
 print(name,'peak',round(max(abs(x))),'rms',round(np.sqrt(np.mean(x*x))),'e', [round(v,3) for v in (e(x)/max(e(x)))[32::128]])
print('corr waveform',round(np.corrcoef((b-b.mean())/max(abs(b)),(rr-rr.mean())/max(abs(rr)))[0,1],3))
print('corr envelope',round(np.corrcoef(e(b),e(rr))[0,1],3))
