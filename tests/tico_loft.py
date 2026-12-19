"""Validate the continuous shell before the damage compartment split."""
from collections import Counter
import sys
from pathlib import Path
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'tools'))
import tico_hull as hull

shell=hull._loft()
edges=Counter()
for part in shell.values():
    for tri in part[:,:,:3].round(6):
        for i in range(3):
            edges[tuple(sorted((tuple(tri[i-1]),tuple(tri[i]))))]+=1
assert set(edges.values())=={2}
assert shell[4][:,:,4].min()>0, 'Walking surface must face up'
for z,y in ((-72.42,4.44),(-62.223,7.12),(3.638,7.12),(43.27,7.5),(54.18,8.22)):
    assert abs(hull.deck(z)-y)<1e-5
assert max(hull.width(z) for z in range(-85,86))==8.382
print('Closed hull loft, %d shared edges. All deck reference heights pass.'%len(edges))
