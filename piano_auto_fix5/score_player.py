from scope_ui import Scope
from time import monotonic
from studio import Studio, BG, MINT, DIM, tk, piano
from tkinter import filedialog, messagebox
from pathlib import Path
from protocol import tempo,packet
import re

LIB=Path(__file__).resolve().parent/'scores'
SOLO=LIB/'小星星.txt'
CANON=LIB/'卡农_C大调.txt'
STAR=LIB/'小星星_和弦版.txt'

def parse(text):
    bpm=100
    events=[]
    for line,row in enumerate(text.splitlines(),1):
        row=row.partition('#')[0]
        header=re.fullmatch(r'\s*BPM\s*=\s*(\d+)\s*',row,re.I)
        if header:
            bpm=int(header[1])
            if not 30<=bpm<=240:raise ValueError('BPM 范围为 30 到 240')
            continue
        for m in re.finditer(r'\[[^\]]*\][^\s|｜]*|[^\s|｜]+',row):
            s=m[0].replace('’',"'")
            end=f'{line}.{m.end()}'
            if s=='-' and events:
                events[-1][1]+=1
                events[-1][3]=end
                continue
            n=re.fullmatch(r"([0-7]'{0,2}|\[[^\]]+\])(?:/(1|2|4|8|16))?(\.?)",s)
            err=f'第 {line} 行第 {m.start()+1} 列无法识别「{s}」'
            if not n:raise ValueError(err)
            chord=n[1].startswith('[')
            names=re.split(r'[,，+\s]+',n[1][1:-1].strip()) if chord else [n[1]]
            group=[]
            for name in names:
                if name=='0' and not chord:group.append(-1);continue
                if not re.fullmatch(r"[1-7]'{0,2}",name):raise ValueError(err)
                key=int(name[0])-1+7*(len(name)-1)
                if key>14 or key in group:raise ValueError(err+'，请检查音域或重复音')
                group.append(key)
            if len(group)>8:raise ValueError(f'第 {line} 行和弦超过八声部')
            events.append([tuple(group) if chord else group[0],(1.5 if n[3] else 1)/int(n[2] or 1),f'{line}.{m.start()}',end])
    if not events:raise ValueError('请先输入简谱')
    return bpm,events

class Player(Studio):
    def __init__(self,r):
        super().__init__(r)
        r.title('Tang 15  ·  八声部合成 · 录制与演奏')
        r.geometry(f'{min(1180,r.winfo_screenwidth()-60)}x{min(1060,r.winfo_screenheight()-100)}')
        r.minsize(920,740)
        for w in r.winfo_children():
            if w.place_info().get('rely')=='1':w.place_configure(y=int(w.place_info()['y'])-330)
        self.canvas.place_configure(rely=1,y=-529,relheight=0,height=106)
        self.scope=Scope(self)
        self.receiving=False
        self.packet_start=0
        r.bind("<F11>",lambda event:self.expand())
        self.volume=tk.IntVar(value=100)
        self.reverb=tk.IntVar(value=0)
        self.bypass=False
        strip=tk.Frame(r,bg='#192c40')
        strip.place(x=25,y=116,relwidth=1,width=-50,height=52)
        self.fxlabels=[]
        for x,title,var in [(0,'音量',self.volume),(.37,'混响',self.reverb)]:
            label=tk.Label(strip,bg='#192c40',fg=MINT,font=('Microsoft YaHei UI',10,'bold'))
            label.place(relx=x,x=10,y=13)
            self.fxlabels.append(label)
            tk.Scale(strip,variable=var,from_=0,to=100,showvalue=False,orient='horizontal',
                     bg='#192c40',activebackground=MINT,troughcolor=BG,highlightthickness=0,
                     sliderlength=17,borderwidth=1,takefocus=False,command=self.fx_changed).place(relx=x,x=100,y=15,relwidth=.36,width=-108)
        self.ab=tk.Button(strip,text='切到原声',command=self.toggle_fx,relief='flat',bg=MINT,fg=BG,takefocus=False)
        self.ab.place(relx=.75,y=10,relwidth=.13,height=32)
        tk.Button(strip,text='复位',command=self.reset_fx,bg='#304960',fg='white',relief='flat',takefocus=False).place(relx=.9,y=10,relwidth=.085,height=32)
        self.fx_changed()
        self.running=self.paused=False
        self.job=None
        panel=tk.Frame(r,bg='#192c40')
        panel.place(x=25,rely=1,y=-329,relwidth=1,width=-50,height=310)
        def button(x,y,title,fn,accent=False):
            b=tk.Button(panel,text=title,command=fn,relief='flat',bg=MINT if accent else '#304960',fg=BG if accent else 'white',font=('Microsoft YaHei UI',10,'bold'),takefocus=False)
            b.place(x=x,y=y,width=96,height=34)
            return b
        self.title=tk.Label(panel,bg='#192c40',fg=MINT,font=('Microsoft YaHei UI',13,'bold'))
        self.title.place(x=16,y=14)
        self.box=tk.Text(panel,bg=BG,fg='white',insertbackground=MINT,font=('Consolas',13),relief='flat',padx=10,pady=6,undo=True)
        self.box.place(x=16,y=52,relwidth=.55,width=-16,height=202)
        self.box.tag_configure('now',background=MINT,foreground=BG)
        self.box.bind('<Escape>',lambda e:r.focus_set())
        right=tk.Frame(panel,bg='#192c40')
        right.place(relx=.57,y=12,relwidth=.42,height=245)
        outer=panel
        panel=right
        tk.Button(outer,text='卡农',command=lambda:self.open(CANON),bg='#304960',fg='white',relief='flat',takefocus=False).place(relx=.55,x=-190,y=11,width=90,height=32)
        button(0,0,'小星星和弦',lambda:self.open(STAR))
        tk.Button(outer,text='单音版',command=lambda:self.open(SOLO),bg='#304960',fg='white',relief='flat',takefocus=False).place(relx=.55,x=-92,y=11,width=90,height=32)
        button(103,0,'导入 TXT',self.open)
        button(206,0,'另存为',self.save)
        button(0,51,'▶  播放',self.start,True)
        self.pausebtn=button(103,51,'暂停',self.pause)
        button(206,51,'停止',self.stop)
        self.loop=tk.BooleanVar()
        tk.Checkbutton(right,text='循环',variable=self.loop,command=self.sync_loop,bg='#192c40',fg='white',selectcolor=BG,activebackground='#192c40',activeforeground=MINT,takefocus=False).place(x=0,y=105)
        self.speed=tk.Scale(right,from_=30,to=240,orient='horizontal',label='速度  BPM',length=216,bg='#192c40',fg=MINT,troughcolor=BG,highlightthickness=0,command=self.tempo,takefocus=False)
        self.speed.place(x=83,y=94)
        self.info=tk.Label(right,text='',bg='#192c40',fg=DIM,font=('Microsoft YaHei UI',10))
        self.info.place(x=0,y=174)
        button(0,205,'写入曲谱',self.upload_score)
        tk.Label(right,text='第 16 键  播放 / 暂停',bg='#192c40',fg=MINT,font=('Microsoft YaHei UI',10)).place(x=109,y=211)
        tk.Label(outer,text="[1,3,5] 和弦    [1,3,5]/2 半拍    0 休止    - 延长一拍    1. 附点    1' 高音    Esc 返回键盘",bg='#192c40',fg=DIM,font=('Microsoft YaHei UI',10)).place(x=16,y=271)
        self.bank_text=''
        self.events=[]
        self.pos=-1
        self.failures=0
        from takes import Take
        self.take=Take(self)
        self.rom_events=[parse(path.read_text(encoding='utf-8-sig'))[1] for path in (STAR,CANON)]
        self.source=-1
        self.open(STAR)
        self.r.after(300,self.poll)
        import flash_panel
        flash_panel.install(self)
        self.sheet=outer
        self.controls=[w for w in r.winfo_children() if w.place_info().get('rely')=='1' and w not in (outer,self.canvas)]
        self.expanded=False
        self.switch=tk.Button(r,text='展开舞台',command=self.expand,bg='#304960',fg='white',relief='flat',takefocus=False)
        self.switch.place(x=550,rely=1,y=-394,width=105,height=35)
        self.quick=tk.Button(r,text='播放 / 暂停',command=lambda:self.pause() if self.running else self.start(),bg=MINT,fg=BG,relief='flat',takefocus=False)
        if r.winfo_screenheight()<970:self.expand()
        r.bind('<Configure>',self.fit,add='+')
    def fit(self,event=None):
        if (event is None or event.widget==self.r) and self.r.winfo_height()>300:
            if self.r.winfo_height()<908 and not self.expanded:
                self.scope.c.place_forget()
                self.canvas.place_configure(y=226,rely=0,relheight=1,height=-649)
            else:
                offset=330 if self.expanded else 0
                self.scope.c.place(x=24,y=226,relwidth=1,width=-48,relheight=1,height=-755+offset)
                self.canvas.place_configure(rely=1,y=-529+offset,relheight=0,height=106)
    def expand(self):
        self.expanded=not self.expanded
        offset=330 if self.expanded else 0
        if self.expanded:
            self.sheet.place_forget()
            self.quick.place(x=671,rely=1,y=-64,width=110,height=35)
        else:
            self.sheet.place(x=25,rely=1,y=-329,relwidth=1,width=-50,height=310)
            self.quick.place_forget()
        for w in self.controls:
            y=int(w.place_info()['y'])
            w.place_configure(y=y+(330 if self.expanded else -330))
        self.switch.config(text='显示曲谱' if self.expanded else '展开舞台')
        self.switch.place_configure(y=-394+offset)
        self.canvas.place_configure(y=-529+offset)
        self.fit()
        self.r.focus_set()
    def fx_changed(self,*_):
        v,w=self.volume.get(),self.reverb.get()
        self.fxlabels[0].config(text=f'音量  {v}%')
        self.fxlabels[1].config(text='混响  旁路' if self.bypass else f'混响  {w}%')
        self.ab.config(text='恢复混响' if self.bypass else '切到原声')
        gain=min(63,round(v*64/100))
        mix=0 if self.bypass else min(31,round(w*32/100))
        self.send(bytes([192+gain,mix]))
    def toggle_fx(self):
        self.bypass=not self.bypass
        self.fx_changed()
        self.r.focus_set()
    def reset_fx(self):
        self.bypass=False
        self.volume.set(100)
        self.reverb.set(0)
        self.fx_changed()
        self.r.focus_set()
    def tempo(self,v):
        if self.port:self.send(tempo(int(v)))
        if self.running or self.box['state']=='disabled':return
        text=self.box.get('1.0','end-1c')
        m=re.search(r'(?im)^[ \t]*BPM[ \t]*=[ \t]*(\d+)',text)
        if m:
            if int(m[1])!=int(v):self.box.replace(f'1.0+{m.start(1)}c',f'1.0+{m.end(1)}c',v)
        else:self.box.insert('1.0','BPM='+v+'\n')
    def open(self,path=None):
        self.stop()
        path=path or filedialog.askopenfilename(initialdir=LIB,filetypes=[('简谱','*.txt')])
        if not path:return
        try:
            text=Path(path).read_text(encoding='utf-8-sig')
            bpm,notes=parse(text)
        except (OSError,ValueError) as ex:return messagebox.showerror('无法导入',str(ex))
        self.box.delete('1.0','end')
        self.box.insert('1.0',text.rstrip())
        self.box.edit_reset()
        self.title.config(text=Path(path).stem[:20])
        self.speed.set(bpm)
        self.info.config(text=f'{len(notes)} 组事件   /   {sum(n[1] for n in notes):g} 拍')
        self.r.focus_set()
        if self.port:self.upload_score()
    def save(self):
        self.stop()
        text=self.box.get('1.0','end-1c')
        try:
            parse(text)
            path=filedialog.asksaveasfilename(initialdir=LIB,defaultextension='.txt',filetypes=[('简谱','*.txt')])
            if path:
                if Path(path).resolve() in (STAR.resolve(),SOLO.resolve(),CANON.resolve()):raise ValueError('请换一个文件名，保留内置曲谱')
                Path(path).write_text(text,encoding='utf-8-sig')
                self.title.config(text=Path(path).stem[:20])
        except (OSError,ValueError) as ex:messagebox.showerror('无法保存',str(ex))
    def press(self,e):
        if self.r.focus_get()==self.box:return
        if e.keycode==32:self.stop()
        elif not self.running:super().press(e)
    def click(self,e):
        if self.running:self.stop()
        super().click(e)
    def connect(self):
        if self.busy:return
        if self.take.pending and self.port:self.stop()
        self.take.reset_link()
        self.finish()
        super().connect()
        if self.port:
            self.fx_changed()
            self.upload_score()
    def sync_loop(self):
        self.send(b'X' if self.loop.get() else b'R')
    def finish(self):
        was=self.running
        self.running=self.paused=False
        self.pos=-1
        self.pausebtn.config(text='暂停')
        self.box.config(state='normal')
        self.box.tag_remove('now','1.0','end')
        self.clear()
        if was:self.tempo(str(self.speed.get()))
    def stop(self):
        self.send(b'!')
        self.take.finish()
        self.finish()
        self.info.config(text='已停止')
    def upload_score(self):
        if self.busy or not self.port:
            self.info.config(text='请连接 FPGA 并烧录合成版')
            return False
        text=self.box.get('1.0','end-1c')
        try:
            bpm,events=parse(text)
            data=packet(events)
        except ValueError as ex:
            messagebox.showerror('简谱格式',str(ex))
            return False
        self.stop()
        self.bank_text=''
        self.speed.set(bpm)
        try:
            self.drain()
            self.port.reset_input_buffer()
            self.port.write_timeout=1
            if not self.send(data):return False
            result=self.port.read(1)
            self.port.write_timeout=.3
            if result!=b'Y':
                self.info.config(text='曲谱校验失败，请检查固件并重试')
                return False
        except OSError as ex:
            self.recover(ex)
            return False
        self.events=events
        self.bank_text=text
        self.failures=0
        self.send(tempo(bpm))
        self.sync_loop()
        self.info.config(text=f'FPGA 已就绪   ·   {len(events)} 组   ·   CRC 通过')
        self.r.focus_set()
        return True
    def start(self):
        if self.upload_score():
            self.send(b'P')
            self.r.focus_set()
    def pause(self):
        if self.running:
            self.send(b'T')
            self.r.focus_set()
    def drain(self):
        if self.receiving and self.port:
            self.receiving=False
            self.port.read(1033)
    def release(self):
        try:self.drain()
        except OSError:pass
        super().release()
    def transport(self,flag,pos):
        if not flag&64:
            if self.running:
                self.finish()
                self.info.config(text='演奏完成   ·   第16键可重播')
            return
        pause=bool(flag&32)
        source=(flag>>2)&3
        if self.running and self.source==source and self.pos==pos and self.paused==pause:return
        self.running=True
        self.paused=pause
        self.source=source
        self.pos=pos
        self.pausebtn.config(text='继续' if pause else '暂停')
        self.box.config(state='disabled')
        self.clear()
        self.box.tag_remove('now','1.0','end')
        events=self.rom_events[source-2] if source>=2 else self.events
        if pos>=len(events):return
        i,_,a,b=events[pos]
        if source<2 and self.box.get('1.0','end-1c')==self.bank_text:
            self.box.tag_add('now',a,b)
            self.box.see(a)
        group=i if isinstance(i,tuple) else (() if i<0 else (i,))
        if not pause:
            for k in group:
                self.lit[k]=self.r.after(4194,lambda:None)
            self.show_notes()
        label=['','简谱','小星星','卡农'][source]
        self.info.config(text=label+(' 已暂停' if pause else ' 演奏中')+f'    {pos+1} / {len(events)}')
    def poll(self):
        try:
            if not self.port or self.busy:return
            now=monotonic()
            if self.receiving and self.port.in_waiting>=1033:
                self.receiving=False
                flag,pos=self.scope.accept(self.port.read(1033))
                self.failures=0
                self.transport(flag,pos)
                self.take.status(*self.scope.rec_status)
            if self.receiving and now-self.packet_start>.45:
                self.receiving=False
                self.port.reset_input_buffer()
                raise ValueError('FPGA 回传超时')
            if not self.receiving and now-self.packet_start>=.024:
                self.packet_start=now
                self.receiving=self.send(b'Z')
        except ValueError as ex:
            self.failures+=1
            self.log(ex)
            if self.failures>=3:
                self.release()
                self.status.config(text='请点击烧录合成版，更新可视化固件')
        except OSError as ex:self.recover(ex)
        finally:self.r.after(7,self.poll)
    def close(self):
        if self.busy:return
        if not self.running:self.stop()
        if self.take.pending:return
        self.release()
        self.r.destroy()

if __name__=='__main__':
    import ctypes,sys
    user=ctypes.windll.user32
    hwnd=user.FindWindowW(None,'Tang 15  ·  八声部合成 · 录制与演奏')
    if hwnd:
        user.ShowWindow(hwnd,9)
        user.SetForegroundWindow(hwnd)
        sys.exit()
    user.SetProcessDPIAware()
    root=tk.Tk()
    root.tk.call('tk','scaling',1.33)
    app=Player(root)
    def report():
        (LIB.parent/'connection.txt').write_text(app.status.cget('text'),encoding='utf-8')
    root.after(900,report)
    root.mainloop()
