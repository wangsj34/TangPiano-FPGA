import score_player as s, takes, tempfile, ctypes
from pathlib import Path
from types import SimpleNamespace as E
ctypes.windll.user32.SetProcessDPIAware()
r=s.tk.Tk()
r.tk.call('tk','scaling',1.33)
a=s.Player(r)
def wait(ms):
 r.after(ms,r.quit);r.mainloop()
try:
 wait(1150)
 print(a.status.cget('text'),a.scope.frames)
 assert a.port and a.scope.frames
 a.volume.set(32);a.fx_changed()
 with tempfile.TemporaryDirectory() as tmp:
    takes.LIB=Path(tmp)
    t=a.take
    t.record();wait(180)
    for k in 'ZCB':a.press(E(keycode=ord(k),state=0))
    wait(440)
    print(t.label.cget('text'),a.scope.mask)
    assert t.armed and a.scope.mask==21
    for k in 'ZCB':a.keyup(E(keycode=ord(k)))
    wait(180)
    a.stop()
    print(t.label.cget('text'),[(w>>30,(w>>15)&32767,w&32767) for w in t.words])
    assert t.ready and len(t.words)==7 and t.path.exists()
    orig=t.words.copy()
    t.words=[]
    takes.filedialog.askopenfilename=lambda **kw:str(t.path)
    t.open();assert t.words==orig and not t.ready
    t.play();wait(220)
    print(t.label.cget('text'),a.scope.mask,a.scope.bars.max())
    assert t.armed and a.scope.mask==21 and a.scope.bars.max()>.05
    wait(700);assert t.mode=='' and not a.scope.errors
    a.stop();a.drain()
    test=[(k<<30)|1 for k in range(2047)]+[2047<<30]
    takes.restore(a.port,test)
    print('PASS 2048 records')
    a.send(b'!#!')
finally:
 a.reset_fx();a.close()
