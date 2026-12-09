"""Build original, four-gray 16px menu sprites and their native bitplanes."""
from pathlib import Path
import argparse
from PIL import Image,ImageDraw

ROOT=Path(__file__).resolve().parents[1]
NAMES=('folder','help','music','volume','usb','standby','power','account','pen_input','keyboard','bulb_off','bulb_on','bulb_bright','status_volume','status_muted')

def icons():
    result=[]
    # Index 0 is transparent; 1/2/3/4 are LCD dark through light.
    for name in NAMES:
        im=Image.new('P',(16,16),0);d=ImageDraw.Draw(im)
        if name=='folder':
            d.polygon([(2,4),(7,4),(9,6),(14,6),(14,14),(2,14)],fill=2)
            d.polygon([(1,2),(6,2),(8,4),(13,4),(13,12),(1,12)],fill=3,outline=1)
            d.line([(2,3),(5,3),(7,5),(12,5)],fill=4)
            d.polygon([(3,6),(15,6),(12,13),(1,13)],fill=3,outline=1)
            d.line([(4,7),(14,7)],fill=4);d.line([(2,12),(11,12),(13,8)],fill=2)
        elif name=='help':
            d.ellipse((2,2,15,15),fill=2);d.ellipse((0,0,13,13),fill=2,outline=1)
            d.arc((1,1,12,12),190,300,fill=4);d.arc((2,2,11,11),200,280,fill=3)
            d.line([(5,3),(8,3),(9,4),(9,6),(7,8),(7,9)],fill=4,width=2)
            d.rectangle((6,11,7,12),fill=4)
        elif name=='music':
            d.ellipse((1,2,14,15),fill=2);d.ellipse((0,0,13,13),fill=3,outline=1)
            d.pieslice((1,1,12,12),195,265,fill=4);d.pieslice((1,1,12,12),20,65,fill=4)
            d.ellipse((5,5,8,8),fill=2,outline=1);d.point((6,6),fill=4)
            d.polygon([(10,3),(15,2),(15,11),(13,12),(11,11),(12,9),(14,9),(14,5),(11,6),(11,13),(9,14),(7,13),(8,11),(10,11)],fill=1)
            d.line([(11,4),(14,3)],fill=4)
        elif name=='volume':
            d.polygon([(2,7),(5,7),(9,3),(9,14),(5,11),(2,11)],fill=2)
            d.polygon([(0,6),(4,6),(8,2),(8,13),(4,10),(0,10)],fill=3,outline=1)
            d.line([(1,7),(4,7),(7,4)],fill=4);d.line([(5,6),(5,10),(7,12)],fill=2)
            d.arc((7,4,12,11),285,75,fill=1);d.arc((6,1,15,14),285,75,fill=1)
            d.point((12,4),fill=4);d.point((14,5),fill=4)
        elif name=='usb':
            d.line([(8,8),(8,12),(6,14),(3,14),(2,13)],fill=2,width=3)
            d.line([(7,8),(7,11),(5,13),(2,13),(1,12)],fill=1,width=2)
            d.rounded_rectangle((3,4,12,10),radius=2,fill=2,outline=1)
            d.line([(4,5),(10,5)],fill=4)
            d.rectangle((4,0,11,5),fill=3,outline=1)
            d.line([(5,1),(10,1)],fill=4);d.rectangle((6,2,6,3),fill=1);d.rectangle((9,2,9,3),fill=1)
        elif name=='standby':
            d.ellipse((1,1,14,14),fill=2);d.ellipse((0,0,13,13),fill=3,outline=1)
            d.arc((1,1,12,12),100,260,fill=4)
            d.ellipse((6,-3,17,8),fill=0)
            d.line([(8,0),(7,2),(7,5),(9,8),(12,9),(13,9)],fill=2)
            d.line([(11,1),(11,3)],fill=4);d.point((10,2),fill=4);d.point((12,2),fill=4)
        elif name=='power':
            d.ellipse((2,2,15,15),fill=2);d.ellipse((0,0,13,13),fill=3,outline=1)
            d.arc((1,1,12,12),190,295,fill=4);d.arc((2,2,11,11),10,100,fill=2)
            d.arc((3,3,10,10),305,235,fill=1,width=2)
            d.arc((4,4,9,9),305,235,fill=4)
            d.rectangle((6,2,7,7),fill=1);d.line([(6,2),(6,7)],fill=4)
        elif name=='account':
            d.rounded_rectangle((0,0,15,15),radius=3,fill=2,outline=4)
            d.rectangle((2,2,13,5),fill=3)
            d.ellipse((5,3,10,8),fill=4)
            d.ellipse((3,9,12,18),fill=4);d.line([(5,14),(12,14)],fill=3)
        elif name=='pen_input':
            # Status sprites use a flat, high-contrast native pixel grid.
            # No resampling, antialiasing, drop shadows or one-pixel gray keys.
            d.rectangle((1,1,10,14),fill=4,outline=1)
            for y in (4,7):d.line([(3,y),(7,y)],fill=1)
            d.polygon([(12,1),(15,4),(7,12),(3,14),(4,10)],fill=1)
            d.line([(12,3),(5,10)],fill=4);d.point((4,12),fill=4)
        elif name=='keyboard':
            d.polygon([(1,3),(14,3),(15,4),(15,13),(14,14),(1,14),(0,13),(0,4)],fill=4,outline=1)
            for y in (6,9):
                for x in (2,5,8,11):d.rectangle((x,y,x+1,y+1),fill=1)
            d.line([(4,12),(11,12)],fill=1)
        elif name in ('status_volume','status_muted'):
            d.polygon([(1,6),(4,6),(8,2),(8,13),(4,10),(1,10)],fill=4,outline=1)
            d.line([(4,6),(4,10)],fill=1)
            if name=='status_muted':
                d.line([(11,6),(15,10)],fill=1);d.line([(11,10),(15,6)],fill=1)
            else:
                d.line([(11,5),(12,6),(12,9),(11,10)],fill=1)
                d.line([(13,2),(15,4),(15,11),(13,13)],fill=1)
        else:
            on=name!='bulb_off';bright=name=='bulb_bright'
            d.ellipse((4,3,11,10),fill=4,outline=1)
            d.rectangle((6,10,9,13),fill=4,outline=1)
            d.line([(6,12),(9,12)],fill=1);d.line([(7,15),(8,15)],fill=1)
            if on:
                d.line([(6,6),(7,8),(9,6)],fill=1)
                for a,b in [((7,0),(7,1)),((0,6),(2,6)),((13,6),(15,6))]:d.line((a,b),fill=1)
            else:d.line([(3,12),(12,3)],fill=1)
            if bright:
                for a,b in [((1,1),(2,2)),((13,1),(14,0)),((1,11),(2,10)),((13,10),(14,11))]:d.line((a,b),fill=1)
        result.append(im)
    return result

def header(images):
    lines=['/* SPDX-License-Identifier: Apache-2.0; generated by tools/prepare_theme_icons.py. */',
           f'static const unsigned short menu_icons[{len(images)}][16][3]={{']
    for name,im in zip(NAMES,images):
        lines.append(' /* '+name+' */ {')
        for y in range(16):
            planes=[sum(((im.getpixel((x,y))>>b)&1)<<x for x in range(16))for b in range(3)]
            lines.append('  {'+','.join(f'0x{p:04x}'for p in planes)+'},')
        lines.append(' },')
    return '\n'.join(lines+['};',''])

def main():
    p=argparse.ArgumentParser();p.add_argument('--check',action='store_true');p.add_argument('--preview',type=Path);a=p.parse_args()
    images=icons();generated=header(images);dest=ROOT/'firmware-600/src/ui/theme_icons.h'
    if a.check:assert dest.read_text(encoding='utf-8')==generated,'regenerate native icons'
    else:dest.write_text(generated,encoding='utf-8',newline='\n')
    if a.preview:
        atlas=Image.new('L',(len(images)*24,24),200);palette=(200,0,55,150,240)
        for n,im in enumerate(images):
            gray=Image.new('L',(16,16));gray.putdata([palette[v]for v in im.getdata()]);atlas.paste(gray,(n*24+4,4))
        a.preview.parent.mkdir(parents=True,exist_ok=True);atlas.resize((len(images)*24*4,96),Image.Resampling.NEAREST).save(a.preview)
    print('Verified'if a.check else 'Generated',dest)
if __name__=='__main__':main()
