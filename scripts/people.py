"""Blender side: one character = the R15 rig + a painted skin + a face + hair and clothes + an act.

An act is a function (t seconds, n random-but-fixed number) -> pose numbers. Every number then goes through a spring, so limbs
lag, overshoot and settle instead of moving like clockwork. Feet are planted by the rig's own leg controls.
Angles are degrees. Actor space: feet at z=0, facing -Y; the rig itself faces +Y and is turned round here.
"""
import math
import os
import random

import bpy
from mathutils import Matrix, Quaternion, Vector

from face import EYE_Z, Face, Pictures
from hair import hair
from shapes import empty, mat
from wardrobe import HATS, PIECES

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RIG = os.path.join(ROOT, "library", "rig", "r15.blend")
FPS, K = 30, .35  # K: metres per rig unit
sin, cos, pi = math.sin, math.cos, math.pi


def wobble(t, n, f):
    return sin(t * f * math.tau + n) * .6 + sin(t * f * 1.7 * math.tau + n * 2.3) * .4


def ease(x):
    x = min(1, max(0, x))
    return x * x * (3 - 2 * x)


def both(**k):
    return {side + key: v for side in "RL" for key, v in k.items()}


# ---------- acts ----------
# Body: lean (+ forward), twist (+ to its left), side (+ to its right), hips (lean of the hips), bob / sway / shift (hips up, right, forward),
#       nod (+ down), yaw (+ to its left), tip (head sideways), rise (whole body up), pitch (whole body, + = onto its back), spin.
# Arms, R and L: raise (forward and up), out, in (across the chest once raised), roll, elbow, wrist; or hand = [out, forward, up] to touch a point.
# A hand in front of the body needs a bent elbow: a point too far across straightens the arm (stage.py prints ARM BAD). To fold the arms, also give
# bend = [out, forward, up] for the elbow, pinch / push to bring the shoulder in and forward, and longer (share) for the forearm.
# Feet, R and L: x (out), y (forward), z (up), toe (+ = toes up).
def idle(t, n):
    b, s = sin(t * 2.4 + n), wobble(t, n, .22)
    return {"bob": -.03 + .02 * b, "lean": 1.5 * b, "sway": .05 * s, "side": 2 * s, "yaw": 5 * wobble(t, n, .3), "tip": 3 * wobble(t, n + 2, .27),
            "nod": 2 * b, **both(raise_=4 + 3 * b, out=5 + 1.5 * b, elbow=14 + 3 * b)}


def talk(t, n):
    a, b = sin(t * 7.5 + n), sin(t * 5.2 + n * 2)
    return {**idle(t, n), "nod": 4 * a, "yaw": 7 * b, "tip": 4 * sin(t * 3.1), "lean": 4 + 2 * a, "Rraise_": 32 + 14 * a, "Rout": 14 + 6 * b, "Relbow": 78 + 22 * b,
            "Rwrist": 10 * a, "Lraise_": 16 + 10 * b, "Lelbow": 58 + 14 * a, "Lout": 10}


def freeze(t, n):
    r = random.Random(round(n * 100))
    p = {"yaw": r.uniform(-18, 18), "lean": r.uniform(-3, 7), "twist": r.uniform(-9, 9), "Ly": r.uniform(.1, .5), "Ry": -r.uniform(.05, .4)}
    for s in "RL":
        p.update({s + "raise_": r.uniform(-25, 75), s + "out": r.uniform(4, 22), s + "elbow": r.uniform(10, 85)})
    return p


def tremble(t, n):
    return {"shiver": 1, "bob": -.12, "lean": 7, "nod": 6, **both(hand=[.34, .74, 3.0]), "Rx": -.12, "Lx": -.12}


def walk(t, n):
    return {"stride": "walk", "lean": 3, "swing": 26, **both(out=5, elbow=22)}


def run(t, n):
    return {"stride": "run", "lean": 17, "nod": -8, "swing": 58, **both(out=5, elbow=88)}


def sneak(t, n):
    return {"stride": "walk", "lean": 26, "bob": -.34, "nod": -20, "yaw": 16 * sin(t * 2.4), "swing": 7, **both(raise_=42, out=12, elbow=98, wrist=-25)}


def trudge(t, n):
    return {"stride": "walk", "lean": 13, "nod": 13, "bob": -.08, "swing": 9, "tip": 3 * sin(t * 3), **both(raise_=8, out=1, elbow=6)}


def hold(t, n):
    return {"bob": -.04 + .015 * sin(t * 2.5), "nod": 17, "tip": 4 * sin(t * 1.5), "lean": 5, **both(hand=[.26, 1.0, 2.86 + .03 * sin(t * 2.5)], bend=[1.1, .5, 3.02], pinch=.15)}


def show(t, n):
    """Holding a card or sign by its sides, so it faces us (in_hands letter)."""
    return {**hold(t, n), "nod": 12, "lean": 3, **both(hand=[.66, 1.08, 2.8 + .02 * sin(t * 2.5)])}


def point(t, n):
    k = ease(t / .12)
    return {"twist": 16 * k, "lean": 7 * k, "yaw": -14 * k, "Rraise_": 92 * k, "Rin": 8 * k, "Relbow": 40 * (1 - k), "Rwrist": 0, "Ry": .28, "Ly": -.25, "bob": -.07,
            "Lraise_": -14, "Lout": 12, "Lelbow": 42}


def sneeze(t, n):
    if t < .34:
        k = ease(t / .3)
        return {"lean": -13 * k, "nod": -24 * k, "bob": .02, "blink": 1, "gape": .5 * k, **both(raise_=30 * k, out=16, elbow=95 * k)}
    k = math.exp(-(t - .34) * 2.6)
    return {"lean": 8 + 26 * k, "nod": 10 + 26 * k, "bob": -.08 - .14 * k, "blink": 1 if t < .75 else 0, "gape": k if t < .6 else 0, **both(hand=[.16, .8, 4.0 - .3 * (1 - k)])}


def reach(t, n):
    return {"lean": 17, "nod": -9, "Ry": .42, "Ly": -.38, "bob": -.13, "Rraise_": 97 + 6 * sin(t * 6), "Lraise_": 84 - 6 * sin(t * 6), **both(out=5, elbow=8, wrist=-18)}


def wave(t, n):
    return {**idle(t, n), "Rraise_": 0, "Rout": 118 + 5 * sin(t * 4), "Relbow": 0, "Rin": 0, "Rroll": 0, "Rfan": 26 * sin(t * 13), "tip": -8, "side": -5, "bob": -.02 + .03 * abs(sin(t * 6.5)),
            "sway": .05, "Lout": 12}


def tense(t, n):
    return {"lean": 8, "nod": 9, "bob": -.1, "shiver": .35, **both(raise_=-12, out=22, elbow=38, wrist=20), "Rx": .1, "Lx": .1}


def hug(t, n):
    return {"lean": 9, "nod": 4, "tip": 9, "bob": -.05, "sway": .05 * sin(t * 2.2), **both(hand=[.05, 1.15, 3.1 + .02 * sin(t * 2)], bend=[1.05, .72, 3.2], pinch=.2, push=.1, longer=.25)}


def cheer(t, n):
    h = abs(sin(t * 7.2))
    return {"rise": .42 * h, "bob": -.16 * (1 - h), "nod": -13, "lean": -4, **both(raise_=164 + 8 * h, out=20 + 8 * sin(t * 14.4), elbow=22 * (1 - h), y=0, toe=-26 * h)}


def jump(t, n):
    c = t % 1.0
    if c < .2:
        k = ease(c / .2)
        return {"bob": -.5 * k, "lean": 22 * k, **both(raise_=-42 * k, elbow=20)}
    if c < .72:
        q = (c - .2) / .52
        h = 4 * q * (1 - q)
        return {"rise": 1.25 * h, "bob": .02, "lean": -5, "nod": -9, **both(raise_=168, out=22, elbow=8, z=.3 * h, toe=-32 * h)}
    k = math.exp(-(c - .72) * 11)
    return {"bob": -.4 * k, "lean": 16 * k, **both(raise_=32 * k, out=16, elbow=30)}


def think(t, n):
    return {"nod": 7, "tip": 9, "yaw": -11 + 4 * sin(t * 1.4), "sway": -.09, "side": -3, "Rhand": [.2, .86, 3.62], "Lhand": [-.1, .76, 2.92], "Lbend": [.86, .52, 2.98], "Lpinch": .32, "Lpush": .1, "Llonger": .2, "Rwrist": -30 + 8 * sin(t * 5)}


def facepalm(t, n):
    k = ease(t / .2)
    return {"nod": 21 * k + 3 * sin(t * 4), "yaw": 5 * sin(t * 9) * math.exp(-t), "lean": 9 * k, "bob": -.05, "Rhand": [.1, .84, 3.5 + .85 * k], "Lout": 8, "Lraise_": 2, "Lelbow": 10}


def shrug(t, n):
    k = ease(t / .16) * (1 if t < .75 else .55)
    return {"bob": .05 * k, "tip": 13 * k, "nod": -5 * k, "hunch": .13 * k, **both(raise_=26 * k, out=26 * k, elbow=92 * k, roll=-42 * k, wrist=-35 * k)}


def crossed(t, n):
    b = sin(t * 2.2 + n)
    # upper arms down at the sides, elbows bent, forearms level across the chest: one hand on the other arm, one tucked under
    return {"lean": -4, "nod": -3 + 1.5 * b, "bob": -.02 + .012 * b, **both(pinch=.38, push=.16, longer=.32), "Rhand": [-.42, 1.02, 3.22], "Rbend": [.78, .74, 3.12], "Lhand": [-.3, .74, 2.9], "Lbend": [.86, .52, 2.98],
            "Rx": .1, "Lx": .1, "tip": 3}


def hips(t, n):
    b = sin(t * 2.2 + n)
    return {"lean": -6, "nod": -4, "side": 3, "bob": .012 * b, **both(hand=[1.16, .2, 2.5], x=.14)}


def laugh(t, n):
    b = abs(sin(t * 11))
    return {"lean": -9 + 7 * b, "nod": -13 + 8 * b, "bob": -.07 * b, "hunch": .07 * b, "Rhand": [.2, .82, 2.82], "Rbend": [1.0, .46, 2.98], "Rpinch": .2, "Lraise_": 14, "Lout": 14, "Lelbow": 72}


def weep(t, n):
    b = abs(sin(t * 6.4))
    return {"lean": 13 + 3 * b, "nod": 12 + 4 * b, "bob": -.1 - .035 * b, "hunch": .08 * b, "Rx": -.1, "Lx": -.1, "Rhand": [.42, .9, 3.9 + .04 * b], "Lhand": [.42, .9, 3.9 - .02 * b]}


def cower(t, n):
    return {"shiver": .7, "bob": -.62, "lean": 22, "nod": 8, "Rhand": [.62, .5, 4.9], "Lhand": [.62, .5, 4.8], "Ry": .28, "Ly": -.32}


def stomp(t, n):
    c = (t * 1.7) % 1
    up = max(0, sin(c * pi / .6)) if c < .6 else 0
    k = math.exp(-(c - .6) * 14) if c >= .6 else 0
    return {"Rz": .75 * up, "Ry": .22 * up, "lean": 11 + 7 * k, "nod": 6 * k, "bob": -.04 - .13 * k, "sway": -.12 * up, **both(raise_=-6 - 12 * up, out=17, elbow=52)}


def look_around(t, n):
    s = sin(t * 2.7)
    s = math.copysign(abs(s) ** .45, s)
    return {**idle(t, n), "yaw": 52 * s, "twist": 13 * s, "lean": 5, "nod": -2, **both(raise_=9, out=11, elbow=32)}


def bow(t, n):
    k = ease(t / .35) * (1 - .8 * ease((t - 1) / .4))
    return {"lean": 48 * k, "nod": 14 * k, "shift": -.24 * k, "Rhand": [-.06, .72, 3.1], "Lraise_": -28 * k, "Lout": 18, "Lelbow": 30}


def clap(t, n):
    k = abs(sin(t * 11))
    return {"bob": -.03 + .03 * k, "nod": -4 + 4 * k, "tip": 5 * sin(t * 3), **both(hand=[.1 + .36 * k, 1.02, 3.1], bend=[1.1 + .1 * k, .56, 3.06], pinch=.18, push=.08, longer=.12)}


def dance(t, n):
    a = t * 8.4
    s, c = sin(a), cos(a)
    return {"sway": .22 * s, "side": 9 * s, "twist": 13 * c, "bob": -.13 + .1 * abs(c), "tip": -9 * s, "Rraise_": 78 + 42 * s, "Lraise_": 78 - 42 * s, **both(out=16, elbow=82),
            "Rz": max(0, .3 * s), "Lz": max(0, -.3 * s)}


def push(t, n):
    s = sin(t * 5)
    return {"lean": 31, "nod": -19, "bob": -.22 + .03 * s, "shift": .1 + .06 * s, "Ry": .4, "Ly": -.78, "Ltoe": -28, **both(raise_=112, out=3, elbow=24 - 8 * s, wrist=-55)}


def throw(t, n):
    if t < .3:
        k = ease(t / .26)
        return {"twist": -30 * k, "lean": -11 * k, "shift": -.13 * k, "Rraise_": 150 * k, "Relbow": 98 * k, "Rout": 24, "Lraise_": 72 * k, "Lelbow": 10, "Ly": .5 * k, "Lz": .28 * k * (1 - k)}
    k = math.exp(-max(0, t - .55) * 2.4)
    return {"twist": 32 * k, "lean": 25 * k, "shift": .24 * k, "Rraise_": 46 * k, "Relbow": 14, "Rin": 18 * k, "Lraise_": -34 * k, "Lelbow": 32, "Ly": .5, "Ry": -.36, "Rtoe": -22}


def fall(t, n):
    k = ease(t / .42) ** 1.4
    return {"bob": -1.52 * k, "shift": -.72 * k, "lean": -17 * k, "nod": -12 + 22 * k, **both(raise_=78 - 116 * k, out=22, elbow=14, y=1.0 * k, z=.42 * sin(pi * k), toe=26 * k)}


def kneel(t, n):
    k = ease(t / .4)
    return {"bob": -.86 * k, "lean": 9 * k, "nod": 13 * k, "Ry": .72 * k, "Ly": -.62 * k, "Lz": .12 * k, "Ltoe": -62 * k, "Rhand": [.3, .8, 2.85], "Lraise_": 5, "Lout": 9, "Lelbow": 16}


def sit(t, n):
    b = sin(t * 2.3 + n)
    return {"bob": -1.5, "lean": 5 + b, "nod": 5, "yaw": 5 * wobble(t, n, .3), **both(hand=[.55, .98, 2.72], y=1.42, toe=22), "Rx": .02, "Lx": .02}


def faint(t, n):
    a = ease(t / .3)
    k = ease((t - .22) / .5) ** 1.6
    return {"pitch": 87 * k, "rise": .5 * k + .05 * math.exp(-max(0, t - .72) * 9) * k, "blink": 1 if t > .12 else 0, "nod": -11 * a, "tip": 13 * a, "bob": 0, "knock": 1,
            "Rraise_": 95 * a - 75 * k, "Lraise_": 12 * a, **both(out=22 * a + 22 * k, elbow=26)}


def hover(t, n):
    b = sin(t * 2.6 + n)
    return {"rise": .95 + .13 * b, "nod": -7, "lean": -5, **both(raise_=12 + 6 * b, out=44 + 5 * b, elbow=22, wrist=-18, toe=-46), "Ry": .1, "Rz": .34, "Ly": -.14, "Lz": .06}


def conjure(t, n):
    s = sin(t * 6)
    return {"lean": -5, "nod": -9, "bob": -.09, "shiver": .15, **both(raise_=112 + 6 * s, out=48, elbow=38 + 9 * s, wrist=-26, x=.24)}


def gasp(t, n):
    k = ease(t / .1)
    return {"lean": -11 * k, "nod": -5 * k, "shift": -.13 * k, "bob": .035 * k, **both(hand=[.34, .86, 3.1 + .45 * k]), "Ry": -.34 * k, "Rz": .22 * sin(pi * k)}


def carry(t, n):
    """Running with someone or something in both arms. The person carried: act "carried", "ride": this one's name."""
    return {"stride": "run", "lean": 5, "nod": -4, "swing": 0, **both(hand=[.5, 1.02, 2.72])}


def cradle(t, n):
    b = sin(t * 5)
    return {"lean": -5 + b, "nod": 9, "bob": -.05 + .02 * b, **both(hand=[.5, 1.02, 2.72 + .02 * b], x=.12)}


def carried(t, n):
    s = sin(t * 9)
    return {"pitch": 74, "knock": 1, "nod": 16 + 2 * s, "yaw": -34, "tip": 4, "Rhand": [-.1, .74, 2.62], "Rbend": [.92, .42, 2.95], "Lhand": [.0, .9, 2.95], "Lbend": [.95, .5, 3.02], **both(pinch=.3, longer=.2), "Ry": -.95 + .06 * s, "Rz": .62, "Ly": -.75 - .06 * s, "Lz": .5,
            "Rtoe": -30, "Ltoe": -30}


def perch(t, n):
    """Sitting on someone's right shoulder (`ride`; they use act `shoulder`): one arm round their head, one up, feet kicking."""
    s, b = sin(t * 6), sin(t * 3 + n)
    return {"bob": -1.5, "knock": 1, "lean": 2 + b, "nod": 2 + 2 * b, "tip": 5 * b, "side": b, "Rraise_": 152 + 8 * s, "Rout": 22 + 5 * s, "Relbow": 16, "Lraise_": 40, "Lout": 76, "Lelbow": 14,
            "Ry": 1.02, "Ly": 1.02, "Rz": -1.0 + .16 * max(0, s), "Lz": -1.0 + .16 * max(0, -s), "Rtoe": 0, "Ltoe": 0}


def shoulder(t, n):
    """Carrying the one who sits on their right shoulder, a hand under their feet."""
    b = sin(t * 3 + n)
    return {**idle(t, n), "yaw": 0, "side": 0, "sway": 0, "lean": 0, "tip": 5 + b, "nod": -3, "Rhand": [1.42, .95, 2.66], "Rx": .12, "Lx": .12, "Lraise_": 0, "Lout": 12, "Lelbow": 14}


def lie(t, n):
    b = sin(t * 2.2 + n)
    return {"pitch": 87, "rise": .5, "knock": 1, "nod": -4, "tip": 12, "blink": 1, "bob": 0, "Rraise_": 20 + 2 * b, "Rout": 52, "Relbow": 40, "Lraise_": 4, "Lout": 24, "Lelbow": 18, "Rx": .15, "Lx": .1}


def heave(t, n):
    """Throwing what is in both hands (a bucket of water) forward; it leaves at 0.45 s."""
    a, k = ease(t / .3), ease((t - .34) / .16)
    r = ease((t - .8) / .5)
    return {"lean": -13 * a + 41 * k - 14 * r, "twist": 30 * a - 36 * k, "bob": -.16 * a + .06 * k, "nod": -8, "shift": -.15 * a + .4 * k, "Ry": .5, "Ly": -.5, **both(hand=[.5, 1.12, 2.55])}


def daub(t, n):
    """Painting a wall in front of them, up and down."""
    s = sin(t * 5.4 + n)
    return {"lean": 6, "nod": -8 - 6 * s, "sway": .05 * s, "bob": -.04 + .03 * s, "Rraise_": 96 + 30 * s, "Rout": 6, "Relbow": 22, "Rwrist": -14 * s, "Lraise_": 8, "Lout": 14, "Lelbow": 30, "Ry": .2, "Ly": -.2}


def cough(t, n):
    k = math.exp(-((t * 1.9) % 1) * 5)
    return {"lean": 24 + 13 * k, "nod": 10 + 12 * k, "bob": -.2 - .06 * k, "Rhand": [.1, .84, 3.86], "Lraise_": 62 + 14 * sin(t * 4), "Lout": 22, "Lelbow": 28, "Ry": .25, "Ly": -.3}


def whisper(t, n):
    k = ease(t / .3)
    return {"lean": 27 * k, "nod": -9 * k, "bob": -.08 * k, "tip": 7 * k + 2 * sin(t * 6), "Rhand": [.42, .86, 3.95], "Lraise_": -18, "Lout": 10, "Lelbow": 40, "Ry": .3, "Ly": -.25}


def tend(t, n):
    """Down on one knee, both hands on something on the floor in front."""
    k = ease(t / .3)
    return {"bob": -.95 * k, "lean": 25 * k, "nod": 14 * k, "Ry": .72 * k, "Ly": -.62 * k, "Lz": .12 * k, "Ltoe": -62 * k, **both(hand=[.3, 1.25, 2.35 + .05 * sin(t * 5)])}


def flail(t, n):
    s = sin(t * 17)
    return {"stride": "run", "lean": 9, "nod": -12, "swing": 0, "yaw": 9 * s, "Rraise_": 152 + 20 * s, "Lraise_": 152 - 20 * s, **both(out=24, elbow=30)}


def mow(t, n):
    """Walking behind something while fast asleep: chin on the chest, swaying."""
    return {"stride": "walk", "lean": 4, "swing": 0, "nod": 13 + 3 * sin(t * 1.7), "tip": 9 * sin(t * 1.3 + n), "bob": -.05, **both(raise_=40, elbow=40)}


def roost(t, n):
    """Sitting still with the hands on the knees, listening or watching a show; leans in after a second."""
    k = ease((t - .5) / .8)
    return {**sit(t, n), "lean": 5 + 9 * k, "nod": 2 - 6 * k}


def drift(t, n):
    """Weightless: hanging in a beam of light with loose arms and legs. Height comes from the actor's `lift`."""
    b, q = sin(t * 2.1 + n), sin(t * 1.7 + n * 2)
    return {"nod": -9 + 4 * b, "lean": -4 + 4 * q, "side": 5 * q, "tip": 5 * b, **both(raise_=24 + 9 * b, out=62 + 8 * q, elbow=24, wrist=-14, toe=-44), "Ry": .18, "Rz": .22 + .06 * b, "Ly": -.16, "Lz": .1 - .06 * b}


def ring(t, n):
    """Dancing in a circle, hand in hand: arms low and wide, small hops."""
    h = abs(sin(t * 6.4))
    return {"rise": .16 * h, "bob": -.1 * (1 - h), "nod": -7, "side": 4 * sin(t * 6.4), **both(raise_=10, out=72 + 4 * sin(t * 6.4), elbow=4, toe=-12 * h), "Ry": .2 * sin(t * 6.4), "Ly": -.2 * sin(t * 6.4)}


def offer(t, n):
    """Holds both hands out, low, to take someone else's."""
    return {"lean": 6, "nod": 5, "bob": -.04 + .01 * sin(t * 2), **both(hand=[.42, 1.75, 2.75 + .03 * sin(t * 2.2)])}


def scribe(t, n):
    """Draws on the ground with a stick (piece `stick`) while turning; use with `spin`."""
    return {"lean": 15, "nod": 12, "bob": -.16, "Ry": .3, "Ly": -.3, "Rhand": [.35, 1.35, 2.5], "Lraise_": -14, "Lout": 38, "Lelbow": 30}


def lead(t, n):
    """Holds someone's hand: the left arm (screen right) out to the side and a little up."""
    return {**idle(t, n), "Lraise_": 6, "Lout": 58, "Lelbow": 6}


def led(t, n):
    """The other one: the right arm out to the side."""
    return {**idle(t, n), "Rraise_": 6, "Rout": 58, "Relbow": 6}


def saddle(t, n):
    """Riding an animal (piece `mount`, or sitting behind someone who has it), a leg on each side."""
    b = sin(t * 7)
    return {"bob": -1.05 + .04 * b, "lean": 7 + 2 * b, "nod": 2, "knock": 1, **both(hand=[.45, 1.05, 2.7 + .04 * b], x=.95, y=.3, z=.1, toe=8)}


def scoop(t, n):
    """Riding, and holding a sack open at the right side."""
    return {**saddle(t, n), "Rhand": [1.95, .35, 2.75 + .05 * sin(t * 7)], "side": 5}


def bound(t, n):
    """Tied up: arms pressed to the sides, wriggling a little."""
    s = sin(t * 5 + n)
    return {"side": 3 * s, "twist": 4 * sin(t * 3.3), "nod": 3, "tip": 3 * s, **both(raise_=0, out=1, elbow=3)}


def balance(t, n):
    """Trying not to fall: arms out, tipping."""
    s = sin(t * 5.5 + n)
    return {"side": 9 * s, "tip": -7 * s, "bob": -.22 + .03 * sin(t * 9), "nod": 9, **both(out=74, elbow=14), "Rraise_": 10 + 18 * s, "Lraise_": 10 - 18 * s, "Rx": .25, "Lx": .25}


def pull(t, n):
    """Leaning into a heavy load dragged behind."""
    return {"stride": "walk", "lean": 24, "nod": -10, "swing": 0, **both(raise_=-34, out=14, elbow=10)}


ACTS = {f.__name__: f for f in (saddle, scoop, bound, balance, pull, idle, talk, freeze, tremble, walk, run, sneak, trudge, hold, show, point, sneeze, reach, wave, tense, hug, cheer, jump, think, facepalm,
                                shrug, crossed, hips, laugh, weep, cower, stomp, look_around, bow, clap, dance, push, throw, fall, kneel, sit, faint, hover,
                                conjure, gasp, carry, cradle, carried, perch, shoulder, lie, heave, daub, cough, whisper, tend, flail, mow, roost, drift, ring, offer, scribe, lead, led)}

# spring speed (Hz) per number: heavy parts slow, hands fast
SPEED = {"lean": 4, "twist": 4, "side": 4, "bob": 6, "sway": 4, "shift": 5, "nod": 4.5, "yaw": 4.5, "tip": 4, "hunch": 6, "raise_": 5, "out": 5, "in": 5, "roll": 5, "elbow": 4.2,
         "wrist": 4, "x": 7, "y": 7, "pinch": 5, "push": 5, "longer": 5}
BODY = ["lean", "twist", "side", "bob", "sway", "shift", "nod", "yaw", "tip", "hunch", "rise", "pitch"]
LIMB = ["raise_", "out", "in", "roll", "elbow", "wrist", "fan", "x", "y", "z", "toe", "pinch", "push", "longer"]
CHANNELS = BODY + [s + k for s in "RL" for k in LIMB]
SHOULDER, ELBOW, HAND = Vector((1, 0, 3.76)), Vector((1.4, 0, 3.03)), Vector((1.4, 0, 2.15))
SOLVED, BENT = {}, {}
# Where the hands go for each held thing (out, forward, up), whatever the act, so nothing floats or sinks into an arm. sets.in_hands puts
# the thing against them. Acts in OWN_GRIP move the hands themselves, but as far apart as the grip.
GRIP = {"box": (1.3, 1.2, 2.95), "bucket": (1.08, 1.15, 2.9), "letter": (.66, 1.08, 2.8), "baby": (.7, 1.15, 2.4),
        "mower": (.72, 1.2, 2.7), "cow": (1.42, 1.3, 2.7), "wheel": (1.2, 1.2, 2.75), "toaster": (1.02, 1.2, 2.75), "sack": (1.5, 1.2, 2.9), "note": (.86, 1.1, 2.85), "clipboard": (1.05, 1.08, 2.75)}
SMALL, OWN_GRIP = (.6, 1.15, 2.85), ("heave",)
SEAT = (.58, .02, 1.36)  # where someone sits on a shoulder: out, forward, up, in metres for a size 1 carrier


def arm_matrix(p):
    r, o, i, roll = (math.radians(x) for x in p)
    return Matrix.Rotation(i, 3, "Z") @ Matrix.Rotation(r, 3, "X") @ Matrix.Rotation(-o, 3, "Y") @ Matrix.Rotation(roll, 3, "Z")


def bend(hand, elbow, pinch, push, longer):
    """Arm angles for a hand and an elbow that both have a place: arms folded in front of the body."""
    key = tuple(round(x, 2) for x in (*hand, *elbow, pinch, push, longer))
    if key not in BENT:
        at, upper, lower = SHOULDER + Vector((-pinch, push, 0)), ELBOW - SHOULDER, (HAND - ELBOW) * (1 + longer)

        def cost(p):
            m = arm_matrix(p[:4])
            e = at + m @ upper
            return (e - Vector(elbow)).length_squared + 1.5 * (e + m @ Matrix.Rotation(math.radians(p[4]), 3, "X") @ lower - Vector(hand)).length_squared + 1e-7 * sum(x * x for x in p)

        best = None
        for start in ([40, 10, 0, 60, 90], [40, 10, 30, 90, 90], [20, 0, 0, 90, 80]):
            p, step = list(start), 30.0
            c = cost(p)
            while step > .2:
                moved = False
                for i in range(5):
                    for d in (step, -step):
                        q = list(p)
                        q[i] += d
                        if (k := cost(q)) < c:
                            p, c, moved = q, k, True
                if not moved:
                    step /= 2
            best = min(best or (c, p), (c, p))
        BENT[key] = best[1]
    return BENT[key]


def stiff(p):
    """Straight arms laid across the body: the frame numbers of one moment, or None when fine. A hand in front of the body needs a bent elbow."""
    for s in "RL":
        m = arm_matrix((p[s + "raise_"], p[s + "out"] + p[s + "fan"] * .3, p[s + "in"], p[s + "roll"]))
        at = SHOULDER + Vector((-p[s + "pinch"], p[s + "push"], 0)) + m @ (ELBOW - SHOULDER + Matrix.Rotation(math.radians(max(0, p[s + "elbow"])), 3, "X") @ (HAND - ELBOW) * (1 + p[s + "longer"]))
        if at.x < .3 and at.y < 1.25 and 2.2 < at.z < 3.9 and p[s + "elbow"] < 60:
            return round(p[s + "elbow"])


def solve(hand):
    """Arm angles that put the right hand on a point (out, forward, up) of the resting chest."""
    key = tuple(round(x, 2) for x in hand)
    if key not in SOLVED:
        near = min(SOLVED, key=lambda k: sum((a - b) ** 2 for a, b in zip(k, key)), default=None)
        p = list(SOLVED[near]) if near and sum((a - b) ** 2 for a, b in zip(near, key)) < .1 else [45, 12, 0, 45, 80]
        want, upper, lower = Vector(key), ELBOW - SHOULDER, HAND - ELBOW

        def cost(p):
            at = SHOULDER + arm_matrix(p[:4]) @ (upper + Matrix.Rotation(math.radians(p[4]), 3, "X") @ lower)
            return (at - want).length_squared + 6e-6 * ((p[1] - 14) ** 2 + (p[3] - 45) ** 2 * .3 + (p[0] - 45) ** 2 * .2) + (1e-3 * max(0, p[4] - 135, 2 - p[4]) ** 2)

        step, best = 24.0, cost(p)
        while step > .2:
            moved = False
            for i in (0, 1, 3, 4):
                for d in (step, -step):
                    q = list(p)
                    q[i] += d
                    c = cost(q)
                    if c < best:
                        p, best, moved = q, c, True
            if not moved:
                step /= 2
        SOLVED[key] = p
    return SOLVED[key]


def stride(kind, phase, speed):
    """Foot path for one leg at a phase of the cycle: forward, up, toe angle. Speed is in rig units a second."""
    down, reach, lift = (.36, .95, .72) if kind == "run" else (.6, .62, .34)
    q = phase % 1
    if q < down:
        k = q / down
        return reach * (1 - 2 * k), 0, (14 * max(0, 1 - k * 5) if kind == "walk" else 0) - (24 * max(0, (k - .7) / .3))
    k = (q - down) / (1 - down)
    return reach * (2 * ease(k) - 1), lift * sin(pi * k ** (.75 if kind == "run" else .9)), -52 * (1 - k) ** 2 * (1.3 if kind == "run" else .7) + 14 * k


class Actor:
    def __init__(self, name, cfg, frames, others=None):
        self.name, self.cfg, self.spec, self.frames = name, cfg, cfg["spec"], frames
        self.size, self.dur = self.spec["size"], frames / FPS
        self.seed = sum(map(ord, name))
        self.swing, self.live = [], []  # live: (object, function(object, t, u)) for worn things that move by themselves
        self.root = empty()
        self.root.name = name
        self.root.scale = [self.size] * 3
        self.load()
        hair(self, any(p[0] in HATS for p in self.spec["pieces"]))  # under a hat only the lower strands are made
        for kind, *opts in self.spec["pieces"]:
            if kind not in PIECES:
                raise SystemExit("Unknown clothing piece: " + kind)
            before = set(bpy.data.objects)
            PIECES[kind](self, opts[0] if opts else {})
            if kind in ("in_hands", "baby"):  # what they hold, for held.py
                self.item, self.held = (opts[0] if opts else {}).get("what", kind), [o for o in bpy.data.objects if o not in before]
        self.face = (Pictures if "picture" in cfg["faces"][0][0] else Face)(self.socket["Head"], self.spec, cfg["faces"])
        self.others = others or {}
        self.track = None
        self.visible = None

    # ----- building -----
    def load(self):
        with bpy.data.libraries.load(RIG, link=False) as (src, dst):
            dst.objects = [n for n in src.objects if not n.startswith("WGT")]
        got = [o for o in dst.objects if o]
        self.arm = next(o for o in got if o.type == "ARMATURE")
        self.arm.name = self.name + " rig"
        self.head_scale = self.spec["head"]
        skin = bpy.data.materials.new(self.name + " skin")
        skin.use_nodes = True
        n, l = skin.node_tree.nodes, skin.node_tree.links
        tex, uv = n.new("ShaderNodeTexImage"), n.new("ShaderNodeUVMap")
        tex.image, uv.uv_map = bpy.data.images.load(self.cfg["skin"], check_existing=True), "Paint"
        l.new(uv.outputs[0], tex.inputs[0])
        l.new(tex.outputs[0], n["Principled BSDF"].inputs["Base Color"])
        n["Principled BSDF"].inputs["Roughness"].default_value = .62
        self.box, self.socket, self.mesh, self.item, self.held = {}, {}, {}, None, []
        for o in got:
            bpy.context.collection.objects.link(o)
        self.arm.parent = self.root
        self.arm.scale = [K] * 3
        slim = self.spec["arms"]
        for o in got:
            if o.type != "MESH":
                continue
            me = o.data
            if "Arm" in o.name or "Hand" in o.name:  # narrower arms, still touching the shoulder
                s = 1 if o.name.startswith("Right") else -1
                for v in me.vertices:
                    v.co.x = s * (1 + (abs(v.co.x) - 1) * slim)
                    v.co.z *= .5 + slim / 2
            part = o.name.split(".")[0]
            pts = [(v.co.x, -v.co.z, v.co.y) for v in me.vertices]  # part space to rig space
            self.box[part] = [f(p[k] for p in pts) for k in range(3) for f in (min, max)]
            me.materials.append(skin)
            me.polygons.foreach_set("use_smooth", [True] * len(me.polygons))
            if part != "Head":
                w = o.modifiers.new("soft edges", "WEIGHTED_NORMAL")
                w.weight = 100
            o.name = "{} {}".format(self.name, part)
            self.mesh[part] = o
            bone = self.arm.data.bones[part]
            s = empty(parent=self.arm)
            s.name = "{} {} parts".format(self.name, part)
            s.parent_type, s.parent_bone = "BONE", part
            s.matrix_parent_inverse = (bone.matrix_local @ Matrix.Translation((0, bone.length, 0))).inverted()
            self.socket[part] = s
        p = self.arm.pose.bones["PROPERTIES"]
        for k in ("ARM_IK_FK.L", "ARM_IK_FK.R"):
            p[k] = 0.0
        self.bones = {}
        for key, b in (("torso", "TORSO"), ("chest", "UpTorso"), ("hips", "LowTorso"), ("head", "HEAD"),
                       *((s + k, b + "." + s) for s in "RL" for k, b in (("upper", "FK_UpperArm"), ("lower", "FK_LowerArm"), ("hand", "FK_Hand"), ("foot", "IK_LEG")))):
            pb = self.arm.pose.bones[b]
            pb.rotation_mode = "QUATERNION"
            pb.bone.use_local_location = True  # off in the download for some controls, which would send steps downwards
            self.bones[key] = (pb, pb.bone.matrix_local.to_3x3())
        self.bones["head"][0].scale = [self.head_scale] * 3

    def dangle(self, parent, loc, speed):
        """A pivot that swings behind the body's movement (scarf, cape, ponytail)."""
        o = empty(loc, parent)
        self.swing.append((o, speed, parent in [s[0] for s in self.swing]))
        return o

    # ----- movement -----
    def place(self, u):
        by = self.carrier()
        if by and self.perched():
            a = by.heading()
            return by.place(u) - Vector((cos(a), sin(a))) * SEAT[0] * by.size + Vector((sin(a), -cos(a))) * SEAT[1] * by.size
        if by:  # lying across their arms, head at their right hand
            a, k = by.heading(), 1.0 * self.size
            return by.place(u) + Vector((sin(a), -cos(a))) * .46 * by.size + Vector((cos(a), sin(a))) * k
        a = Vector(self.cfg.get("at", [0, 0]))
        if "around" in self.cfg:  # [x, y, degrees]: carried round a point during the shot
            x, y, deg = self.cfg["around"]
            q, d = math.radians(deg) * u, a - Vector((x, y))
            return Vector((x + d.x * cos(q) - d.y * sin(q), y + d.x * sin(q) + d.y * cos(q)))
        return a.lerp(Vector(self.cfg.get("to", a)), u)

    def height(self, t):
        """`lift`: [[moment, metres above the ground, seconds to get there], ...]; falling speeds up, rising eases."""
        z = 0
        for when, to, secs in self.cfg.get("lift", []):
            q = t - when * self.dur
            k = min(1, max(0, q / secs)) if secs else float(q >= 0)
            z += (to - z) * (k * k if to < z else k * k * (3 - 2 * k))
        return z

    def wheel(self, u):
        """Degrees turned so far by `around` and `spin` ([degrees, from moment, to moment])."""
        deg, a, b = self.cfg.get("spin", [0, 0, 1])
        return self.cfg.get("around", [0, 0, 0])[2] * u + deg * min(1, max(0, (u - a) / max(.001, b - a)))

    def perched(self):
        return self.cfg.get("act") == "perch"

    def carrier(self):
        """The person carrying this one ("ride": name). They must come first in the shot's cast."""
        if "ride" not in self.cfg:
            return None
        if self.cfg["ride"] not in self.others:
            raise SystemExit("{}: '{}' must be in this shot, before the one they carry".format(self.name, self.cfg["ride"]))
        return self.others[self.cfg["ride"]]

    def heading(self):
        if self.carrier():
            return self.carrier().heading() + (0 if self.perched() else pi / 2)
        a, b = self.cfg.get("at", [0, 0]), self.cfg.get("to")
        if b and b != a:
            return math.atan2(b[0] - a[0], -(b[1] - a[1]))
        return math.radians(self.cfg.get("turn", 0))

    def grip(self, p, act, t):
        out, y, z = GRIP.get(self.item, SMALL)
        if act in OWN_GRIP:
            return {**p, **{s + "hand": [out, *p[s + "hand"][1:]] for s in "RL"}}
        p = {k: v for k, v in p.items() if not (k[0] in "RL" and k[1:] in ("raise_", "out", "in", "roll", "elbow", "wrist", "fan", "hand", "bend", "pinch", "push", "longer"))}
        return {**p, "swing": 0, **both(hand=[out, y, z + .02 * sin(t * 2.5)])}

    def plan(self):
        """Work out every frame once: act numbers, then springs, then secondary swing."""
        c = self.cfg
        acts = [(c.get("act", "idle"), 0)]
        then = c.get("then_act", [])
        acts += [tuple(x) for x in ([then] if then and isinstance(then[0], str) else then)]
        for a, _ in acts:
            if a not in ACTS:
                raise SystemExit("Unknown act: {}. Use: {}".format(a, ", ".join(ACTS)))
        trip = (Vector(c.get("to", c.get("at", [0, 0]))) - Vector(c.get("at", [0, 0]))).length
        speed = trip / self.dur / (K * self.size)
        n = self.seed % 7 + (self.seed % 13) / 13
        rnd = random.Random(self.seed + self.frames)
        blinks, b = [], rnd.uniform(.5, 1.6)
        while b < self.dur:
            blinks.append(b)
            b += rnd.uniform(1.3, 3.2)
        pos, vel, out, sway, phase = {}, {}, [], [[0, 0, 0, 0] for _ in self.swing], 0.0
        still = acts[0][0] == "freeze"
        for i in range(-12, self.frames):  # 0.4 s of run-up, so nothing starts from a dead stop
            t = i / FPS
            now = [a for a in acts if t >= a[1] * self.dur or a[1] == 0][-1]
            local = max(0, t - now[1] * self.dur) if now[1] else max(0, t)
            p = ACTS[now[0]](local, n)
            if self.item:
                p = self.grip(p, now[0], t)
            for s in "RL":
                hand, elbow = p.pop(s + "hand", None), p.pop(s + "bend", None)
                if hand:
                    q = bend(hand, elbow, p.get(s + "pinch", 0), p.get(s + "push", 0), p.get(s + "longer", 0)) if elbow else solve(hand)
                    p.update({s + "raise_": q[0], s + "out": q[1], s + "in": q[2], s + "roll": q[3], s + "elbow": q[4]})
            for s in "RL":  # the left arm mirrors the right
                p[s + "x"] = p.get(s + "x", 0)
            kind = p.get("stride") or ("walk" if speed > .15 else None)
            walking = kind and p.get("rise", 0) == 0 and not p.get("knock")
            if walking:
                down, far = (.36, .95) if kind == "run" else (.6, .62)
                v = speed if trip else (7.5 if kind == "run" else 3.0)
                rate = v * down / (2 * far)
                rate_ok = min(3.4 if kind == "run" else 2.6, max(.7, rate))
                stretch = min(1.5, rate / rate_ok)
                if now[0] in ("run", "walk") and rate > rate_ok * 1.5:
                    stretch = 1.5
                phase += rate_ok / FPS
                for s, off in (("R", 0), ("L", .5)):
                    y, z, toe = stride(kind, phase + n + off, v)
                    p[s + "y"], p[s + "z"], p[s + "toe"] = y * stretch, z, toe
                a = (phase + n) * math.tau
                w = p.get("swing", 0) * (.6 + .4 * stretch)
                p["Rraise_"] = p.get("Rraise_", 0) - w * cos(a)
                p["Lraise_"] = p.get("Lraise_", 0) + w * cos(a)
                p["twist"] = p.get("twist", 0) - w * .22 * cos(a)
                p["yaw"] = p.get("yaw", 0) + w * .18 * cos(a)
                p["sway"] = p.get("sway", 0) + (.05 if kind == "run" else .09) * sin(a)
                p["bob"] = p.get("bob", 0) + (-.06 + .17 * abs(sin(a + .5)) if kind == "run" else -.05 + .06 * abs(sin(a)))
                p["nod"] = p.get("nod", 0) + (4 if kind == "run" else 2) * sin(2 * a)
            who = self.others.get(c.get("look_at")) if isinstance(c.get("look_at"), str) else None
            extra = c.get("look", 0)
            if who:
                d = who.place(max(0, i) / max(1, self.frames - 1)) - self.place(max(0, i) / max(1, self.frames - 1))
                a = math.degrees(math.atan2(d.x, -d.y) - self.heading())
                extra = min(62, max(-62, (a + 180) % 360 - 180))
                p["twist"] = p.get("twist", 0) + extra * .2
                p["nod"] = p.get("nod", 0) - min(20, max(-20, (who.size - self.size) * 45 / max(.8, d.length)))
                extra *= .8
            p["yaw"] = p.get("yaw", 0) + extra
            frame = {}
            for k in CHANNELS:
                want = float(p.get(k, 0))
                key = k[1:] if k[0] in "RL" and k[1:] in LIMB else k
                f = SPEED.get(key)
                if walking and key in ("y", "x", "bob", "raise_"):
                    f = None if key in ("y", "x") else 12
                if f is None or k not in pos or still:
                    vel[k] = 0 if k not in pos else (want - pos[k]) * FPS * .5
                    pos[k] = want
                else:
                    w = f * math.tau
                    for _ in range(4):
                        dt = 1 / FPS / 4
                        vel[k] += (w * w * (want - pos[k]) - 2 * .62 * w * vel[k]) * dt
                        pos[k] += vel[k] * dt
                frame[k] = pos[k]
            q = p.get("shiver", 0)
            for k, g, f in (("yaw", 2.2, 31), ("sway", .018, 37), ("Rraise_", 2.5, 41), ("Lraise_", 2.5, 35), ("bob", .008, 43)):
                frame[k] += q * g * sin(t * f + g)
            near = [t - b for b in blinks if 0 <= t - b < .15]
            frame["blink"] = 0 if still else max(p.get("blink", 0), (.7 if near[0] < .03 or near[0] > .11 else 1) if near else 0)
            # the mouth moves only on this person's own quoted words (make.py works out when); `gape` is a sneeze
            word = next((x for x in c.get("words", []) if x[0] <= t < x[1]), None)
            frame["talk"] = max(p.get("gape", 0), .15 + .85 * abs(cos((t - word[0]) * 10)) if word else 0)
            for j, (o, f, chained) in enumerate(self.swing):
                back = -(min(62, speed * 9) if trip or now[0] == "run" else 0) - (25 if now[0] == "run" and not trip else 0) - 5 * (1 + sin(t * 2.1 + j))
                back *= -1  # + swings towards the rig's front, so trailing cloth is negative below
                sx = back * (.45 if chained else 1) + frame["lean"] * (0 if chained else .8) - vel["bob"] * 9
                sz = 7 * sin(t * 2.7 + j) + vel["sway"] * 16 + vel["yaw"] * .03
                w = f
                for _ in range(4):
                    dt = 1 / FPS / 4
                    s = sway[j]
                    s[2] += (w * w * (sx - s[0]) - .7 * w * s[2]) * dt
                    s[3] += (w * w * (sz - s[1]) - .7 * w * s[3]) * dt
                    s[0] += s[2] * dt
                    s[1] += s[3] * dt
            frame["swing"] = [(s[0], s[1]) for s in sway]
            if i >= 0:
                out.append(frame)
        self.track, self.stretchy = out, any(f["Rlonger"] or f["Llonger"] for f in out)

    def turn(self, key, m):
        pb, rest = self.bones[key]
        q = (rest.transposed() @ m @ rest).to_quaternion()
        if q.dot(pb.rotation_quaternion) < 0:
            q.negate()
        pb.rotation_quaternion = q

    def move(self, key, v):
        pb, rest = self.bones[key]
        pb.location = rest.transposed() @ Vector(v)

    def pose(self, t, u):
        if self.track is None:
            self.plan()
        p = self.track[min(self.frames - 1, max(0, round(t * FPS)))]
        rad = math.radians
        rot = Matrix.Rotation
        pos = self.place(u)
        lift, by = p["rise"] * K * self.size, self.carrier()
        if by:
            by.pose(t, u)
            lift += (SEAT[2] * by.size if self.perched() else .86 * by.size) + by.track[min(self.frames - 1, max(0, round(t * FPS)))]["bob"] * K - (0 if self.perched() else .1 * self.size)
        self.root.location = (pos.x, pos.y, lift + self.height(t))
        self.root.rotation_euler = (0, 0, self.heading() + rad(self.wheel(u)))
        self.arm.rotation_euler = (rad(p["pitch"]), 0, pi)
        # hips never rise higher than the planted feet can reach
        up = p["bob"]
        for s, side in (("R", 1), ("L", -1)):
            reach = math.hypot(p[s + "y"] - p["shift"], p[s + "x"])
            if reach < 1.7:
                up = min(up, math.sqrt(1.755 ** 2 - reach ** 2) + p[s + "z"] - 1.75)
        self.move("torso", (p["sway"], p["shift"], up))
        self.turn("chest", rot(rad(p["twist"]), 3, "Z") @ rot(rad(p["side"]), 3, "Y") @ rot(rad(-p["lean"]), 3, "X"))
        self.turn("hips", rot(rad(p["twist"] * -.35), 3, "Z") @ rot(rad(-p["lean"] * .25), 3, "X"))
        self.turn("head", rot(rad(p["yaw"]), 3, "Z") @ rot(rad(p["tip"]), 3, "Y") @ rot(rad(-p["nod"] + p["lean"] * .55), 3, "X"))
        for s, m in (("R", 1), ("L", -1)):
            a = arm_matrix((p[s + "raise_"], p[s + "out"] + p[s + "fan"] * .3, p[s + "in"], p[s + "roll"]))
            e = rot(rad(-p[s + "fan"]), 3, "Y") @ rot(rad(max(0, p[s + "elbow"])), 3, "X")
            h = rot(rad(p[s + "wrist"]), 3, "X")
            if m < 0:  # mirror left to right
                a, e, h = (Matrix(((q[0][0], -q[0][1], -q[0][2]), (-q[1][0], q[1][1], q[1][2]), (-q[2][0], q[2][1], q[2][2]))) for q in (a, e, h))
            self.turn(s + "upper", a)
            self.turn(s + "lower", e)
            self.turn(s + "hand", h)
            self.bones[s + "lower"][0].scale = (1, 1 + p[s + "longer"], 1)  # the forearm stretches, the hand keeps its size
            self.bones[s + "hand"][0].scale = (1, 1 / (1 + p[s + "longer"]), 1)
            self.move(s + "upper", (-m * p[s + "pinch"], p[s + "push"], p["hunch"]))
            self.move(s + "foot", (m * p[s + "x"], p[s + "y"], p[s + "z"]))
            self.turn(s + "foot", rot(rad(p[s + "toe"]), 3, "X"))
        for (o, _, _), (x, z) in zip(self.swing, p["swing"]):
            k = o.get("calm", 1)  # long hair swings less than cloth
            o.rotation_euler = (rad(max(-95, min(95, x if o.location.y > .3 else -x))) * k, rad(z) * k, 0)
        for o, move in self.live:
            move(o, t, u)
        self.face.pose(t, self.dur, p["blink"], p["talk"])
        v, ap = self.cfg.get("vanish"), self.cfg.get("appear")
        self.on = (v is None or u < v) and (ap is None or u >= ap)

    def keyframe(self, i):
        for o in [self.root, self.arm]:
            o.keyframe_insert("location", frame=i)
            o.keyframe_insert("rotation_euler", frame=i)
        for key, (pb, _) in self.bones.items():
            pb.keyframe_insert("rotation_quaternion", frame=i)
            if key == "torso" or key.endswith("foot") or key.endswith("upper"):
                pb.keyframe_insert("location", frame=i)
            if key[1:] in ("lower", "hand") and self.stretchy:
                pb.keyframe_insert("scale", frame=i)
        for o, *_ in self.swing:
            o.keyframe_insert("rotation_euler", frame=i)
        for o, _ in self.live:
            for path in ("location", "rotation_euler", "scale"):
                o.keyframe_insert(path, frame=i)
        if self.on != self.visible:
            self.visible = self.on
            for o in self.root.children_recursive:
                o.hide_render = o.hide_viewport = not self.on
                o.keyframe_insert("hide_render", frame=i)
                o.keyframe_insert("hide_viewport", frame=i)
        self.face.keyframe(i, self.on)  # last: the loop above switches every face picture on or off at once

    def eyes(self):
        """Where the eyes are now, in the world."""
        return self.socket["Head"].matrix_world @ Vector((0, .6, EYE_Z))
