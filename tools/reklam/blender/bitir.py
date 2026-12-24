# python bitir.py film  -> yazı katmanı + ses + H.264 (24 kare/sn). Gerekli: numpy pillow imageio-ffmpeg
import sys,os,glob,subprocess,imageio_ffmpeg
from PIL import Image
os.chdir(os.path.dirname(os.path.abspath(__file__)));src=sys.argv[1];N=int(sys.argv[2]) if len(sys.argv)>2 else 873;fps=int(sys.argv[3]) if len(sys.argv)>3 else 24
bad=[]
for i in range(N):
    p=f'{src}/{i:04d}.png'
    try:Image.open(p).load();open(p[:-4]+'.json').close()
    except Exception as e:bad.append(i)
if bad:sys.exit(f'eksik/bozuk kareler: {bad}')
w=Image.open(f'{src}/0000.png').width;run=lambda *a:subprocess.run(a,check=True)
run(sys.executable,'yazi.py',src,'yazili',str(w));run(sys.executable,'audio2.py')
run(imageio_ffmpeg.get_ffmpeg_exe(),'-y','-loglevel','error','-framerate',str(fps),'-i','yazili/%04d.jpg','-i','a2.wav','-c:v','libx264','-preset','slow','-crf','17','-pix_fmt','yuv420p','-c:a','aac','-b:a','256k','-shortest','-movflags','+faststart','asis-film2.mp4');print('asis-film2.mp4 hazır')
