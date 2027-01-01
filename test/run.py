#!/usr/bin/env python3
"""Runs every check:  python3 test/run.py   (needs: pip install playwright, Chrome, npm)
ship.sh runs this first and won't publish if anything fails."""
import functools, http.server, json, math, re, shutil, subprocess, sys, tarfile, threading, time
from pathlib import Path
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parent.parent
CACHE = ROOT / 'test' / '.cache'
HTML = (ROOT / 'index.html').read_text()
results = []

def check(name, ok, detail=''):
    results.append(bool(ok))
    print(('  ok    ' if ok else '  FAIL  ') + name + (f'   [{detail}]' if detail != '' else ''), flush=True)

def fetch_libs():
    """The two libraries the page loads, kept locally so tests don't depend on a CDN."""
    for pkg in set(re.findall(r'cdn\.jsdelivr\.net/npm/((?:@[\w-]+/)?[\w-]+@[\d.]+)/', HTML)) | {'iwer@2.10.0'}:
        d = CACHE / pkg.replace('/', '__')
        if (d / 'package').exists(): continue
        d.mkdir(parents=True, exist_ok=True)
        out = subprocess.run(['npm', 'pack', pkg, '--silent'], cwd=d, check=True, capture_output=True, text=True).stdout.split()[-1]
        with tarfile.open(d / out) as t: t.extractall(d, filter='data')

def lib(route):
    pkg, path = re.search(r'/npm/((?:@[\w-]+/)?[\w-]+@[\d.]+)/(.+?)(?:\?|$)', route.request.url).groups()
    f = CACHE / pkg.replace('/', '__') / 'package' / path
    kind = {'.js': 'text/javascript', '.css': 'text/css'}.get(f.suffix, 'application/octet-stream')
    route.fulfill(path=f, headers={'access-control-allow-origin': '*', 'content-type': kind})

class Quiet(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a): pass

PNG = __import__('base64').b64decode('iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mNk+M9QDwADhgGAWjR9awAAAABJRU5ErkJggg==')

# The test browser's camera isn't a "rear" one and it has no motion sensors, so fill in both
PHONE = """const m=navigator.mediaDevices,o=m.getUserMedia.bind(m); m.getUserMedia=c=>o(c).catch(()=>o({video:true}));
setInterval(()=>{ for(const ty of ['deviceorientation','deviceorientationabsolute']) dispatchEvent(new DeviceOrientationEvent(ty,{alpha:0,beta:65,gamma:0,absolute:ty!='deviceorientation'}));
  dispatchEvent(new DeviceMotionEvent('devicemotion',{accelerationIncludingGravity:{x:0,y:8.9,z:4.1},acceleration:{x:0,y:0,z:0},rotationRate:{alpha:0,beta:0,gamma:0},interval:16})); },16);"""

ARCORE = """
;(()=>{ const d=new IWER.XRDevice({...IWER.metaQuest3}); d.installRuntime({forceInstall:true}); d.stereoEnabled=false; let w=0,go=false,ph=0,last=performance.now(); window.__walk=v=>go=v;
 setInterval(()=>{ const n=performance.now(),dt=(n-last)/1000; last=n; if(go){ w+=1.3*dt; ph+=12*dt; } d.position.set(0,1.42+.02*Math.sin(ph),-w); d.quaternion.set(Math.sin(-.13),0,0,Math.cos(-.13));
  dispatchEvent(new DeviceMotionEvent('devicemotion',{accelerationIncludingGravity:{x:0,y:9.8+(go?2.6*Math.sin(ph):0),z:0}}));
  dispatchEvent(new DeviceOrientationEvent('deviceorientationabsolute',{alpha:0,beta:75,gamma:0,absolute:true})); },16); })();"""

def make_recording(drift=0.0):
    """A pretend phone recording with a known amount of tracking drift (meters per second)."""
    F = []
    for i in range(37 * 30):
        t = i / 30; yaw = .6 * math.sin((t - 7) / 10 * 2 * math.pi) if 7 < t < 17 else 0
        z = -1.7 * (1 - math.cos((t - 17) / 13 * 2 * math.pi)) if 17 < t < 30 else 0
        a, b = yaw / 2, -.25
        F.append([t, drift * t, 1.45, z, math.cos(a) * math.sin(b), math.sin(a) * math.cos(b), -math.sin(a) * math.sin(b),
                  math.cos(a) * math.cos(b), -math.degrees(yaw), 1, 0, 0, -2.2, 0, -2.2, 1.73])
    return dict(v=1, app='test', mode='slam', phone='test', aspect=.5, compassFix=0, frames=F, pics=[], points=[], track=[])

def main():
    fetch_libs()
    srv = http.server.ThreadingHTTPServer(('127.0.0.1', 0), functools.partial(Quiet, directory=str(ROOT)))
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    url = f'http://127.0.0.1:{srv.server_port}/'
    with sync_playwright() as p:
        chrome = next((c for c in map(shutil.which, ('google-chrome', 'chromium', 'chrome')) if c), None)
        b = p.chromium.launch(**({'executable_path': chrome} if chrome else {'channel': 'chrome'}), args=['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader',
            '--use-fake-ui-for-media-stream', '--use-fake-device-for-media-stream'])
        errors = []
        SENSORS = ['accelerometer', 'gyroscope', 'magnetometer']
        def page(q='sim', perms=('geolocation', 'camera', *SENSORS), html=None, init=None, roads=True, **k):
            c = b.new_context(**{'viewport': {'width': 390, 'height': 780}, 'permissions': list(perms),
                'geolocation': {'latitude': 40.7, 'longitude': -74, 'accuracy': 8}, **k})
            g = c.new_page(); g.set_default_timeout(30000); g.route('**/cdn.jsdelivr.net/**', lib)
            g.asked = []; g.east = 0
            def grid(a, b):             # south of a line, the streets also go across and then up to the destination
                return {'code': 'Ok', 'routes': [{'geometry': {'coordinates': [a, [b[0], a[1]], b]}}]}
            def directions(r):          # pretend street: 120 m north, then 120 m east, from wherever you ask
                a = [float(x) for x in re.search(r'/foot/([-\d.]+),([-\d.]+);', r.request.url).groups()]; g.asked.append(a)
                if not roads: return r.abort()
                if g.east and a[1] < g.east: return r.fulfill(json=grid(a, [float(x) for x in re.search(r';([-\d.]+),([-\d.]+)', r.request.url).groups()]), headers={'access-control-allow-origin': '*'})
                k = 1 / 111195; e = k / math.cos(math.radians(a[1]))
                r.fulfill(json={'code': 'Ok', 'routes': [{'geometry': {'coordinates': [a, [a[0], a[1] + 60 * k], [a[0], a[1] + 120 * k], [a[0] + 60 * e, a[1] + 120 * k], [a[0] + 120 * e, a[1] + 120 * k]]}}]}, headers={'access-control-allow-origin': '*'})
            g.route('**/routing.openstreetmap.de/**', directions)
            g.route('**/tile.openstreetmap.org/**', lambda r: r.fulfill(body=PNG, content_type='image/png'))
            g.route('**/nominatim.openstreetmap.org/**', lambda r: r.fulfill(json=[{'lat': '40.7546', 'lon': '-73.9819', 'name': 'Test Donuts', 'display_name': 'x'}], headers={'access-control-allow-origin': '*'}))
            if html: g.route(re.compile(r'/index\.html'), lambda r: r.fulfill(body=html, content_type='text/html'))
            if init: g.add_init_script(init)
            g.on('pageerror', lambda e: errors.append(str(e)[:300]))
            g.goto(url + 'index.html?test&' + q); g.wait_for_function('window.__t'); return g

        print('Basics')
        v = (ROOT / 'version.txt').read_text().strip()
        check('version number matches in both places', f"const VERSION = '{v}'" in HTML, v)
        g = page()
        h = g.evaluate('()=>[__t.headingOf(0,80,0),__t.headingOf(270,80,0),__t.headingOf(90,45,0),__t.headingOf(180,80,0),__t.headingOf(0,0,0)]')
        check('compass math: north, east, west, south', all(abs((a - w + 180) % 360 - 180) < .1 for a, w in zip(h, (0, 90, -90, 180))) and h[4] is None)
        h = g.evaluate("()=>{const f=b=>__t.onOri({alpha:100,beta:b,gamma:0,absolute:false,webkitCompassHeading:90}); f(80); const a=__t.st().camHeading; f(45); f(85); return [a,__t.st().camHeading]}")
        check('iPhone compass waits for a tilted phone, then holds', h[0] is None and abs(h[1] - 90) < .1, h)

        print('Anchoring (perfect tracking, shaky hand, noisy compass)')
        r = g.evaluate((ROOT / 'test' / 'anchor.js').read_text())
        for name, x in r.items():
            if not isinstance(x, dict): continue
            check(name + ': faces ahead when walking, you when still', x['faces_forward'] in ('100%', '-') and x['faces_you'] in ('100%', '-'), f"ahead {x['faces_forward']}, you {x['faces_you']}")
            if 'waved' in name or 'turn away' in name:
                check(name + ': she stays put in the world', x['moved_m'] <= .05, f"moved {x['moved_m']} m"); continue
            if 'known street' in name:
                check(name + ': walking corrects it', x['off_center_at_end'] <= 5, f"starts 25 deg off, ends {x['off_center_at_end']} deg off"); continue
            if 'walk' in name:
                check(name, x['moved_m'] > (5 if 'stop' in name else 15) and x['worst_angle'] <= 25 and int(x['fully_on_screen'][:-1]) >= (80 if 'noisy' in name else 100), x)
            else:
                check(name, x['moved_m'] <= .05 and x['fully_on_screen'] == '100%', x)
        w = r['walk then stop, no target']; check('leads from 15 feet, sits at 10', abs(w['leads_at_m'] - 4.6) < .5 and abs(w['sits_at_m'] - 3.05) < .4, f"{w['leads_at_m'] * 3.281:.0f} ft, {w['sits_at_m'] * 3.281:.0f} ft")
        m = g.evaluate((ROOT / 'test' / 'slither.js').read_text())
        check('slither: her body follows the path her head made', m['off_path_pct'] < 10, f"{m['off_path_pct']}% off")
        check('slither: starts at the head, which sways less than her body', 4 < m['head_sway_cm'] < m['body_sway_cm'] and m['head_turn_deg'] > 20, m)
        near = r['closest she comes (m)']
        check('closest distance is sensible for her size', 1.1 < near < 2, f'{near} m')

        print('Moods')
        m = g.evaluate((ROOT / 'test' / 'moods.js').read_text()); log = m['idle']['log']; when = {k: t for t, k in reversed(log)}
        check('bored: sit, chase her tail, sit, yawn, sleep', [k for _, k in log][-5:] == ['sit', 'tailChase', 'sit', 'yawn', 'sleep'], [k for _, k in log])
        if 'tailChase' in when and 'yawn' in when:
            again = [t for t, k in log if k == 'sit'][1]
            check('chases after about 10 s, yawns about 5 s later', 9 < when['tailChase'] - when['sit'] < 11 and 4 < when['yawn'] - again < 6, f"{when['tailChase'] - when['sit']:.1f} s, then {when['yawn'] - again:.1f} s")
        check('sleeps with her eyes shut', m['idle']['eyes'] == 0)
        w = m['right way']; check('glances back about every 5 s while walking, without turning round', 5 <= w['checkIns'] <= 8 and w['forward'] > 95 and w['waves'] == 0, f"{w['checkIns']} in 37 s, facing ahead {w['forward']}%")
        w = m['wrong way']; check('wrong way: stands up and waves in front of you, more than once', w['waves'] >= 2 and w['tall'] > .5 and w['eyesOnYou'] > 90 and w['onScreen'] > 90, f"{w['waves']} waves, {w['tall']} m tall, eyes on you {w['eyesOnYou']}%, on screen {w['onScreen']}%")
        check('sideways is not the wrong way', m['sideways']['waves'] == 0)

        print('Arrival dances')
        m = g.evaluate((ROOT / 'test' / 'dances.js').read_text()); K = m['kinds']
        for k, x in K.items():
            check(k + ': stays on screen and off the pavement', x['in'] == x['n'] and x['low'] > .02 and not x['bad'], f"{x['in']} of {x['n']} looks, lowest {x['low']:.2f}")
            check(k + ': then sits back down', 4.5 < x['secs'] < 9 and x['after'] == 'sit', f"{x['secs']:.1f} s, then {x['after']}")
        x = K['boogie']; check('boogie: arms go up, one at a time', x['armUp'] > .05 and x['armGap'] > .15, f"hand {x['armUp']:.2f} above the shoulder, {x['armGap']:.2f} apart")
        x = K['ribbon']; check('ribbon: whole body in the air, sweeping wide', x['up'] > .3 and x['side'] > 1, f"{x['up']:.2f} up, {x['side']:.2f} wide")
        x = K['worm']; check('worm: a hump rolls along her, ends standing with arms up', x['hump'] > .45 and x['last'] == 'stand' and x['armUp'] > .05, f"hump {x['hump']:.2f}")
        check('a different dance at each arrival', len(set(m['order'][:3])) == 3 and m['order'][3] == m['order'][0], m['order'])
        check('after dancing at a stop she curls up asleep', m['end'] == 'sleep', m['end'])

        print("Can't lose her")
        for name, x in g.evaluate((ROOT / 'test' / 'lost.js').read_text()).items():
            check(name + ': she is with you afterwards', x['near_pct'] >= 85 and not x['err'], x)
            if name.startswith('you '): check(name + ': she stays ahead', x['closest'] > 4.1 and x['farthest'] < 5.3, f"{x['closest']} to {x['farthest']} m")
            if 'drifts' in name: check(name + ": she doesn't shrink or grow", x['size_change_pct'] <= 15, f"{x['size_change_pct']}% change")

        js = lambda f: g.evaluate((ROOT / 'test' / f).read_text())
        print('Real-world tracking')
        m = js('jumps.js'); check("tracking corrections don't teleport her", m['worst_leap_cm'] < 80 and m['corrections'] > 5, m)
        for name, x in js('walking.js').items():
            check('knows you are walking: ' + name, x['leading_pct'] >= 95 and x['closest'] > 4 and (x['end'] == 'sit') == ('stop' in name), x)
        for name, x in js('corner.js').items():
            a = x['at_corner']; wild = 'GPS 12 m ahead' in name
            check(f'corner, {name}: waits for you instead of cutting it', x['cut_corner_m'] < (3.5 if wild else 1), f"left the street by {x['cut_corner_m']} m")
            if 'behind' not in name and not wild: check(f'corner, {name}: points down the new street as you arrive', a['state'] == 'point' and a['facing_new'] < 15, a)
            if 'light' in name: check(f'corner, {name}: stays where you can see her', x['visible_while_waiting_pct'] >= 90, f"{x['visible_while_waiting_pct']}%")
            if 'miss' in name: check(f'corner, {name}: lets it go, then says so', 'rushAhead' in x['states']); continue
            check(f'corner, {name}: back in front soon after you turn', x['back_in_front_s'] is not None and x['back_in_front_s'] < (17 if 'light' in name else 5) and x['leads_new_street_pct'] >= 70, f"{x['back_in_front_s']} s, then {x['leads_new_street_pct']}%")
        for name, x in js('side.js').items(): check(f'{name}: she stays in front of you, never at your side', x['worst_deg'] <= 16 and x['closest_ahead'] > 4 and x['after_stop_deg'] <= 16, x)
        for name, x in js('fps.js').items(): check(f'{name}: takes as long as it should, in the picture', 7.7 <= x['seconds'] <= 8.4 and x['frame'] >= 95, x)
        check('light enough for a phone: few separate pieces', g.evaluate("()=>{let n=0;__t.D.root.traverse(o=>{if(o.isMesh)n++});return n}") <= 45)
        for name, x in js('door.js').items():
            if 'past the door' in name: check('door, walk straight past: no dance, then calls you back', not x['danced'] and 'wave' in x['states'], x['states'][-60:]); continue
            if 'street over' in name: check('door, one street over: she is not fooled', not x['danced'] and x['excited_m'] is None); continue
            if 'mid-dance' in name: check('door, walk away mid-dance: she stays and finishes', x['danced'] and x['moved_while_dancing_m'] < .2, x['moved_while_dancing_m']); continue
            check(f'door, {name}: dances once you have stopped, facing you', x['danced'] and x['stopped_s'] is not None and 1 < x['danced_after_stop_s'] < 7 and x['facing_off_deg'] < 25, f"{x['danced_after_stop_s']} s after you stop")
            check(f'door, {name}: whole dance at a good distance, in the picture', 2.3 < x['dance_dist_m'] < 6.3 and x['in_frame'] >= 95 and x['moved_while_dancing_m'] < .2, f"{x['dance_dist_m']} m away, {x['in_frame']}%")
            if 'GPS' not in name: check(f'door, {name}: excited about 80 feet out, runs ahead at about 35', 20 <= x['excited_m'] <= 26 and 9 <= x['ran_m'] <= 12, f"{x['excited_m']} m, {x['ran_m']} m")
        for name, x in js('ahead.js').items():
            check('straight ahead of you: ' + name, x['worst_deg_off_line'] < 8, x)
        for name, x in js('framing.js').items():
            if name == 'aimed 15 left': check('aiming the phone sideways does not move her', x['off_path_deg'] <= 3, x); continue
            check('stays in the picture while leading: ' + name, x['in_frame'] >= (80 if 'glances' in name else 95) and x['relative_speed'] < 1.2 and x['off_path_deg'] <= 17, x)
        for name, x in js('wiggle.js').items():
            check('calm and centered: ' + name, int(x['in_frame'][:-1]) >= 90 and abs(x['off_center_deg']) < 6 and x['body_turn_deg_per_s'] < 30 and x['her_feet_m_per_s'] > .5, x)

        print('Recorder')
        R = g.evaluate("""()=>{ const c=__t.rig(); let z=0; const go=n=>{for(let i=0;i<n;i++){__t.sense(0,0);__t.tick(1/30);}};
          c.position.set(0,1.45,0); c.rotation.set(-.5,0,0); go(90); __t.startRec();
          for(let i=0;i<37*30+5&&!__t.recFile();i++){ const t=i/30; c.position.z=t>17&&t<30?-1.7*(1-Math.cos((t-17)/13*2*Math.PI)):0; go(1); }
          return __t.recFile()?.text(); }""")
        G = json.loads(R)['grade'] if R else {}
        check('a perfect walk is graded as perfect', G.get('still_cm') == 0 and G.get('return_error_cm') == 0 and abs(G.get('walked_m', 0) - 3.4) < .1, G)
        check('recording holds no map location', R and '40.7' not in R and 'lat' not in json.loads(R))
        G = g.evaluate('r=>__t.grade(r)', make_recording(.012))
        check('1.2 cm/s of drift is reported', 28 < G['return_error_cm'] < 45, f"{G['return_error_cm']} cm")

        print('Simulator')
        g = page(); g.click('#go'); g.wait_for_timeout(4500); g.evaluate("document.getElementById('sim').open=false")
        def settle(ms=15000):
            g.wait_for_timeout(700)
            try: g.wait_for_function("__t.state()==='sit'", timeout=ms); g.wait_for_timeout(1500); return True
            except Exception: return False
        settle()
        spot = "()=>{const r=__t.D.root,v=r.position.clone();v.y+=.2;v.project(__t.cam());return [(v.x*.5+.5)*innerWidth,(-v.y*.5+.5)*innerHeight]}"
        x, y = g.evaluate(spot); g.mouse.click(x, y + 14)
        check('tapping her makes fire', g.evaluate('__t.D.fire') > 0)
        a = g.evaluate('__t.anchorAt()'); g.mouse.click(x + 95, y + 130); c2 = g.evaluate('__t.anchorAt()')
        check('tapping the ground moves her there', math.dist(a, c2) > .2)
        settle(); size = g.evaluate("()=>{const w=__t.D.head.getWorldPosition(__t.D.root.position.clone());return w.y}")
        check('sits about as tall as a medium dog', .3 < size < .5, f'head center {size:.2f} m up')
        q = g.evaluate('__t.D.shape()'); ys = [p[1] for p in q['line']]
        humps = [i for i in range(12, len(ys) - 8) if ys[i] > .25 and ys[i] == max(ys[i - 4:i + 5])]
        check('rests with two humps, belly down between them', len(humps) == 2 and min(ys[humps[0]:humps[1]]) < .2, f'{len(humps)} humps')
        check('all four feet are flat on the ground', all(abs(f['at'][1] - .03) < .02 for f in q['feet']), [round(f['at'][1], 3) for f in q['feet']])
        pairs = [[f['at'] for f in q['feet'] if f['front'] == w] for w in (True, False)]
        def straddles(a, b):   # her body line passes between the two feet
            m = [(a[0] + b[0]) / 2, (a[2] + b[2]) / 2]; return math.dist(a, b) > .2 and min(math.dist(m, (p[0], p[2])) for p in q['line']) < .16
        check('each pair of feet has her body between them', all(straddles(*x) for x in pairs))
        face = '()=>-Math.cos(__t.D.root.rotation.y)'     # 1 = same way you're walking, -1 = looking back at you
        g.evaluate('__t.noFly()')
        # Watch every frame: state, which way she's going, where you're looking, whether her head faces you, how far her tail trails
        g.evaluate('''()=>{ window.__w=[]; const V=__t.cam().position.clone().constructor, go=()=>{ const D=__t.D, e=D.head.matrixWorld.elements, p=D.head.getWorldPosition(new V()), c=__t.cam().position,
            L=Math.hypot(e[8],e[10]), M=Math.hypot(c.x-p.x,c.z-p.z);
          __w.push([performance.now()/1000,__t.state?__t.state():'?',180-D.root.rotation.y*180/Math.PI,__t.st().camHeading,(e[8]*(c.x-p.x)+e[10]*(c.z-p.z))/L/M,D.tailLag?D.tailLag():0]); requestAnimationFrame(go); }; go(); }''')
        wrap = lambda d: (d + 540) % 360 - 180
        g.evaluate('''()=>{ window.__go=null; const t0=__t.time(); let seen=false; const f=()=>{ if(__t.st().camHeading==null) return; seen=seen||__t.state()!=='sit';
            if(!seen) window.__t0=__t.time(); if(seen&&__t.D.walking()>.9&&-Math.cos(__t.D.root.rotation.y)>.8){ __go=__t.time()-__t0; return; } requestAnimationFrame(f); }; f(); }''')
        g.keyboard.down('w'); g.wait_for_timeout(3500); f = g.evaluate(face); s = g.evaluate('__go')
        check('springs from sitting into walking', s is not None and s < .7, f'{s:.2f} s' if s else 'never')
        check('leads the way even with no target set', f > .8, f'{f:.2f}')
        g.evaluate('__w.length=0'); g.keyboard.down('ArrowRight'); g.wait_for_timeout(1300); g.keyboard.up('ArrowRight'); g.wait_for_timeout(4000)
        W = g.evaluate('__w'); turned = wrap(W[-1][3] - W[0][3]); heading = [wrap(w[2] - W[0][3]) for w in W]
        speed = max(abs(wrap(b[2] - a[2])) / (b[0] - a[0]) for a, b in zip(W, W[8:]) if b[0] > a[0])
        check('you turn while walking: she comes round smoothly', turned > 40 and speed < 150 and max(heading) < turned + 35 and min(heading) > -15, f'you {turned:.0f} deg, she peaked at {max(heading):.0f} deg and {speed:.0f} deg/s')
        check('and ends up in front, going your way', abs(heading[-1] - turned) < 15, f'{heading[-1] - turned:.0f} deg off')
        g.evaluate('__w.length=0'); g.keyboard.up('w'); settle(); W = g.evaluate('__w')
        order = [w[1] for i, w in enumerate(W) if i == 0 or w[1] != W[i - 1][1]]
        check('stopping goes: lead, look back, turn around, come closer, sit', order[-5:] in (['lead', 'lookBack', 'turnAround', 'relocate', 'sit'], ['checkIn', 'lookBack', 'turnAround', 'relocate', 'sit']), order)
        span = lambda n: [w for w in W if w[1] == n]
        L, U = span('lookBack'), span('turnAround')
        if L and U:
            check('looks back for a second or two', 1 < L[-1][0] - L[0][0] < 3.5, f'{L[-1][0] - L[0][0]:.1f} s')
            check('looking back: body stays put, only the head comes round', abs(wrap(L[-1][2] - L[0][2])) < 8 and L[-1][4] > .8, f'body moved {abs(wrap(L[-1][2] - L[0][2])):.0f} deg, eyes on you {L[-1][4]:.2f}')
            check('turning: eyes stay on you while her body follows', min(u[4] for u in U) > .5 and max(abs(u[5]) for u in U) > 45, f'tail trails by up to {max(abs(u[5]) for u in U):.0f} deg')
        f = g.evaluate(face.replace('-Math.cos(__t.D.root.rotation.y)', "Math.cos(__t.D.root.rotation.y+__t.st().camHeading*Math.PI/180)")); check('ends up sitting and facing you', f > .8, f'{f:.2f}')
        g.click('text=Hide treasure'); g.wait_for_timeout(300); d0 = g.inner_text('#dist')
        g.keyboard.down('w'); g.wait_for_timeout(3000); g.keyboard.up('w')
        num = lambda s: float(re.search(r'[\d.]+', s)[0])
        check('walking brings the target closer', num(g.inner_text('#dist')) < num(d0), f"{d0} to {g.inner_text('#dist')}")
        g.evaluate("document.getElementById('simJump').click()"); g.keyboard.down('w'); g.wait_for_function("__t.state()=='toDoor'||__t.state()=='atDoor'", timeout=30000); check('no dance while you are still walking', g.evaluate('__t.D.dance') <= 0); g.keyboard.up('w')
        try: g.wait_for_selector('#dock >> text=Again', timeout=20000); check('arriving sets off the finale', g.evaluate('__t.D.dance') > 0)
        except Exception: check('arriving sets off the finale', False, g.inner_text('#dist'))
        g.click('#dock >> text=Again'); check('can start over', g.inner_text('#dist') == 'Pick a spot')

        print('Tour (two stops, one corner)')
        M = 1 / 111195
        tour = HTML.replace('const STOPS = [', "const STOPS = [{name:'One',lat:%f,lng:-74,via:[[%f,-74]],arrive:'Stop one!'},{name:'Two',lat:%f,lng:-74}," % (40.7 + 200 * M, 40.7 + 100 * M, 40.7 + 400 * M), 1)
        g = page(html=tour); g.click('#go'); g.wait_for_timeout(1500)
        put = lambda m: (g.evaluate("m=>{const r=__t;r.at(40.7+m/111195,-74)}", m), g.wait_for_timeout(2600))
        check('starts by heading to the corner', 'Corner' in g.inner_text('#sub'), g.inner_text('#sub'))
        put(100); check('after the corner, heads to the stop', g.inner_text('#sub') == 'One', g.inner_text('#sub'))
        put(200)
        try: g.wait_for_function('__t.st().arrived', timeout=20000)
        except Exception: pass
        check('arrives at stop one', g.evaluate('__t.st().arrived'), g.evaluate('__t.state()'))
        try: g.wait_for_function("__t.state()==='sleep'", timeout=40000)
        except Exception: pass
        a = g.evaluate('__t.anchorAt()'); g.keyboard.down('ArrowRight'); g.wait_for_timeout(900); g.keyboard.up('ArrowRight'); g.wait_for_timeout(2500)
        check('waits asleep by the door while you wander', g.evaluate('__t.state()') == 'sleep' and math.dist(a, g.evaluate('__t.anchorAt()')) < .01, g.evaluate('__t.state()'))
        g.click('text=Next stop'); g.wait_for_timeout(1500); check('wakes up for the next stop', g.evaluate('__t.state()') != 'sleep', g.evaluate('__t.state()'))
        check('moves on to stop two', g.inner_text('#sub').endswith('Two'), g.inner_text('#sub'))
        put(400)
        try: g.wait_for_function('__t.st().arrived', timeout=20000)
        except Exception: pass
        check('the last stop gets the big corkscrew', g.evaluate('__t.D.kind') == 'corkscrew', g.evaluate('__t.D.kind')); g.click('text=Finish'); g.wait_for_timeout(300); check('finishes the tour', 'whole tour' in g.inner_text('#bubble'))

        print('Map and walking routes')
        g = page(); g.click('#go'); settle_on = lambda: g.wait_for_function("__t.state()==='sit'"); settle_on()
        g.click('text=Choose on a map'); g.wait_for_selector('.leaflet-tile-loaded', state='attached'); g.mouse.click(260, 300)
        g.wait_for_function("document.getElementById('mapInfo').textContent.includes('min')"); info = g.inner_text('#mapInfo')
        check('tapping the map finds a walking route', 'about' in info and 'ft' in info, info)
        g.fill('#mapQ', 'donuts'); g.press('#mapQ', 'Enter'); g.wait_for_function("document.getElementById('mapInfo').textContent.includes('Donuts ·')&&document.getElementById('mapInfo').textContent.includes('min')")
        check('searching finds a place by name', True, g.inner_text('#mapInfo')); g.click('#mapGo'); g.wait_for_timeout(600)
        check('she takes the route from the map', g.evaluate("!!__t.st().stops[0].route") and g.is_hidden('#mapBox') and 'Right in' in g.inner_text('#sub'), g.inner_text('#sub'))
        K = 1 / 111195; o = g.evaluate("__t.st().stops[0].route.pts[0]"); E = K / math.cos(math.radians(o['lat']))
        go = lambda n, e: (g.evaluate('p=>__t.at(p[0],p[1])', [o['lat'] + n * K, o['lng'] + e * E]), g.wait_for_timeout(1500), g.evaluate('__t.guide().brg'))[2]
        a, off = go(40, 0), go(60, 12)
        check('follows the street, even with GPS 12 m off', abs(a) < 8 and abs(off) < 12, f'heads {a:.0f} and {off:.0f} deg (street runs at 0)')
        go(90, 0); go(112, 0); said = g.inner_text('#bubble'); c = go(120, 30)
        check('announces the turn, then follows the next street', 'right' in said.lower() and abs(c - 90) < 8, f'"{said}" then {c:.0f} deg')
        n = len(g.asked); go(0, 60); [g.wait_for_timeout(1000) for _ in range(20) if len(g.asked) == n]
        check('finds a new route if you leave this one', len(g.asked) > n)
        for works in (True, False):
            g = page(); g.click('#go'); settle_on(); g.click('text=Choose on a map'); g.wait_for_selector('.leaflet-tile-loaded', state='attached'); g.mouse.click(260, 300)
            g.wait_for_function("document.getElementById('mapInfo').textContent.includes('min')"); g.click('#mapGo'); g.wait_for_timeout(1200)
            o = g.evaluate("__t.st().stops[0].route.pts[0]"); g.east = 0
            want = 'Your way works' if works else 'need to turn around'; heard = False
            for n in range(0, -400, -8):          # keep walking south until she makes up her mind
                if works: g.east = o['lat'] + (n - 40) * K      # the useful street is always a bit further on
                g.evaluate('p=>__t.at(p[0],p[1])', [o['lat'] + n * K, o['lng']]); g.wait_for_timeout(1100)
                if want in g.inner_text('#bubble'): heard = True; break
            g.wait_for_function('__t.guide().brg!=null'); b_ = g.evaluate('__t.guide().brg')
            check('you take another street that works: she goes with it' if works else "you take a way that doesn't work: she says turn around", heard and (abs(b_) > 60 if works else abs(b_) < 30), f"\"{g.inner_text('#bubble')}\" and points to {b_:.0f} deg (you walked to 180)")
        g = page(roads=False); g.click('#go'); settle_on(); g.click('text=Choose on a map'); g.wait_for_selector('.leaflet-tile-loaded', state='attached'); g.mouse.click(260, 300)
        g.wait_for_function("document.getElementById('mapInfo').textContent.includes('straight')"); g.click('#mapGo'); g.wait_for_timeout(500)
        check('no directions available: points straight there', g.evaluate('__t.guide().brg') is not None)

        print('Replay')
        f = CACHE / 'made-up.txt'; f.write_text(json.dumps(make_recording()))
        g = page(); g.click('#go'); g.wait_for_timeout(1500); g.set_input_files('#repFile', str(f)); g.wait_for_timeout(1500)
        check('a recording plays back', num(g.input_value('#repSeek')) > 0 and 'Walked: 3.4' in g.inner_text('#repText'))
        for rec in sorted((ROOT / 'test' / 'recordings').glob('*.txt')):
            G = g.evaluate('r=>__t.grade(r)', json.loads(rec.read_text())); print('  info  phone recording', rec.name, G)

        print('Starting up on a phone')
        phone = {'user_agent': p.devices['Pixel 7']['user_agent'], 'is_mobile': True, 'has_touch': True}
        g = page('real', perms=('geolocation', 'camera')); g.click('#go'); g.wait_for_timeout(1500)
        check('says so if motion is refused', 'Motion access' in g.inner_text('#err'), g.inner_text('#err')[:60])
        g = page('real', **phone); g.click('#go'); g.wait_for_selector('#hud:not([hidden])', timeout=60000)
        check('falls back to hovering if the engine can\'t start', g.evaluate('__t.st().mode') == 'hover')
        g = page('real', init=PHONE, **phone)
        g.click('#go'); g.wait_for_selector('#hud:not([hidden])', timeout=60000); st = None
        for _ in range(30):
            st = g.evaluate('[__t.st().mode, !!__t.anchorAt()]')
            if st[1]: break
            g.wait_for_timeout(1000)
        check('ground tracking engine starts and she appears', st == ['slam', True], st)

        # Chrome on Android has its own AR. Emulate it, walk, and stop.
        g = page(); g.click('#go'); g.wait_for_timeout(1500)
        L = json.loads(g.evaluate("()=>{ window.__logSim=1; __t.rig(); __t.street(200); for(let i=0;i<1800;i++){ __t.cam().position.set(0,1.45,-Math.max(0,i-200)*1.3/60); __t.sense(0,Math.max(0,i-200)*1.3/60); __t.tick(1/60); } window.__logSim=0; return __t.packLog(); }"))
        check('walk log keeps the whole walk', 250 < len(L['rows']) < 320 and len(L['rows'][0]) == len(L['cols'].split(',')) and L['kind'] == 'walk', f"{len(L['rows'])} rows, {len(json.dumps(L['rows'])) // 1024} KB for 30 s")
        for c in b.contexts: c.close()            # the pages above are still drawing, and slow this one to a crawl
        g = page('real', init=(CACHE / 'iwer@2.10.0/package/build/iwer.min.js').read_text() + ARCORE, **phone)
        g.wait_for_timeout(1000); g.click('#go'); g.wait_for_function("__t.engine()==='arcore'&&__t.state()==='sit'", timeout=60000)
        a = g.evaluate('__t.anchorAt()'); check("uses the phone's own AR, and sits 10 feet away", 2.8 < math.dist(a, (0, 0)) < 3.4, f'{math.dist(a, (0, 0)):.2f} m')
        g.evaluate('__walk(true)'); g.wait_for_timeout(8000); r = g.evaluate('[__t.state(),__t.D.root.position.z,__t.cam().position.z,__t.jumps()]')
        check('leads in real meters, with no jumps', r[0] in ('lead', 'checkIn', 'glide') and 4 < r[2] - r[1] < 5.3 and r[3] == 0, f'{r[2] - r[1]:.1f} m ahead, {r[3]} jumps')
        g.evaluate('__walk(false)')
        try: g.wait_for_function("__t.state()==='sit'", timeout=40000); ok = True
        except Exception: ok = False
        check('and sits when you stop', ok, g.evaluate('__t.state()'))

        # Phones draw more frames than they get positions for. Time must not go missing in between.
        rate = g.evaluate('''async()=>{ const P=XRFrame.prototype, was=P.getViewerPose, seen=new WeakMap(); let n=0; P.getViewerPose=function(s){ if(!seen.has(this)) seen.set(this,n++%3===0); return seen.get(this)?was.call(this,s):null; };
            await new Promise(r=>setTimeout(r,500)); const a=__t.time(), b=performance.now(); await new Promise(r=>setTimeout(r,5000)); const q=(__t.time()-a)*1000/(performance.now()-b); P.getViewerPose=was; return [Math.round(q*100),n]; }''')
        check('keeps real time when the phone skips positions', rate[0] >= 90 and rate[1] > 10, f'her clock runs at {rate[0]}% ({rate[1]} frames)')

        check('no errors on any page', not errors, '; '.join(errors[:3]))
        b.close()
    bad = results.count(False)
    print(f'\n{len(results) - bad} of {len(results)} passed'); return 1 if bad else 0

if __name__ == '__main__':
    t = time.time(); code = main(); print(f'{time.time() - t:.0f} seconds'); sys.exit(code)
