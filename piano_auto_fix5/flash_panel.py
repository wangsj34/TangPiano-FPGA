from pathlib import Path
import subprocess,sys,threading,queue
import tkinter as tk
from tkinter import ttk,messagebox
from studio import BG,MINT
ROOT=Path(__file__).resolve().parent
CLI=Path(r'D:\digital_logic\Gowin\Gowin_V1.9.11.03_Education_x64\Programmer\bin\programmer_cli.exe')
FS=ROOT/'impl/pnr/sine.fs'
PY=Path(sys.executable).with_name('python.exe')

def program(emit):
    for f in (CLI,FS,PY,ROOT/'piano.py'):
        if not f.is_file():raise FileNotFoundError(str(f))
    opts=dict(cwd=ROOT,creationflags=subprocess.CREATE_NO_WINDOW,stdout=subprocess.PIPE,stderr=subprocess.STDOUT)
    with (ROOT/'flash.log').open('wb') as log:
        result=subprocess.run([CLI,'--device','GW2AR-18C','--operation_index','2','--fsFile',FS],timeout=90,**opts)
        log.write(result.stdout)
        if result.returncode or b'Finished.' not in result.stdout or b'0x0000EDD4' not in result.stdout:
            raise RuntimeError('烧录失败或版本不符，请检查 USB 连接及下载器')
        emit('合成版烧录成功',16)

def install(app):
    for w in app.r.winfo_children():
        if isinstance(w,tk.Label) and '单声部' in w.cget('text'):w.config(text='八声部   /   C4 – C6')
    app.flash_button=tk.Button(app.r,text='临时烧录 SRAM',command=lambda:start(app),bg=MINT,fg=BG,relief='flat',font=('Microsoft YaHei UI',10,'bold'),width=14,pady=6,takefocus=False)
    app.flash_button.place(x=389,rely=1,y=-394)

def start(app):
    if app.busy:return
    app.stop()
    if app.take.pending:return
    app.release()
    app.busy=True
    app.flash_button.config(state='disabled')
    win=tk.Toplevel(app.r,bg=BG)
    win.title('Tang 15 · SRAM 烧录')
    win.transient(app.r)
    win.geometry(f'430x160+{app.r.winfo_rootx()+160}+{app.r.winfo_rooty()+160}')
    win.protocol('WM_DELETE_WINDOW',lambda:None)
    win.grab_set()
    win.focus_set()
    msg=tk.Label(win,text='正在烧录 FPGA',font=('Microsoft YaHei UI',13),bg=BG,fg=MINT)
    msg.pack(pady=15)
    bar=ttk.Progressbar(win,maximum=17,length=365)
    bar.pack()
    tk.Label(win,text='无需加载采样，请保持 USB 连接',bg=BG,fg='white').pack(pady=15)
    app.status.config(text='正在烧录合成版')
    q=queue.Queue()
    def worker():
        try:
            program(lambda s,n:q.put((s,n)))
            q.put(('',17))
        except Exception as e:q.put((str(e),-1))
    def poll():
        while not q.empty():
            text,n=q.get()
            if 0<=n<17:
                msg.config(text=text)
                bar.config(value=n)
                continue
            win.destroy()
            app.busy=False
            app.flash_button.config(state='normal')
            app.r.focus_set()
            if n<0:
                app.status.config(text='烧录失败')
                messagebox.showerror('未完成',text+'\n日志位置\n'+str(ROOT/'flash.log'))
                return
            app.connect()
            if app.port:
                app.status.config(text='●   烧录完成   /   八声部数学合成   /   COM6 已就绪')
                import winsound
                winsound.Beep(880,180)
            else:app.info.config(text='已烧录，请点重新连接')
            return
        app.r.after(100,poll)
    threading.Thread(target=worker,daemon=True).start()
    poll()
