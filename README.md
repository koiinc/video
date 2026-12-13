# Clay-style road safety video

`output/tabiat-memandu-berbahaya.mp4`: a 31-second clay-animation video in Bahasa Malaysia about three dangerous driving habits:
speeding up on an orange light, cutting a queue, and driving slowly in the fast (right) lane.

Rebuild (needs Python with numpy, Pillow and opencv-python-headless, plus ffmpeg):

```
cd src
python3 render.py /tmp/frames
python3 audio.py /tmp/frames/events.json /tmp/audio.wav
ffmpeg -framerate 12 -i /tmp/frames/f%04d.png -i /tmp/audio.wav -r 24 -c:v libx264 -pix_fmt yuv420p -crf 18 -c:a aac -shortest ../output/tabiat-memandu-berbahaya.mp4
```
