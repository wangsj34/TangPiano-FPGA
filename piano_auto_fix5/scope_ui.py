import tkinter as tk
import numpy as np
from time import monotonic
from math import sin
import struct
COLORS=['#49e9be','#4ce2d1','#4adce5','#52cafa','#74b7ff','#98a6ff','#b79bff','#ce8fff','#ea92f6','#fa94cc','#ff969e','#ffa07e','#ffb86a','#ffcc70','#ffe396']
def shade(color,f):
    return '#'+''.join(f'{int(int(color[k:k+2],16)*f):02x}' for k in (1,3,5))
class Scope:
    def __init__(self,app):
        self.app=app
        self.c=tk.Canvas(app.r,bg='#091626',highlightthickness=0)
        self.c.place(x=24,y=226,relwidth=1,width=-48,relheight=1,height=-755)
        self.c.bind('<Button-1>',lambda e:app.r.focus_set())
        self.notes=[];self.on={};self.mask=0
        self.x=np.zeros(512);self.window=np.hanning(512)
        self.edges=np.unique(np.rint(np.geomspace(3,1024,70)).astype(int))
        self.bars=np.zeros(len(self.edges)-1)
        self.last=0;self.frames=0;self.errors=0
        self.c.after(50,self.draw)
    def accept(self,data):
        if len(data)!=1033 or data[:2]!=b'\xa5\x5a' or np.bitwise_xor.reduce(np.frombuffer(data,'u1')):
            self.errors+=1
            raise ValueError('回传包校验失败')
        mask,hits,flag,lo=struct.unpack_from('<HHBB',data,2)
        self.rec_status=(bool(mask&32768),bool(hits&32768),bool((mask|hits)&32767))
        mask&=32767
        hits&=32767
        now=self.last=monotonic()
        self.frames+=1
        for i in range(15):
            bit=1<<i
            if i in self.on and (hits&bit or not mask&bit):
                obj=self.on.pop(i);obj[2]=max(obj[1]+.065,now)
            if hits&bit or (mask&bit and i not in self.on):
                item=[i,now,None if mask&bit else now+.075]
                self.notes.append(item)
                if mask&bit:self.on[i]=item
        if self.mask!=mask:
            self.mask=mask
            self.app.draw()
        self.x=np.frombuffer(data[8:-1],'<i2').astype(float)/32768
        fft=np.abs(np.fft.rfft(self.x*self.window,2048))/128
        amps=np.maximum.reduceat(fft,self.edges)[:-1]
        self.bars=np.maximum(self.bars*.82,np.clip(1+20*np.log10(amps+1e-8)/65,0,1))
        return flag,((flag&3)<<8)+lo
    def draw(self):
        c=self.c
        c.after(30,self.draw)
        w,h=c.winfo_width(),c.winfo_height()
        if w<80 or h<80 or not c.winfo_ismapped():return
        now=monotonic()
        live=now-self.last<.35
        if not live:
            self.bars*=.7;self.x*=.5
            if self.mask:
                self.mask=0;self.app.draw()
            for a in self.on.values():a[2]=now
            self.on.clear()
        c.delete('all')
        split=w//2
        top=min(137,int(h*.45))
        for j,title,sub in [(0,'波形','PCM    /    21.8 ms'),(1,'频谱','FFT    /    34 Hz – 11.7 kHz')]:
            x=j*split
            c.create_rectangle(x+2,0,x+split-2,top,fill='#12253b',outline='')
            c.create_text(x+16,16,text=title,anchor='w',fill='#e1edff',font=('Microsoft YaHei UI',10,'bold'))
            c.create_text(x+split-16,16,text=sub,anchor='e',fill='#88acc9',font=('Segoe UI',9))
            for y in np.linspace(32,top-10,3):c.create_line(x+13,y,x+split-13,y,fill='#21394e')
        coords=np.column_stack((np.linspace(13,split-13,512),(top+22)/2-self.x*(top-42)*.5)).ravel()
        c.create_line(*coords,fill='#51eac2',width=1.6)
        step=(split-26)/len(self.bars)
        for i,b in enumerate(self.bars):
            x=split+13+i*step
            c.create_rectangle(x,top-10-max(2,b*(top-44)),x+step*.74,top-10,fill=COLORS[i*15//len(self.bars)],outline='')
        pitch=w/15;speed=max(95,(h-top)/1.65)
        for i in range(15):
            x=pitch*i
            c.create_line(x,top+3,x,h,fill='#1d3449')
            if self.mask&(1<<i):c.create_rectangle(x+2,top+3,x+pitch-2,h,fill=shade(COLORS[i],.18),outline='')
        self.notes=[o for o in self.notes if o[2]==None or now-o[2]<(h-top)/speed]
        for i,start,end in self.notes:
            x=(i+.5)*pitch;y=max(top+4,h-(now-start)*speed-5)
            bottom=h if end is None else min(h,h-(now-end)*speed)
            if y>=bottom:continue
            color=COLORS[i]
            pad=pitch*.32
            c.create_rectangle(x-pad-3,y,x+pad+3,bottom,fill=shade(color,.35),outline='')
            c.create_rectangle(x-pad,y,x+pad,bottom,fill=color,outline='')
            c.create_line(x-pad,y+1,x+pad,y+1,fill='white',width=2)
            if now-start<.38:
                for j in range(5):
                    u=(now-start)/.38
                    px=x+sin(j*12+i)*u*pitch*.65;py=h-3-u*(24+9*j)
                    c.create_oval(px-2,py-2,px+2,py+2,fill=shade(color,1-u*.7),outline='')
        if not self.notes:
            c.create_text(w/2,(top+h)/2,text='FPGA  ●  已连接     /     按下琴键或播放曲谱' if live else '等待 FPGA 音频回传',font=('Microsoft YaHei UI',10),fill='#8caac7')
        c.create_line(0,h-2,w,h-2,fill='#58dcbf',width=2)
