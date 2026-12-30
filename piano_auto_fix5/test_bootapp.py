import score_player as s
r=s.tk.Tk();a=s.Player(r)
def wait(n):r.after(n,r.quit);r.mainloop()
try:
 wait(950);assert a.port and len(a.events)==42
 a.open(s.CANON);a.start();wait(500);print(a.info.cget('text'),a.scope.mask)
 assert a.running and len(a.events)==113 and a.scope.mask==145
 a.stop();a.send(b'J');wait(350);print(a.info.cget('text'))
 assert a.source==2 and a.scope.mask==133
 a.send(b'K');wait(360);print(a.info.cget('text'))
 assert a.source==3 and a.scope.mask==145
 a.send(b'J');wait(250);a.stop()
finally:a.close()
