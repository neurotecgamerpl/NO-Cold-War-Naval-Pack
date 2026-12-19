"""Append a single optional presentation clip to an export956 GLB with CWSP art.

    python tools/animate956.py review/Prj_956_Sarych.glb animated/Prj_956_Sarych.glb

The source and its local rest transforms stay unchanged. Play once from the
beginning in a glTF viewer. Loop and auto-play are controlled by the viewer.
Only Python 3 and NumPy are required.
"""
import argparse
import json
from pathlib import Path
import struct
import numpy as np


NAME = 'Sarych | 9M38 reload'
DURATION = 12.0
RATE = 240


def read(path):
    with path.open('rb') as f:
        header = struct.unpack('<4sII', f.read(12))
        if header != (b'glTF', 2, path.stat().st_size):
            raise ValueError('Expected a GLB 2.0 file')
        def chunk(kind):
            length, tag = struct.unpack('<I4s', f.read(8))
            data = f.read(length)
            assert tag == kind and len(data) == length and length % 4 == 0
            return data
        doc = json.loads(chunk(b'JSON'))
        binary = bytearray(chunk(b'BIN\0'))
        assert not f.read(1) and len(doc['buffers']) == 1
        assert len(binary) - doc['buffers'][0]['byteLength'] in range(4)
    return doc, binary


def write(path, doc, binary):
    doc['buffers'][0]['byteLength'] = len(binary)
    data = json.dumps(doc, separators=(',', ':'), allow_nan=False).encode()
    data += b' '*(-len(data) % 4)
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open('wb') as f:
        f.write(struct.pack('<4sIII4s', b'glTF', 2, 28+len(data)+len(binary),
                            len(data), b'JSON'))
        f.write(data)
        f.write(struct.pack('<I4s', len(binary), b'BIN\0'))
        f.write(binary)


def append(doc, binary):
    nodes = doc['nodes']
    by_name = {v['name']:i for i,v in enumerate(nodes)}
    if doc.get('animations'):
        raise ValueError('Use the unanimated export from tools/export956.py')
    clip = {'name': NAME, 'channels': [], 'samplers': [],
            'extras': {'loop': False, 'autoplay': False}}
    doc['animations'] = [clip]

    def array(values):
        a = np.asarray(values, dtype='<f4')
        assert np.isfinite(a).all() and len(binary) % 4 == 0
        view = {'buffer':0, 'byteOffset':len(binary), 'byteLength':a.nbytes}
        types = {1:'SCALAR', 3:'VEC3', 4:'VEC4'}
        acc = {'bufferView':len(doc['bufferViews']), 'componentType':5126,
               'count':len(a), 'type':types[1 if a.ndim==1 else a.shape[1]]}
        if a.ndim == 1:
            assert np.all(np.diff(a)>0)
            acc.update(min=[float(a[0])], max=[float(a[-1])])
        doc['bufferViews'].append(view)
        doc['accessors'].append(acc)
        binary.extend(a.tobytes())
        return len(doc['accessors'])-1

    def track(name, path, times, points, interpolation):
        values = points
        clip['channels'].append({'sampler':len(clip['samplers']),
            'target':{'node':by_name[name], 'path':path}})
        clip['samplers'].append({'input':times, 'output':array(values),
                                 'interpolation':interpolation})

    def position(name):
        node = nodes[by_name[name]]
        assert 'matrix' not in node
        return np.array(node['translation'], dtype=float)

    # SarychVisuals.cs / SarychReload.Sample, starting at the exported rest
    # orientation. Yaw therefore remains constant. Rotation keys use SLERP.
    up = np.linspace(0, 2.4, round(RATE*2.4)+1)
    down = np.linspace(9.7, 11.35, round(RATE*1.65)+1)
    angle_times = array(np.r_[up, down, DURATION])
    step = lambda x: x*x*(3-2*x)
    half = np.pi/4 * np.r_[step(up/2.4), 1-step((down-9.7)/1.65), 0.]
    # Sample the original SmoothStep curves densely to avoid automatic cubic
    # tangent changes when importing into Blender 4.3. All knots land on keys.
    def span(a,b):
        return np.linspace(a,b,round((b-a)*RATE)+1)
    opening,closing,rising = span(2.55,3.45),span(8.75,9.6),span(3.6,8.6)
    door_times = array(np.r_[0,opening,closing,DURATION])
    travel = np.r_[0,step((opening-2.55)/.90),1-step((closing-8.75)/.85),0]
    slide_times = array(np.r_[0,rising,DURATION])
    lift = np.r_[0,step((rising-3.6)/5),1]
    visible_times = array([0,3.6,DURATION])
    for i, sign in enumerate((1,-1)):
        arm = f'Uragan arm {i}'
        display = f'9M38 display {i}'
        mount = nodes[by_name[f'Uragan mount {i}']]
        assert by_name[arm] in mount['children']
        assert by_name[display] in nodes[by_name[arm]]['children']
        assert np.allclose(position(arm), (0,3.12,0), atol=1e-5)
        assert np.allclose(position(display), (0,-.77,-.35*sign), atol=1e-5)
        assert 'rotation' not in nodes[by_name[arm]]
        # Unity +Z becomes glTF -Z. The aft artwork already faces astern.
        zero = np.zeros_like(half)
        quats = np.column_stack((sign*np.sin(half),zero,zero,np.cos(half)))
        track(arm,'rotation',angle_times,quats,'LINEAR')
        for side in range(2):
            door = f'Uragan door {i} {side}'
            assert by_name[door] in mount['children']
            closed = position(door)
            frames = closed + travel[:,None]*((2*side-1)*.51,0,0)
            track(door,'translation',door_times,frames,'LINEAR')
        seat = position(display)
        moved = seat + (1.-lift[:,None])*(0,0,sign*6.)
        track(display,'translation',slide_times,moved,'LINEAR')
        # STEP changes visibility without an interpolated size change.
        track(display,'scale',visible_times,[(0,0,0),(1,1,1),(1,1,1)],'STEP')


def check(source, output):
    old, raw = read(source)
    doc, binary = read(output)
    assert binary[:len(raw)] == raw
    for key in old:
        if key in ('accessors','bufferViews'):
            assert doc[key][:len(old[key])] == old[key]
        elif key not in ('buffers','animations'):
            assert doc[key] == old[key]
    clip, = doc['animations']
    assert len(clip['channels']) == len(clip['samplers']) == 10
    t = np.linspace(0., DURATION, 12001)
    def ease(a,b):
        x = np.clip((t-a)/(b-a),0.,1.)
        return 3*x**2-2*x**3
    def values(index):
        a = doc['accessors'][index]
        view = doc['bufferViews'][a['bufferView']]
        n = {'SCALAR':1,'VEC3':3,'VEC4':4}[a['type']]
        assert view['byteLength'] == a['count']*n*4 and a['componentType']==5126
        return np.frombuffer(binary,'<f4',a['count']*n,view['byteOffset']).reshape(-1,n).astype(float)

    tracks = {}
    for c in clip['channels']:
        node = doc['nodes'][c['target']['node']]
        s = clip['samplers'][c['sampler']]
        times = values(s['input'])[:,0]
        v = values(s['output'])
        assert times[0]==0. and times[-1]==DURATION and np.all(np.diff(times)>0)
        j = np.clip(np.searchsorted(times,t,side='right')-1,0,len(times)-2)
        u = ((t-times[j])/(times[j+1]-times[j]))[:,None]
        if s['interpolation']=='STEP':
            sample = v[j]
        elif c['target']['path']=='translation':
            sample = (1-u)*v[j]+u*v[j+1]
        else:
            # All rotations are about local X. SLERP equals interpolation
            # of the unwrapped angle on this single, continuous arc.
            assert np.allclose(np.linalg.norm(v,axis=1),1.,atol=1e-6)
            assert np.all(v[:,1:3]==0) and np.all(v[:,3]>0)
            sample = np.interp(t,times,2*np.arctan2(v[:,0],v[:,3]))
        tracks[node['name'],c['target']['path']] = sample
    expected = (ease(0,2.4)-ease(9.7,11.35))*np.pi/2
    opening = .51*(ease(2.55,3.45)-ease(8.75,9.6))
    rise = .35-6*(1-ease(3.6,8.6))
    for i,sign in enumerate((1,-1)):
        arm = tracks[f'Uragan arm {i}','rotation']
        where = tracks[f'9M38 display {i}','translation']
        visible = tracks[f'9M38 display {i}','scale']
        assert np.max(abs(arm-sign*expected)) < .00004
        assert np.all(visible == (t[:,None]>=3.6))
        assert np.max(abs(where[:,2]+sign*rise)) < .00001
        assert np.allclose(where[:,:2], (0,-.77), atol=.00001)
        for side in range(2):
            door = tracks[f'Uragan door {i} {side}','translation']
            assert np.max(abs(door[:,0]-(2*side-1)*(.251+opening))) < .000015
            assert np.allclose(door[:,1:],(.384,-sign*.77),atol=.00001)
        # Compare the evaluated child transforms in deck coordinates. Both
        # centre lines must be vertical above their own opening during travel.
        vertical = (t>=3.6)&(t<=8.6)
        height = 3.12 + np.cos(arm)*where[:,1] - np.sin(arm)*where[:,2]
        length = np.sin(arm)*where[:,1] + np.cos(arm)*where[:,2]
        assert np.max(abs(height[vertical]-3.12-rise[vertical]))<.00001
        assert np.max(abs(length[vertical]+sign*.77))<.00001
        assert abs(height[-1]-2.35)<.00001 and abs(length[-1]+sign*.35)<.00001
    print(f'{NAME}: 10 tracks, {DURATION:g} s. Rest data unchanged. '
          f'Both displays checked at {len(t)} times each.')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('source',type=Path)
    parser.add_argument('output',type=Path)
    args = parser.parse_args()
    if args.source.resolve()==args.output.resolve():
        parser.error('Choose an output path distinct from the original')
    doc, binary = read(args.source)
    append(doc,binary)
    write(args.output,doc,binary)
    check(args.source,args.output)


if __name__ == '__main__':
    main()
