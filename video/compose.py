"""Montaje: rótulos (titles.html, dibujados fotograma a fotograma con transparencia) sobre las tomas rodadas.
  python3 compose.py preview            # un fotograma por escena en frames/t_<escena>.png (sobre la toma si existe)
  python3 compose.py build [escena…]    # final/<n>_<escena>.mp4 por escena (todas, o solo las nombradas)
  python3 compose.py join               # une las escenas (concat, sin recodificar) → work/video.mp4
El guion de montaje está en edl.json: [{"id": "hook", "src": "scenes/x.mp4", "ss": 0.0, "dur": 2.0, "titles": "hook", "opt": {}}]
"""
import asyncio, json, os, subprocess, sys
from playwright.async_api import async_playwright

OUT = '/home/claude/trailer'
FPS = 30
ENC = ['-c:v', 'libx264', '-crf', '22', '-preset', 'slow', '-maxrate', '10M', '-bufsize', '10M', '-profile:v', 'high', '-level', '4.2', '-pix_fmt', 'yuv420p', '-r', str(FPS), '-video_track_timescale', '15360', '-movflags', '+faststart']
# etalonaje común: un punto más de contraste y saturación y viñeta suave
GRADE = 'eq=contrast=1.06:saturation=1.12:gamma=0.98,vignette=PI/5.2'


async def main():
    mode = sys.argv[1] if len(sys.argv) > 1 else 'preview'
    # variantes (segundo vídeo): EDL=edl_v2.json TITLES=titles_v2.html TAG=v2 → final_v2/ y work/video_v2.mp4
    EDL, TIT, TAG = os.environ.get('EDL', 'edl.json'), os.environ.get('TITLES', 'titles.html'), os.environ.get('TAG', '')
    FIN = OUT + '/final' + ('_' + TAG if TAG else ''); os.makedirs(FIN, exist_ok=True)
    edl = json.load(open(OUT + '/' + EDL))
    only = set(sys.argv[2:])
    if mode == 'join':
        lst = OUT + '/work/concat.txt'
        open(lst, 'w').write(''.join("file '%s/%02d_%s.mp4'\n" % (FIN, i, sc['id']) for i, sc in enumerate(edl)))
        V = OUT + '/work/video' + ('_' + TAG if TAG else '') + '.mp4'
        subprocess.check_call(['ffmpeg', '-v', 'error', '-y', '-f', 'concat', '-safe', '0', '-i', lst, '-c', 'copy', '-movflags', '+faststart', V + '.part.mp4'])
        os.replace(V + '.part.mp4', V)
        print(subprocess.check_output(['ffprobe', '-v', 'error', '-show_entries', 'format=duration:stream=width,height,r_frame_rate,nb_frames', '-of', 'csv=p=0', V]).decode())
        return
    async with async_playwright() as p:
        b = await p.chromium.launch()
        pg = await b.new_page(viewport={'width': 1080, 'height': 1920}, device_scale_factor=1)
        await pg.goto('file://' + OUT + '/' + TIT)
        await pg.evaluate('document.fonts.ready')
        if os.environ.get('DATA'): await pg.evaluate('d => { window.__D = d }', json.load(open(os.environ['DATA'])))
        await pg.wait_for_timeout(400)
        for i, sc in enumerate(edl):
            if only and sc['id'] not in only: continue
            D = float(sc['dur']); n = int(round(D * FPS)); tid = sc.get('titles') or ''
            opt = json.dumps(sc.get('opt') or {})
            src = sc.get('src') and (OUT + '/' + sc['src'])
            if mode == 'preview':
                t = float(sc.get('pv', min(D - .3, 1.6)))
                await pg.evaluate("window.draw(%s, %f, %f, %s)" % (json.dumps(tid), t, D, opt))
                png = await pg.screenshot(omit_background=True, type='png')
                tp = OUT + '/work/_t.png'; open(tp, 'wb').write(png)
                dst = '%s/frames/t_%02d_%s.jpg' % (OUT, i, sc['id'])
                if src and os.path.exists(src):
                    look = 'scale=900:1600:flags=lanczos,crop=900:1372:0:0,pad=1080:1920:90:548:color=0x0b0b0f' if sc.get('ui') else 'scale=1080:1920:flags=lanczos,unsharp=5:5:0.5:5:5:0.0,' + GRADE
                    subprocess.check_call(['ffmpeg', '-v', 'error', '-y', '-ss', str(float(sc.get('ss', 0)) + t), '-i', src, '-i', tp, '-filter_complex', '[0:v]%s[b];[b][1:v]overlay=format=auto' % look, '-frames:v', '1', '-q:v', '3', dst])
                else:
                    subprocess.check_call(['ffmpeg', '-v', 'error', '-y', '-f', 'lavfi', '-i', 'color=c=0x30343c:s=1080x1920', '-i', tp, '-filter_complex', '[0:v][1:v]overlay=format=auto', '-frames:v', '1', '-q:v', '3', dst])
                print('preview', dst)
                continue
            dst = '%s/%02d_%s.mp4' % (FIN, i, sc['id']); tmp = dst.replace('.mp4', '.part.mp4')
            if src:
                # velocidad: "rate" < 1 ralentiza la toma (cámara lenta) con interpolación de fotogramas
                rate = float(sc.get('rate', 1))
                pre = ('setpts=PTS/%f,minterpolate=fps=30:mi_mode=mci:mc_mode=aobmc:vsbmf=1,' % rate) if rate != 1 else ''
                # tomas de la interfaz: sin etalonaje, reducidas a 900×1600 y colocadas tras la ventana del marco; las de cámara, a 1080×1920
                look = 'scale=900:1600:flags=lanczos,crop=900:1372:0:0,pad=1080:1920:90:548:color=0x0b0b0f' if sc.get('ui') else 'scale=1080:1920:flags=lanczos,unsharp=5:5:0.5:5:5:0.0,' + GRADE
                cmd = ['ffmpeg', '-v', 'error', '-y', '-ss', str(sc.get('ss', 0)), '-i', src, '-f', 'image2pipe', '-framerate', str(FPS), '-c:v', 'png', '-i', '-',
                       '-filter_complex', '[0:v]%s%s,fps=30[b];[b][1:v]overlay=format=auto:shortest=1,format=yuv420p' % (pre, look), '-frames:v', str(n)] + ENC + [tmp]
            else:
                cmd = ['ffmpeg', '-v', 'error', '-y', '-f', 'lavfi', '-i', 'color=c=0x0b0b0f:s=1080x1920:r=30', '-f', 'image2pipe', '-framerate', str(FPS), '-c:v', 'png', '-i', '-',
                       '-filter_complex', '[0:v][1:v]overlay=format=auto:shortest=1,format=yuv420p', '-frames:v', str(n)] + ENC + [tmp]
            ff = subprocess.Popen(cmd, stdin=subprocess.PIPE)
            for k in range(n):
                await pg.evaluate("window.draw(%s, %f, %f, %s)" % (json.dumps(tid), k / FPS, D, opt))
                ff.stdin.write(await pg.screenshot(omit_background=True, type='png'))
            ff.stdin.close()
            if ff.wait() == 0:
                os.replace(tmp, dst); print('escena', dst, n, 'fotogramas', flush=True)
            else:
                print('ERROR en', sc['id'], flush=True)
        await b.close()

asyncio.run(main())
