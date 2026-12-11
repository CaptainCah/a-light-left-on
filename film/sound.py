"""Synthesize the score and alley ambience. No recordings or instrument samples."""
from pathlib import Path
import wave
import numpy as np

RATE = 48000
DURATION = 15.5
N = int(RATE * DURATION)
rng = np.random.default_rng(415)
music = np.zeros((N, 2))
world = np.zeros_like(music)
pi2 = 2 * np.pi


def time(length):
    return np.arange(round(length * RATE)) / RATE


def place(bus, when, mono, pan=0):
    start = round(when * RATE)
    stop = min(N, start + len(mono))
    theta = (1 + pan) * np.pi / 4
    bus[start:stop] += mono[:stop - start, None] * [np.cos(theta), np.sin(theta)]


def note(when, midi, gain, pan=0, sustain=1):
    """Two speaking strings and a rolled-off hammer transient."""
    f = 440 * 2 ** ((midi - 69) / 12)
    t = time(4.2 * sustain)
    attack = (1 - np.exp(-t / .009)) ** 2
    out = np.zeros_like(t)
    for h, weight in enumerate((1, .39, .205, .077, .052, .028, .014), 1):
        pitch = f * h * np.sqrt(1 + .00009 * h * h)
        decay = .92 * sustain * (240 / f) ** .17 / h ** .40
        envelope = np.exp(-t / decay)
        phase = rng.uniform(-.1,.1)
        string_a = np.sin(pi2 * pitch * t + phase)
        string_b = np.sin(pi2 * pitch * 1.001 * t + phase)
        out += weight * (.57 * string_a + .43 * string_b) * envelope
    felt = np.convolve(rng.normal(size=len(t)), np.ones(10) / 10, mode='same')
    out += .045 * felt * np.exp(-t / .025)
    place(music, when, gain * out * attack, pan)


def air():
    t = np.arange(N) / RATE
    bands = np.fft.rfftfreq(N, 1/RATE)
    for ch in range(2):
        spectrum = np.fft.rfft(rng.normal(size=N))
        curve = np.minimum(bands / 280, 1) * (1 + bands / 280) ** -.78
        curve *= np.exp(-(bands / 7000) ** 2)
        breeze = np.fft.irfft(spectrum * curve, n=N)
        volume = (1 - .36 * t / DURATION) * (1 + .12 * np.sin(t*.86 + .3*ch))
        world[:,ch] += .017 * breeze / breeze.std() * volume


def drop(when, amp, pan, pitch):
    t = time(.25)
    # The rising pitch of a contracting bubble, plus the dull impact on stone.
    phi = pi2 * pitch * (t + .00055 * (1 - np.exp(-t/.004)))
    wet = np.sin(phi + 1.65 * (1 - np.exp(-t/.016)) - .13) * np.exp(-t/.038)
    wet += .22 * np.sin(2.67 * phi) * np.exp(-t/.015)
    wet += .08 * rng.normal(size=len(t)) * np.exp(-t/.008)
    place(world, when, amp * (1 - np.exp(-t/.0016)) * wet, pan)


def step(when, amp, pan):
    t = time(.31)
    rough = np.convolve(rng.normal(size=len(t)), np.ones(25)/7, mode='same')
    heel = np.sin(pi2 * (98*t + 1.9*(1 - np.exp(-t/.031)))) * np.exp(-t/.048)
    scuff = .40 * rough * np.exp(-t/.065) + .12 * rough * np.exp(-((t-.085)/.04)**2)
    place(world, when, amp * (heel + scuff) * (1-np.exp(-t/.006)), pan)


air()
for at, gain, pos, freq in [
    (.21,.19,-.38,710), (.83,.055,.29,1080), (1.25,.099,-.42,820),
    (1.42,.035,-.37,1210), (2.55,.13,-.33,650), (3.48,.060,.34,1050),
    (5.10,.044,-.50,980), (6.38,.060,-.33,740), (9.42,.045,-.36,850),
    (11.82,.039,.20,940), (14.39,.049,-.43,730)]:
    drop(at, gain, pos, freq)
for at, gain, pos in [(3.16,.09,-.2),(3.8,.102,-.12),(4.50,.115,-.18),(5.31,.073,-.04)]:
    step(at,gain,pos)
# A distant note, a question and an answer as the window warms.
for at, key, amp, pos, hold in [
    (1.05,62,.125,-.18,1.18),(2.77,69,.088,.12,1.10),
    (4.15,66,.112,.03,1.05),(5.85,64,.090,.18,1.28),
    (7.87,55,.111,-.23,1.50),(7.94,62,.100,-.12,1.50),
    (8.07,66,.093,.15,1.38),(8.70,71,.141,.21,1.16),
    (10.43,69,.106,.15,1.18),(11.72,62,.089,-.23,1.42),
    (11.89,66,.120,.15,1.36),(13.05,62,.078,-.02,1.33)]:
    note(at,key,amp,pos,hold)
# A tiny double contact from the wall switch.
for at, amp, f in [(7.833,.056,920),(7.856,.037,560)]:
    t=time(.06)
    sig=(np.sin(pi2*f*t) + .31*rng.normal(size=len(t))) * np.exp(-t/.0042)
    place(world,at,amp*sig,.48)
# Discrete reflections of the canal wall and wooden interior.
dry = music.copy()
for delay, gain, reverse in [(.043,.12,True),(.077,.095,False),(.131,.078,True),
                              (.190,.057,False),(.311,.037,True),(.440,.02,False)]:
    offset = round(delay*RATE)
    music[offset:] += dry[:-offset, ::-1] * gain if reverse else dry[:-offset] * gain
total = music + world
edge = np.ones(N)
edge[:4800] = np.linspace(0,1,4800)
edge[-38400:] = np.linspace(1,0,38400)**1.2
total *= edge[:,None]
total *= .81 / np.max(np.abs(total))
with wave.open(str(Path(__file__).with_name('score.wav')), 'wb') as out:
    out.setparams((2,2,RATE,N,'NONE','not compressed'))
    out.writeframes(np.round(total * 32767).astype('<i2').tobytes())
