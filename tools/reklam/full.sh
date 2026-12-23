# full.sh ad kaynak modul kare ses
cd /tmp/claude-0/s/826362613219/scratchpad/w; export ROOT=$2 MOD=$3
for f in "yatay 1920 1080" "dikey 1080 1920"; do set -- $1 $2 $3 $4 $5 $f; o=$1-$6; mkdir -p $o
for k in 1 2 3; do node render.mjs $o $7 $8 6 seq 0 $4 & done; wait
rm -f $o/*.lock; ffmpeg -y -loglevel error -framerate 24 -i $o/%04d.jpg -i $5 -c:v libx264 -preset medium -crf 18 -pix_fmt yuv420p -vf "scale=out_color_matrix=bt709:out_range=tv" -colorspace bt709 -color_primaries bt709 -color_trc bt709 -af loudnorm=I=-14:TP=-1.5 -ar 48000 -c:a aac -b:a 192k -movflags +faststart $o.mp4 && ls -la $o.mp4; done
