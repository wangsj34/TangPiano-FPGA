import tkinter as tk
import piano
from scope_ui import COLORS
import threading, queue
from datetime import datetime
BG='#101d2b'
MINT='#6ee7c4'
DIM='#acc0d0'
KEYS=piano.KEYS.upper()
class Studio:
    def __init__(self,r):
        self.r=r
        self.port=None
        self.busy=False
        self.down=set()
        self.active=None
        self.lit={}
        self.selected=set()
        self.mouse=None
        self.retry=None
        self.attempts=0
        self.sustain=tk.BooleanVar(value=True)
        self.fade=tk.StringVar(value="200 ms")
        r.title('琴键  ·  Tang 15')
        r.configure(bg=BG)
        r.geometry('960x420')
        r.minsize(790,400)
        def label(s,size,color):
            return tk.Label(r,text=s,font=('Microsoft YaHei UI',size,'bold'),fg=color,bg=BG)
        label('TANG   /   15     数学合成',18,'white').place(x=26,y=18)
        self.status=label('',11,MINT)
        self.status.place(relx=1,x=-28,y=28,anchor='ne')
        self.note=label('按下字母键，或点击下方琴键',13,DIM)
        self.note.place(x=26,y=73)
        self.telemetry=label('声部 0/8   ·   音量 100%   ·   连接检查中',10,DIM)
        self.telemetry.place(x=26,y=96)
        self.mode=label('模式：手动演奏',10,DIM)
        self.mode.place(x=330,y=96)
        self.meter=tk.Canvas(r,width=150,height=14,bg='#203345',highlightthickness=0)
        self.meter.place(x=520,y=96)
        self.meter.create_rectangle(0,0,3,14,fill=MINT,outline='',tags='level')
        self.voice_text=label('声部状态  ·  ○ ○ ○ ○ ○ ○ ○ ○',10,DIM)
        self.voice_text.place(x=690,y=96)
        self.canvas=c=tk.Canvas(r,bg=BG,highlightthickness=0)
        c.place(x=24,y=121,relwidth=1,width=-48,relheight=1,height=-214)
        c.bind('<Configure>',self.draw)
        c.bind('<ButtonPress-1>',self.click)
        for i,(title,fn) in enumerate([('空格   停音',self.stop),('重新连接',self.connect),('八音测试',self.preset)]):
            tk.Button(r,text=title,command=fn,bg='#263d52',fg='white',activebackground=MINT,relief='flat',font=('Microsoft YaHei UI',10),width=12,pady=6,takefocus=False).place(x=26+121*i,rely=1,y=-64)
        label('八声部数学合成   /   C4 – C6',10,DIM).place(relx=1,x=-26,rely=1,y=-46,anchor='e')
        for ix,(label_text,group) in enumerate([('C 大三',(0,2,4)),('A 小三',(5,7,9))]):
            tk.Button(r,text=label_text,command=lambda g=group:self.preset(g),bg='#26485a',fg='white',relief='flat',takefocus=False).place(x=370+ix*100,y=24,width=88,height=30)
        r.bind('<KeyPress>',self.press)
        r.bind('<KeyRelease>',self.keyup)
        c.bind('<ButtonRelease-1>',self.mouseup)
        c.bind('<Button-3>',self.select_note)
        self.chord=tk.Button(r,text='合奏  0/8',command=self.trigger,bg='#ffd78a',fg=BG,relief='flat',font=('Microsoft YaHei UI',10,'bold'),takefocus=False)
        self.chord.place(relx=1,x=-430,y=72,width=100,height=31)
        tk.Checkbutton(r,text='延音',variable=self.sustain,command=self.settings,bg=BG,fg=MINT,selectcolor=BG,activebackground=BG,activeforeground=MINT,font=('Microsoft YaHei UI',11),takefocus=False).place(relx=1,x=-315,y=72)
        tk.Label(r,text='松键淡出',font=('Microsoft YaHei UI',10),bg=BG,fg=DIM).place(relx=1,x=-218,y=77)
        tk.OptionMenu(r,self.fade,'100 ms','200 ms','300 ms',command=self.settings).place(relx=1,x=-135,y=71,width=106)
        r.bind('<FocusOut>',lambda e:r.after_idle(self.blur))
        r.protocol('WM_DELETE_WINDOW',self.close)
        r.after(100,self.connect)
    def draw(self,event=None):
        c=self.canvas
        c.delete('all')
        w=c.winfo_width()/15
        h=c.winfo_height()
        for i,k in enumerate(KEYS):
            x=i*w
            color=COLORS[i] if i in self.lit or (hasattr(self,'scope') and self.scope.mask&(1<<i)) else ('#dcf5ef' if i%7==0 else '#f6f5ef')
            c.create_rectangle(x+2,1,x+w-2,h-4,fill=color,outline='')
            if i in self.selected:
                c.create_rectangle(x+3,2,x+w-3,10,fill='#f5a623',outline='')
            c.create_text(x+w/2,28,text=piano.NOTES[i],fill='#406271',font=('Segoe UI',11))
            c.create_text(x+w/2,h-44,text=k,fill=BG,font=('Segoe UI',19,'bold'))
    def select_note(self,e):
        self.r.focus_set()
        i=min(14,max(0,e.x*15//self.canvas.winfo_width()))
        if i in self.selected:self.selected.remove(i)
        elif len(self.selected)<8:self.selected.add(i)
        else:self.r.bell()
        self.chord.config(text=f'合奏  {len(self.selected)}/8')
        self.draw()
    def trigger(self):
        self.r.focus_set()
        if not self.selected or self.busy:return
        if self.running:self.stop()
        mask=sum(1<<i for i in self.selected)
        data=bytes([175]+[96+((mask>>k)&15) for k in (12,8,4,0)])
        if self.send(data):
            for i in sorted(self.selected):self.light(i)
    def preset(self,group=(0,2,4,6,7,9,11,14)):
        self.selected=set(group)
        self.chord.config(text=f'合奏  {len(group)}/8')
        self.trigger()
    def click(self,e):
        self.r.focus_set()
        self.mouse=min(14,max(0,e.x*15//self.canvas.winfo_width()))
        self.play(self.mouse)
    def press(self,e):
        k=e.keycode
        if k in self.down or e.state&0x20004:return
        self.down.add(k)
        if k==32:self.stop()
        elif k==13:self.trigger()
        elif k==27:
            self.selected.clear()
            self.chord.config(text='合奏  0/8')
            self.stop()
        elif 65<=k<=90 and chr(k) in KEYS:self.play(KEYS.index(chr(k)))
    def settings(self,*args):
        self.r.focus_set()
        self.send(bytes([160+int(self.sustain.get()),176+int(self.fade.get()[0])-1]))
    def keyup(self,e):
        if e.keycode not in self.down:return
        self.down.discard(e.keycode)
        if 65<=e.keycode<=90 and chr(e.keycode) in KEYS:
            i=KEYS.index(chr(e.keycode))
            if i!=self.mouse:self.off(i)
    def mouseup(self,e):
        i,self.mouse=self.mouse,None
        if i is not None and ord(KEYS[i]) not in self.down:self.off(i)
    def blur(self):
        if self.r.focus_displayof() is None and not getattr(self,'running',False):
            self.down.clear()
            self.mouse=None
            for i in list(self.lit):self.off(i)
    def off(self,i):
        self.send(bytes([144+i]))
        if i in self.lit:
            self.r.after_cancel(self.lit.pop(i))
            self.show_notes()
    def show_notes(self):
        self.active=next(reversed(self.lit),None)
        self.note.config(text=('  '.join(piano.NOTES[i] for i in self.lit) or '右键选音  ·  回车合奏  ·  Esc 清选'))
        self.telemetry.config(text='声部 %d/8   ·   音量 100%%   ·   %s' % (len(self.lit), '已连接' if self.port else '未连接'))
        marks=['●' if i in self.lit else '○' for i in range(8)]
        self.voice_text.config(text='声部状态  ·  '+' '.join(marks))
        self.meter.coords('level',0,0,max(3,min(150,len(self.lit)*18)),14)
        self.draw()
    def log(self,ex):
        try:
            with (piano.ROOT/'serial.log').open('a',encoding='utf8') as f:
                print(datetime.now(),repr(ex),file=f)
        except OSError:pass
    def recover(self,ex):
        self.log(ex)
        self.release()
        self.clear()
        if self.attempts<5 and self.retry is None:
            self.attempts+=1
            self.status.config(text=f'COM6 通信异常，自动重连 {self.attempts}/5')
            self.retry=self.r.after(1100,self.connect)
        else:self.status.config(text='COM6 不可用，请检查 USB 和串口占用')
    def send(self,data):
        if not self.port or self.busy:return False
        try:
            if self.port.write(data)!=len(data):raise OSError('串口写入为空')
            return True
        except OSError as ex:
            self.recover(ex)
            return False
    def play(self,i):
        if self.send(bytes([128+i])):self.light(i)
    def light(self,i):
            if i in self.lit:self.r.after_cancel(self.lit.pop(i))
            if len(self.lit)>=8:self.off(next(iter(self.lit)))
            self.lit[i]=self.r.after(4194,lambda:self.off(i))
            self.show_notes()
    def clear(self):
        for job in self.lit.values():self.r.after_cancel(job)
        self.lit.clear()
        self.down.clear()
        self.mouse=None
        self.show_notes()
    def stop(self):
        self.send(b'!')
        self.clear()
    def release(self):
        p,self.port=self.port,None
        if p:
            try:p.close()
            except OSError as ex:self.log(ex)
    def connect(self):
        if self.retry is not None:self.r.after_cancel(self.retry)
        self.retry=None
        if self.busy:return
        self.release()
        self.clear()
        try:
            self.port=piano.connect()
            self.port.timeout=.6
            self.port.write_timeout=.3
            self.port.reset_input_buffer()
            self.port.write(b'!V')
            reply=self.port.read(1)
            if reply==b'M':
                self.attempts=0
                self.status.config(text='●   COM6    已就绪')
                self.telemetry.config(text=f'声部 {len(self.lit)}/8   ·   音量 100%   ·   已连接')
                self.mode.config(text='模式：手动演奏')
                self.settings()
                return
            self.release()
            self.status.config(text='请点烧录合成版，或检查 COM6')
        except OSError as ex:self.recover(ex)
    def close(self):
        if self.busy:return
        self.stop()
        self.release()
        self.r.destroy()
if __name__=='__main__':
    root=tk.Tk()
    app=Studio(root)
    root.mainloop()



