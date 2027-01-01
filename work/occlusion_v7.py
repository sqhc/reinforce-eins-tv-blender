"""Visibility bounds for hypothetical opaque strips. No geometry or datablock creation."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from engine_v7 import visible, lining
from upgrade_v62 import obj, expressions, tree, Vector
from mouth_v7 import record
from verify_v7 import preflight, read

# Half width, upper and lower exposure, tongue half width, rise from floor. Millimetres.
CONFIG = {'small':(7,1,.5,5,1.5), 'medium':(8.5,2,1,7,3), 'large':(10,3,1.5,8,4.5),
          'raised':(8.5,2,1,7,7)}


def estimate(angle, head, mouth, interior):
    cases = {k:dict(upper=0,lower=0,tongue=0,tongue_only=0,teeth_union=0,blocked=0) for k in CONFIG}
    rays = list(visible(head,mouth,interior,angle))
    for _,_,hit,d in rays:
        flags = {k:set() for k in CONFIG}
        # Probe along the sightline, only in front of the real wall hit.
        # The upward/downward first faces must both belong to the pocket.
        for n in range(45):
            y = -64 + n*.25
            t = (hit.y*1000-y)/d.y
            if t <= 0:
                break
            x = hit.x*1000 - t*d.x
            depth = y+66.5-2.7*(x/11.5)**2
            teeth = 2.5 <= depth <= 4
            tongue = 5 <= depth <= 12
            if not teeth and not tongue:
                continue
            p = Vector((x*.001,y*.001,hit.z))
            distances = []
            for sign in (1,-1):
                _,_,idx,r = head.ray_cast(p,Vector((0,0,sign)))
                if idx is None or not interior[idx]:
                    break
                distances.append(1000*r)
            if len(distances) != 2:
                continue
            roof, floor = distances
            for k,(w,u,l,a,b) in CONFIG.items():
                if teeth and abs(x) <= w:
                    if roof <= u:
                        flags[k].add('upper')
                    if floor <= l:
                        flags[k].add('lower')
                if tongue and floor <= b*(1-(x/a)**2-((depth-8.5)/3.5)**2):
                    flags[k].add('tongue')
        for k,mask in flags.items():
            stats = cases[k]
            stats['upper'] += 'upper' in mask
            stats['lower'] += 'lower' in mask
            stats['tongue'] += 'tongue' in mask
            stats['tongue_only'] += mask == {'tongue'}
            stats['teeth_union'] += bool(mask & {'upper','lower'})
            stats['blocked'] += bool(mask)
    for stats in cases.values():
        stats['remaining'] = len(rays)-stats['blocked']
        stats['percent'] = round(100*stats['blocked']/len(rays),2)
        assert stats['blocked'] == stats['teeth_union']+stats['tongue_only']
    return dict(visible=len(rays),**cases)


if __name__ == '__main__':
    preflight()
    expressions.select(5,1)
    data = {str(a):estimate(a,tree('Head'),tree('Mouth'),lining(obj('Head'))) for a in (-30,0,30)}
    ref = read('scene')['mouth']['Open']
    assert data['0']['visible'] == ref['visible_interior_rays']
    assert [data[a]['visible'] for a in ('-30','30')] == ref['oblique_rays']
    record('occlusion',dict(parameters_mm=CONFIG,angles=data))
