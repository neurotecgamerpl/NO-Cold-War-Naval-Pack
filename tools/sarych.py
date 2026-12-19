"""Generate the complete Sarych TC01 artwork using CWNP's authoring tools."""
from tico_draw import Draw
from ticonderoga import Model
from tico_textures import palette_map
import sarych_hood
import sarych_hull
import sarych_deck
import sarych_props
import sarych_towers


def build():
    g=Draw()
    ship=Model()
    sarych_hull.split_hull(ship.add)
    for module in (sarych_deck,sarych_towers,sarych_props):
        module.build(g)
    g.flush(ship.add)
    paint=sarych_hood.stencil(ship,g.palette)
    palette_map(g.palette,7,'sarych',paint)
    ship.write('sarych','sarych')
    print(sum(len(b) for _,d in ship.items.values() for k,v in d.items()
              if k!=101 for b in v),'visible triangles')


if __name__=='__main__':
    sarych_hull.textures()
    build()
