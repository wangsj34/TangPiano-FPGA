from pathlib import Path
import serial
ROOT=Path(__file__).resolve().parent
NOTES="C4 D4 E4 F4 G4 A4 B4 C5 D5 E5 F5 G5 A5 B5 C6".split()
KEYS="zxcvbnmqwertyui"
def connect():
    return serial.Serial("COM6",1000000,timeout=.6,write_timeout=.3)
