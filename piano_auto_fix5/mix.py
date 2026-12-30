import numpy as np
def chord(group):
 y=np.load('all.npy')[list(group)].astype(int).sum(0)
 y=np.where(y>24000,24000+((y-24000)>>3),np.where(y< -24000,-24000+((y+24000)>>3),y))
 return np.clip(y,-32768,32767).astype('<i2')
if __name__=='__main__':np.savetxt('test.hex',chord(range(8))[:1024].astype('uint16'),fmt='%04x')
