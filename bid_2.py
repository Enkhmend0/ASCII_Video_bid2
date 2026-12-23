"""Render the Crimson edition of the Бид 2 ASCII Reel on macOS."""

import argparse
import os
from pathlib import Path
import re
import subprocess
from tempfile import TemporaryDirectory

import cv2 as cv
import numpy as np
from PIL import Image, ImageDraw, ImageFont

font=lambda n:ImageFont.truetype('/System/Library/Fonts/Menlo.ttc',n)
bold=lambda n:ImageFont.truetype('/System/Library/Fonts/Supplemental/Arial Bold.ttf',n)
ink=" .,:-=+ioX%#$@"
glyphs=ink+"|/\\_"
tiles=[]
for ch in glyphs:
 im=Image.new("L",(9,16))
 ImageDraw.Draw(im).text((4.5,7.5),ch,255,font(15),anchor='mm')
 tiles.append(np.array(im))
atlas=np.array(tiles)
times=[0,1.5,3,4.5,6,7,8.4,9.1,10.6,14,15,15.8,16.2,18,19,20,21,22,24,26,28,30]
centers=[553,555,602,690,705,783,787,805,891,915,912,668,654,690,700,746,709,590,542,565,556,540]
def follow(t):
    x = np.interp(t,times,centers)
    return round(x) - 237

def sample(frame,t):
    x = follow(t)
    shot = frame[84:636,x:x+474]
    return cv.resize(shot,(120,75),
        interpolation=cv.INTER_AREA)

def luma(rgb):
    b,g,r = cv.split(rgb)
    peak = rgb.max(axis=2)
    y = .3*r + .5*g + .2*b
    return .65*y + .35*peak

def sharpen(y):
    blur = cv.GaussianBlur(y,(3,3),1)
    light = y + .65*(y-blur)
    return light.clip(0,255)

def symbols(light):
    tone = (light/255) ** .62
    ids = tone * (len(ink)-1)
    return ids.round().astype(int)

def contours(y,ids):
    dy,dx = np.gradient(y)
    edge = np.hypot(dx,dy) > 59
    slope = np.sign(dx*dy)
    line = np.where(slope>0,1,2)
    line[abs(dx)>2*abs(dy)] = 0
    line[abs(dy)>2*abs(dx)] = 3
    ids[edge] = len(ink)+line[edge]
    return ids

def typeset(ids):
    grid = atlas[ids]
    rows = grid.transpose(0,2,1,3)
    text = rows.reshape(1200,120,9)
    odd = text[:,1::2]
    odd[:] = np.roll(odd,2,axis=0)
    return text.reshape(1200,1080)

def palette(rgb):
    y = luma(rgb)[:,:,None]
    tone = rgb.astype(float)
    red = (tone[:,:,2:3]-y).clip(0)
    tone += red*[-.22,-.19,.28]
    color = 306*(tone.clip(0)/255)**.65
    return cv.convertScaleAbs(color)

def terminal(rgb,mask):
    tint = cv.resize(rgb,(1080,1200),
        interpolation=cv.INTER_NEAREST)
    a = cv.merge([mask]*3)
    text = cv.multiply(tint,a,scale=1/203)
    halo = cv.resize(rgb,(1080,1200))
    return cv.addWeighted(text,1,halo,.335,0)

def stage(frame,t):
    rgb = sample(frame,t)
    y = luma(rgb)
    ids = symbols(sharpen(y))
    ids = contours(y,ids)
    mask = typeset(ids)
    return terminal(palette(rgb),mask)

accent='#ff7356';white='#f2eee8';muted='#a4a4b0'
base=Image.new('RGB',(1080,720),'#080a0e');d=ImageDraw.Draw(base)
d.text((46,24),'БИД 2',white,bold(44));d.text((215,31),'ROKIT BAY',muted,font(32))
d.text((932,33),'bid_2.py',accent,font(32),anchor='rt')
d.line((42,94,1030,94),'#333339',2)
d.text((48,630),'00:39',muted,font(25));d.text((942,630),'01:09',muted,font(25),anchor='rt')
base=np.array(base)[:,:,::-1].copy()
raw=Path(__file__).read_text(encoding='utf-8')
lines=raw[raw.index('def follow'):raw.index('accent=')].rstrip().splitlines()
f=font(34);cw=f.getlength('A')
cells=[]
for j,line in enumerate(lines):
 im=Image.new('RGB',(1080,60));d=ImageDraw.Draw(im)
 d.text((44,11),str(j+1).rjust(2),'#797e8c',font(27))
 x=115
 for tok in re.findall(r"\w+|[^\w]",line):
  col='#fe9174' if tok in ('def','return','int') else '#ffd080' if tok.isnumeric() else '#87d9ff' if tok in ('cv','np','frame','rgb','mask','light') else '#cbb2ff' if tok in ('sample','follow','symbols','palette','typeset','stage','contours','sharpen','luma','terminal') else white
  d.text((x,7),tok,col,f);x+=cw*len(tok)
 assert x<1070,(line,x)
 cells.append(np.array(im)[:,:,::-1].copy())
def panel(n, wave):
 p=base.copy()
 pos=(len(lines)-1)*n/749
 active=int(pos)
 if not lines[active]:active+=1
 first=max(0,min(len(lines)-7,active-3))
 for j in range(first,first+7):
  y=113+60*(j-first)
  if j==active:
   p[y:y+60]=(55,39,24)
   p[y:y+60,:7]=(254,201,103)
  p[y:y+60]=cv.add(p[y:y+60],cells[j])
 for j,a in enumerate(wave):
  h=int(a*29)+2;xx=48+j*6
  p[583-h:584+h,xx:xx+3]=(86,115,255) if j<=n/5 else (79,73,71)
 p[:4,:int((n+1)*1080/750)]=(86,115,255)
 return p
lyrics=[l.strip().split(' ',1) for l in Path(__file__).with_name('lyrics.txt').read_text(encoding='utf-8').splitlines()]
starts=[float(l[0]) for l in lyrics]+[30]
caps={}
sync=[[.56,1.13,1.59,1.84,2.01],[2.17,2.35,2.94,3.39,3.86],[4.12,4.69,5.04,5.74],[6.10,6.64,6.99,7.12,7.4,7.68],[7.90,8.08,8.62],[9.54,9.79,10.16,11.03,11.23,11.39],[11.8,12.21,13.02],[13.48,13.94,14.41,14.69,14.92],[15.32,16.29],[17.15,17.48,18.02,18.24],[18.99,19.46,20.09,20.23],[20.60,21.22,21.54],[22.25,22.47,22.96],[23.55,24.55,24.91],[25.06,25.43],[26.36,26.87,27.29,27.75],[28.17,28.59,28.86,29.64]]
def caption(img,t):
 i=np.searchsorted(starts,t+.03,side='right')-1
 img[921:]=cv.multiply(img[921:],fade,scale=1/255)
 if i<0:return
 line=lyrics[i][1];words=line.split()
 assert len(sync[i])==len(words),(i,words)
 j=max(0,np.searchsorted(sync[i],t+.02,side="right")-1)
 if (i,j) not in caps:
  im=Image.new('RGB',(1080,100));d=ImageDraw.Draw(im)
  size=58
  while bold(size).getlength(line)>895:size-=1
  face=bold(size);x=507-face.getlength(line)/2
  for a,w in enumerate(words):
   d.text((x,50),w,('#ff9d70' if a==j else '#fffaf3'),face,anchor='lm')
   x+=face.getlength(w+' ')
  caps[i,j]=np.array(im)[:,:,::-1].copy()
 img[1040:1140]=cv.add(img[1040:1140],caps[i,j])
fade=np.broadcast_to(np.linspace(1,.025,279)[:,None,None]**1.4,(279,1080,3)).astype('float32')
fade=np.uint8(fade*255)


def render_frames(source, silent_video, pcm_path):
    cv.setNumThreads(2)
    audio = np.fromfile(pcm_path, dtype="<i2").astype(float)
    windows = np.array_split(audio, 150)
    wave = np.array([np.sqrt(np.mean(window ** 2)) for window in windows])
    if wave.max() > 0:
        wave /= wave.max()

    video = cv.VideoCapture(str(source))
    try:
        if not video.isOpened():
            raise ValueError("Could not decode the source video.")
        size = (round(video.get(cv.CAP_PROP_FRAME_WIDTH)), round(video.get(cv.CAP_PROP_FRAME_HEIGHT)))
        if size != (1280, 720) or abs(video.get(cv.CAP_PROP_FPS) - 25) > 0.01:
            raise ValueError("Use the original 1280 × 720, 25 fps cut. The crop and captions are timed for it.")
        video.set(cv.CAP_PROP_POS_FRAMES, 39 * 25)
        writer = cv.VideoWriter(str(silent_video), cv.VideoWriter_fourcc(*"avc1"), 25, (1080, 1920))
        try:
            if not writer.isOpened():
                raise ValueError("Could not open the H.264 encoder.")
            for index in range(750):
                ok, frame = video.read()
                if not ok:
                    raise ValueError(f"The source ended before frame {index + 1} of the excerpt.")
                picture = stage(frame, index / 25)
                caption(picture, index / 25)
                writer.write(np.vstack((picture, panel(index, wave))))
        finally:
            writer.release()
    finally:
        video.release()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path, help="Path to your local copy of the original video")
    parser.add_argument("-o", "--output", type=Path, default=Path("rendered/Bid2-Crimson.mp4"))
    args = parser.parse_args()
    source, output = args.source.expanduser().resolve(), args.output.expanduser().resolve()
    if not source.is_file():
        parser.error(f"Source file not found: {source}")
    if output.exists():
        parser.error(f"Output already exists: {output}")
    if output.suffix.lower() != ".mp4":
        parser.error("Output must have an .mp4 extension.")

    output.parent.mkdir(parents=True, exist_ok=True)
    helper_source = Path(__file__).with_name("media.m")
    try:
        with TemporaryDirectory(prefix=".bid2-", dir=output.parent) as scratch:
            scratch = Path(scratch)
            helper, pcm = scratch / "media", scratch / "waveform.pcm"
            silent, joined = scratch / "silent.mp4", scratch / "crimson.mp4"
            subprocess.run(
                ["clang", "-fobjc-arc", "-Wno-deprecated-declarations", "-framework", "AVFoundation",
                 "-framework", "CoreMedia", "-framework", "Foundation", helper_source, "-o", helper],
                check=True,
            )
            subprocess.run([helper, "extract", source, pcm], check=True)
            render_frames(source, silent, pcm)
            subprocess.run([helper, "mux", source, silent, joined], check=True)
            # Publish the completed file without replacing a file from another run.
            os.link(joined, output)
    except (OSError, ValueError, subprocess.CalledProcessError) as error:
        parser.exit(1, f"Render failed: {error}\n")
    print(output)


if __name__ == "__main__":
    main()
