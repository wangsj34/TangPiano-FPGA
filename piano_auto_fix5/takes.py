"""FPGA event recorder. Files contain key state, note attacks and audio-frame timestamps."""
from pathlib import Path
from datetime import datetime
from time import monotonic
import tkinter as tk
from tkinter import filedialog
import json,struct,functools,operator
LIB=Path(__file__).resolve().parent/'recordings'
RATE=46875

def readback(port):
    port.write(b'(')
    words=[]
    for page in range(16):
        port.write(b'~')
        buf=port.read(1033)
        if len(buf)!=1033 or functools.reduce(operator.xor,buf):
            raise ValueError('录制回读校验失败')
        magic,status,num,tag=struct.unpack_from('<4H',buf)
        if (magic,num,tag)!=(0xcafe,page,0x5243):raise ValueError('录制数据包异常')
        size=status&4095
        words.extend(struct.unpack_from('<128Q',buf,8))
        if len(words)>=size:return words[:size],bool(status&4096)
    raise ValueError('录制长度异常')

def restore(port,words):
    raw=b''.join(w.to_bytes(7,'big') for w in words)
    payload=b'%'+bytes(96+int(c,16) for c in raw.hex())+b'&'
    if port.write(payload)!=len(payload) or readback(port)[0]!=words:
        raise ValueError('写入校验失败')

def validate(words):
    if not isinstance(words,list) or not 2<=len(words)<=2048:raise ValueError('录制长度不符')
    last=0
    for w in words:
        if type(w)!=int or not 0<=w<2**54 or w>>30<last:raise ValueError('事件数据不正确')
        last=w>>30
    if words[0]>>30 or words[-1]&((1<<30)-1):raise ValueError('起止事件不正确')
    return words

class Take:
    def __init__(self,app):
        self.a=app
        self.mode=''
        self.words=[]
        self.begin=None
        self.path=None
        self.ready=False
        self.armed=False
        self.pending=False
        LIB.mkdir(exist_ok=True)
        panel=tk.Frame(app.r,bg='#152639')
        panel.place(x=25,y=175,relwidth=1,width=-50,height=44)
        for i,(label,action) in enumerate([('● 录制',self.record),('结束 / 停止',app.stop),('▶ 回放',self.play),('打开录制',self.open)]):
            tk.Button(panel,text=label,command=action,bg=('#94364e' if not i else '#29435b'),fg='white',font=('Microsoft YaHei UI',10,'bold'),relief='flat',takefocus=False).place(x=7+105*i,y=5,width=98,height=34)
        self.label=tk.Label(panel,text='电脑键盘 + 实体琴键    /    结束后自动保存',anchor='w',fg='#89e9d7',bg='#152639',font=('Microsoft YaHei UI',10))
        self.label.place(x=438,y=8,relwidth=1,width=-445)
    def say(self,s):self.label.config(text=s)
    def reset_link(self):
        self.ready=False
        self.mode=''
    def prepare(self):
        a=self.a
        if a.busy or not a.port:
            self.say('请先连接 FPGA')
            return False
        a.stop()
        if self.pending:
            self.say('上次录制还未保存，请再次点结束重试')
            return False
        a.drain()
        a.r.focus_set()
        return True
    def record(self):
        if self.mode=='rec':self.a.stop();return
        if not self.prepare():return
        if self.a.send(b'#'):
            self.mode='rec'
            self.armed=False
            self.begin=None
            self.ready=False
            self.pending=True
            self.say('● 已开始录制   ·   等待第一个音')
    def status(self,rec,play,activity):
        if self.mode=='rec':
            if rec:
                self.armed=True
                if activity and self.begin is None:self.begin=monotonic()
                if self.begin!=None:self.say(f'● 录制中    {monotonic()-self.begin:05.1f} 秒    ·    空格结束并保存')
            elif self.armed:self.a.stop()
        elif self.mode=='play':
            if play:
                self.armed=True
                self.say(f'▶ FPGA 回放    {monotonic()-self.begin:.1f} / {self.duration():.1f} 秒')
            elif self.armed or monotonic()-self.begin>.25:
                self.mode=''
                self.say('回放完成   ·   可再次回放')
    def duration(self):return (self.words[-1]>>30)/RATE
    def finish(self):
        if self.mode=='play':self.say('已停止回放')
        self.mode=''
        if not self.pending or not self.a.port:return
        try:
            self.a.drain()
            data,full=readback(self.a.port)
            if not data:
                self.pending=False
                self.say('未检测到按键，保留原录制')
                return
            data=validate(data)
            path=LIB/datetime.now().strftime('Take_%Y%m%d_%H%M%S_%f.json')
            path.write_text(json.dumps(dict(rate=RATE,events=data)),encoding='utf8')
            self.words=data
            self.path=path
            self.pending=False
            self.ready=True
            self.say(('达到上限，' if full else '')+f'已保存  {self.duration():.2f} 秒   ·   {len(data)-1} 次变化   ·   点击回放')
        except (ValueError,OSError) as e:
            self.a.log(e)
            self.say('保存未完成，点结束重试，暂勿断电')
    def play(self):
        if self.mode=='rec':self.a.stop()
        if not self.words:
            self.say('请先录制或打开录制文件')
            return
        if not self.prepare():return
        try:
            if not self.ready:
                restore(self.a.port,self.words)
                self.ready=True
            if self.a.send(b'$'):
                self.mode='play'
                self.begin=monotonic()
                self.armed=False
                self.say('▶ FPGA 回放')
        except (ValueError,OSError) as ex:
            self.say('回放失败，请重新连接')
            self.a.log(ex)
    def open(self):
        self.a.stop()
        if self.pending:return
        path=filedialog.askopenfilename(initialdir=LIB,filetypes=[('钢琴录制','*.json')])
        if not path:return
        try:
            doc=json.loads(Path(path).read_text(encoding='utf8'))
            if doc['rate']!=RATE:raise ValueError()
            self.words=validate(doc['events'])
            self.ready=False
            self.path=Path(path)
            self.say(f'已打开  {self.duration():.2f} 秒    ·    点击回放')
        except (KeyError,TypeError,ValueError,OSError):self.say('无法读取该录制文件')
        self.a.r.focus_set()
