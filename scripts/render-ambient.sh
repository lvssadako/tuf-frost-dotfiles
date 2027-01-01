set -euo pipefail
g++ -O3 scripts/landscape.cpp -o landscape $(pkg-config --cflags --libs cairo)
mkdir -p modules/teto/.local/share/tuf-kasane-teto/ambient
d="$PWD/modules/teto/.local/share/tuf-kasane-teto/ambient"
i=0
for k in teto miku asuka rei;do for j in 0 1 2; do
 file=$d/$k-$j
 ./landscape "$i" "$j" | ffmpeg -v error -nostdin -y -f rawvideo -pixel_format bgra -video_size 1920x1200 -framerate 24 -i - -pix_fmt yuv420p -an -c:v libx264 -threads 4 -crf 19 -preset veryfast -movflags faststart "$file.mp4"
 magick preview.png -quality 92 "$file.jpg"
 echo "$file"
done; i=$((i+1)); done
