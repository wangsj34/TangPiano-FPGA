from pathlib import Path
from score_player import parse
import numpy as np
songs=Path('scores')
bass=['1,5','5,7','6,3','3,5','4,6','1,3','4,6','5,7']
lines=["# 帕赫贝尔 · 卡农   C 大调 15 键改编","BPM=88"]
def fmt(n):
 return str((n-1)%7+1)+"'"*((n-1)//7)
def movement(pattern):
 for i,ns in enumerate(pattern):
  out=[]
  for j,n in enumerate(ns):
   chord=bass[i].split(',') if j==0 else []
   chord=list(dict.fromkeys(chord+[fmt(n)]))
   out.append(('['+','.join(chord)+']' if len(chord)>1 else chord[0])+('/2' if len(ns)==4 else ''))
  lines.append(' '.join(out)+(' -' if len(ns)==1 else '')+' |')
movement([[8],[9],[10],[7],[8],[10],[8],[9]])
movement([[10],[9],[8],[7],[6],[5],[6],[7]])
movement([[10,12],[9,7],[8,10],[7,9],[8,6],[5,10],[11,10],[9,7]])
movement([[8,10,12,11],[10,9,7,9],[8,7,6,8],[7,10,12,10],[11,10,9,11],[10,9,8,7],[6,8,11,10],[9,8,7,9]])
movement([[12,10,11,12],[12,13,12,11],[10,8,9,10],[10,11,10,9],[8,6,7,8],[8,9,8,7],[6,8,11,13],[12,11,10,9]])
movement([[10,12],[9,14],[8,13],[7,12],[6,11],[5,10],[6,8],[7,9]])
lines.append("[1,3,5,1',3',1''] - - -")
canon=songs/'卡农_C大调.txt'
canon.write_text('\n'.join(lines)+'\n',encoding='utf8')
words=[]
for file in [songs/'小星星_和弦版.txt',canon]:
 bpm,ev=parse(file.read_text(encoding='utf-8-sig'))
 print(file,len(words),len(ev),bpm,sum(x[1] for x in ev))
 for note,d,*_ in ev:
  g=note if isinstance(note,tuple) else (note,)
  words.append((round(d*32)<<16)|sum(1<<i for i in g if i>=0))
assert len(words)<=256
np.savetxt('builtin.hex',np.pad(words,(0,256-len(words))),fmt='%08x')
