"""Rebuild the two TC01 assets for Prj. 1144 from procedural art only."""
import granit
import orlan_hull
import orlan_towers
import orlan_deck
import orlan_mounts
import orlan_cells
import orlan_bow
from tico_draw import Draw
from ticonderoga import Model
from tico_textures import palette_map


def build():
    g = Draw()
    ship = Model()
    orlan_hull.split_hull(ship.add)
    for module in (orlan_deck, orlan_towers, orlan_mounts, orlan_cells, orlan_bow):
        module.build(g)
    g.flush(ship.add)
    palette_map(g.palette, 7, 'orlan')
    ship.write('orlan', 'orlan')


if __name__ == '__main__':
    orlan_hull.textures()
    build()
    granit.build()
