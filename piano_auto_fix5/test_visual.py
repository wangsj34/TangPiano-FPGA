import score_player as s
import numpy as np
from types import SimpleNamespace as E
r=s.tk.Tk()
a=s.Player(r)
def wait(ms):
 r.after(ms,r.quit);r.mainloop()
try:
 wait(1100)
 print(a.status.cget('text'),a.info.cget('text'),a.scope.frames)
 assert a.scope.frames>3 and a.bank_text
 a.volume.set(35);a.fx_changed()
 a.press(E(keycode=90,state=0));wait(210)
 print(a.scope.mask,a.scope.bars.max(),np.max(abs(a.scope.x)))
 assert a.scope.mask&1 and a.scope.bars.max()>.1 and a.scope.notes
 a.keyup(E(keycode=90));wait(180)
 assert not a.scope.mask
 a.start();wait(380)
 print(a.pos,a.scope.mask,a.scope.frames,a.scope.errors)
 assert a.running and a.scope.mask and np.max(abs(a.scope.x))>0
 a.pause();wait(210)
 assert a.paused and not a.scope.mask and not a.scope.x.any()
 a.pause();wait(500)
 assert a.running and not a.paused
 a.expand();wait(350);a.expand()
 a.stop();wait(250)
 assert not a.scope.errors and a.scope.frames>40
 print('PASS',a.scope.frames,a.scope.errors)
finally:
 a.stop();a.reset_fx();a.close()
