import binascii,struct

def tempo(bpm):
    return bytes([48+(bpm>>4),64+(bpm&15)])

def packet(events):
    if not 1<=len(events)<=1024:raise ValueError('曲谱应包含 1 到 1024 组事件')
    data=bytearray()
    for note,duration,*_ in events:
        group=note if isinstance(note,tuple) else (() if note<0 else (note,))
        ticks=round(duration*32)
        if not 1<=ticks<=65535:raise ValueError('单个事件时长超出范围')
        mask=sum(1<<k for k in group)
        data.extend(struct.pack('>HH',ticks,mask))
    data.extend(struct.pack('>H',binascii.crc_hqx(data,65535)))
    return b'{'+bytes(96+int(k,16) for k in data.hex())+b'}'
