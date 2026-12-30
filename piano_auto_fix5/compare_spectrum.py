import wave,numpy as np

def load(p):
 with wave.open(p,'rb') as w:return np.frombuffer(w.readframes(w.getnframes()),'<i2').astype(float),w.getframerate()
cap,_=load('outputs/piano_refine/fpga_c4_capture.wav'); ref,_=load('outputs/piano_refine/C4_real_harmonics.wav')
# reference resampled to scope rate
n=len(cap);t=np.arange(n)/23437.5;rr=np.interp(t,np.arange(len(ref))/48000,ref)
def harm(x,sr):
 x=x-x.mean();N=8192;sp=np.abs(np.fft.rfft(x*np.hanning(len(x)),N));
 out=[]
 for f in [262.25,524.5,787.125,1050.625,1315.25,1581.375]:
  i=round(f*N/sr);out.append(round(float(sp[i]/max(sp)),3))
 return out
print('capture harm',harm(cap,23437.5),'reference',harm(rr,23437.5))
print('normalized rms',round(np.sqrt(np.mean((cap/cap.max())**2)),4),round(np.sqrt(np.mean((rr/rr.max())**2)),4))
