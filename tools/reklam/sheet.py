import sys,glob
from PIL import Image
d,c,w=sys.argv[1],int(sys.argv[2]),int(sys.argv[3]);f=sorted(glob.glob(d+'/t*.jpg'));im=[Image.open(x) for x in f];h=im[0].height*w//im[0].width
s=Image.new('RGB',(c*w,-(-len(im)//c)*h))
for i,m in enumerate(im):s.paste(m.resize((w,h),3),(i%c*w,i//c*h))
s.save(d+'/sheet.png')
