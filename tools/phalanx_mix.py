"""Recreate the three separate CG-47 clips from the original shared WAVs."""
import numpy as np
from pathlib import Path
from scipy.io.wavfile import read,write
from scipy.interpolate import PchipInterpolator
base=Path(__file__).resolve().parent
src=base.parent/'assets'
# Independent bus, retain original lengths, avoid new loop discontinuities.
def master(part):
    sr,x=read(src/f'ak630-{part}.wav')
    assert x.ndim==1 and sr==44100 and x.dtype==np.int16
    x=x.astype(float)/32768.
    repeat=part=='loop'
    pad=0 if repeat else 4096
    y=x if repeat else np.pad(x,pad,mode='reflect')
    curve=PchipInterpolator([0,24,44,71,142,250,650,1600,3500,6400,10400,15000,22050],
                            [-90,-24,-10,1.5,8,14,18,21,21,18,12,8,-14])
    y=np.fft.irfft(np.fft.rfft(y)*10**(curve(np.fft.rfftfreq(len(y),1/sr))/20),len(y))
    if pad: y=y[pad:-pad]
    limit={'start':.214,'loop':.506,'end':.29}[part]
    drive={'start':.43,'loop':.53,'end':.58}[part]
    y=limit*np.tanh(y*drive/limit*3.)
    if not repeat:
        fade=np.sin(np.linspace(0,np.pi/2,115))**2
        y[:len(fade)]*=fade
        y[-len(fade):]*=fade[::-1]
    y=np.rint(y*32767).astype('<i2')
    write(src/f'phalanx-{part}.wav',sr,y)


if __name__ == '__main__':
    for section in ('start','loop','end'):
        master(section)
