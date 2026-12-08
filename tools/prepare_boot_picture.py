"""Convert an image to the bounded 24-bit BMP accepted by the boot splash.

Requires Pillow. Keeps aspect ratio and fits inside 160x240, on white margins.
"""
import argparse
from pathlib import Path
from PIL import Image,ImageOps

def main():
 p=argparse.ArgumentParser(description=__doc__)
 p.add_argument('image',type=Path)
 p.add_argument('--output',type=Path,default=Path('BOOT.BMP'))
 a=p.parse_args()
 with Image.open(a.image)as original:
  picture=ImageOps.exif_transpose(original).convert('RGBA')
  picture.thumbnail((160,240),Image.Resampling.LANCZOS)
  canvas=Image.new('RGB',(160,240),'white')
  canvas.paste(picture,((160-picture.width)//2,(240-picture.height)//2),picture)
  canvas.save(a.output,format='BMP')
 print(a.output.resolve())
if __name__=='__main__':main()
