# EDIT THE SEG LIST for your plates: (name, file in plates/, start s, duration s, ffmpeg crop). Needs models/selfie_multiclass.tflite from storage.googleapis.com/mediapipe-models/image_segmenter/selfie_multiclass_256x256/float32/latest/
# Cut free Pexels plates into the reference's segment structure, 720x1280 @30fps, plus person mattes (MediaPipe multiclass selfie).
import subprocess, os, json, numpy as np, cv2, mediapipe as mp
from mediapipe.tasks import python as mpt
from mediapipe.tasks.python import vision
FF = '/opt/homebrew/bin/ffmpeg'; P = 'plates'
# (name, file, src_start, dur, crop) crop = ffmpeg crop expr on the source before scaling to 720x1280
SEG = [
 ('A', '7643607.mp4', 0.5, 3.4, 'crop=iw:iw*16/9:0:(ih-iw*16/9)/2'),
 ('B', '7644020.mp4', 0.3, 5.6, 'crop=iw:iw*16/9:0:(ih-iw*16/9)/2'),
 ('C', '9032179-uhd_1440_2560_25fps.mp4', 0.2, 4.7, 'crop=iw:ih:0:0'),
 ('D', '7643607.mp4', 4.5, 8.5, 'crop=iw*0.9:iw*0.9*16/9:iw*0.05:(ih-iw*0.9*16/9)*0.3'),
 ('E', '7644020.mp4', 7.0, 4.4, 'crop=iw*0.88:iw*0.88*16/9:iw*0.1:(ih-iw*0.88*16/9)*0.4,hflip'),
 ('F', '7643607.mp4', 14.0, 3.3, 'crop=iw:iw*16/9:0:(ih-iw*16/9)/2'),
 ('R', '7643607.mp4', 0.5, 3.6, 'crop=iw:iw*16/9:0:(ih-iw*16/9)/2'),
]
opts = vision.ImageSegmenterOptions(base_options=mpt.BaseOptions(model_asset_path='models/selfie_multiclass.tflite'), output_confidence_masks=True, running_mode=vision.RunningMode.IMAGE)
seg = vision.ImageSegmenter.create_from_options(opts)
meta = {}
for name, f, ss, dur, crop in SEG:
    od = f'pf/{name}'; os.makedirs(od, exist_ok=True)
    subprocess.run([FF, '-v', 'error', '-y', '-ss', str(ss), '-t', str(dur), '-i', f'{P}/{f}', '-vf', f'{crop},scale=720:1280:flags=lanczos,fps=30', '-q:v', '3', f'{od}/f_%04d.jpg'], check=True)
    frames = sorted(x for x in os.listdir(od) if x.startswith('f_'))
    prev = None
    for fn in frames:
        img = cv2.imread(f'{od}/{fn}'); rgb = cv2.cvtColor(img, cv2.COLOR_BGR2RGB)
        res = seg.segment(mp.Image(image_format=mp.ImageFormat.SRGB, data=rgb))
        cm = res.confidence_masks                          # 0 bg, 1 hair, 2 body-skin, 3 face-skin, 4 clothes, 5 others(accessories)
        person = np.clip(sum(cm[i].numpy_view() for i in range(1, 6)), 0, 1).astype(np.float32)
        person = cv2.resize(person, (720, 1280), interpolation=cv2.INTER_LINEAR)
        # edge refine: guided by the image (joint bilateral-ish) + temporal smoothing to kill flicker
        g = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY).astype(np.float32) / 255
        person = cv2.ximgproc.guidedFilter(g, person, 8, 1e-3) if hasattr(cv2, 'ximgproc') else cv2.GaussianBlur(person, (0, 0), 1.6)
        if prev is not None: person = 0.65 * person + 0.35 * prev
        prev = person
        a8 = np.clip(person * 255, 0, 255).astype(np.uint8); cv2.imwrite(f'{od}/m_{fn[2:-4]}.png', np.dstack([np.full_like(a8, 255)] * 3 + [a8]))
    meta[name] = dict(file=f, start=ss, dur=dur, frames=len(frames))
    print(name, len(frames), 'frames')
json.dump(meta, open('pf/meta.json', 'w'), indent=1)
