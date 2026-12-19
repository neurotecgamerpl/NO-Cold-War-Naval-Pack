"""USS Bunker Hill CG-52. Build a TC01 mesh in the game's Y-up convention."""
from argparse import ArgumentParser
from ticonderoga import Model, marks
from tico_draw import Draw
from tico_hull import split_hull, deck
from tico_turret_art import large, small
import tico_deck, tico_towers, tico_spars, tico_fittings
import bunker_detail, bunker_hull as shell, bunker_paint


def covers(g, bank):
    """Two low deck islands. Each of the 61 animated covers has its own origin."""
    z = [shell.FORE,shell.AFT][bank]
    name = f'VLS bank {bank}'
    width,length = shell.RAW_WIDTH,shell.RAW_LENGTH[bank]
    floor = deck(z-length*.5)-.08
    roof = deck(z+length*.5)+(.165 if bank==0 else .229)
    h = roof+.108
    g.group(name,(0,h,z))
    g.block((0,(floor+roof)/2,z),(width,roof-floor,length),'haze',.26,'steel',taper=.042)
    g.block((0,roof+.023,z),(width-.11,.058,length-.11),'light',.214,'rail')
    for s in (-1,1):
        g.box((s*3.345,roof+.089,z),(.125,.09,8.48),'light')
        g.box((0,roof+.089,z+s*4.324),(6.39,.085,.116),'light')
        for q in (-1,1):
            g.beam((3.34*s,roof+.109,z+4.182*q),(3.14*s,roof+.109,z+4.32*q),.119,.081,'light')
            g.box((3.353*s,roof+.145,z+4.11*q),(.103,.024,.193),'yellow')
        for k in range(-3,4):
            g.box((s*3.462,roof-.045,z+1.12*k),(.108,.151,.117),'steel')
    g.box((0,roof+.091,z),(.095,.084,8.62),'light')
    for row in range(4):
        for s in (-1,1):
            xx=s*1.653
            zz=z+(row-1.5)*2.12
            g.block((xx,roof+.069,zz),(3.143,.047,2.057),'haze',.081,'steel')
            g.box((xx,roof+.099,zz),(2.974,.025,.165),'charcoal')
            for j in range(15):
                g.box((xx+(j-7)*.192,roof+.123,zz),(.047,.036,.167),'light')
    # One low asymmetric service cover displaces three grid squares per island.
    n=0
    for row in range(8):
        zz=z+(row//2-1.5)*2.12+(-.551 if row%2==0 else .551)
        for col in range(8):
            s = 1 if col>=4 else -1
            x = s*1.653+(col%4-1.5)*.732
            g.group(name)
            if (bank==0 and row==0 and col<3) or (bank==1 and row==7 and col>=5):
                if col in (1,6):
                    g.block((x,h+.021,zz),(2.15,.095,.883),'rail',.082,'haze')
                    g.box((x,h+.084,zz),(1.975,.066,.551),'steel')
                    for t in (-1,1):
                        g.box((x,h+.127,zz+.224*t),(2.01,.085,.087),'light')
                        g.box((x+.872*t,h+.128,zz),(.115,.087,.388),'yellow')
                    for k in range(-3,4):
                        g.box((x+.204*k,h+.132,zz),(.053,.081,.394),'rail')
                continue
            g.box((x,h-.006,zz),(.703,.026,.87),'black')
            g.box((x,h+.004,zz),(.575,.017,.737),'#0c1114')
            # Local centre is +0.40 on Z. A negative local-X turn raises the lid.
            g.group(f'VLS lid {bank*61+n}',(x,h+.063,zz-.4))
            g.block((x,h+.058,zz),(.661,.092,.806),'rail',.054,'light',taper=.026)
            g.box((x,h+.118,zz),(.532,.031,.684),'haze')
            g.box((x,h+.14,zz+.24),(.161,.034,.048),'light')
            for t in (-1,1):
                g.rod((x+.207*t-.062,h+.063,zz-.4),(x+.207*t+.062,h+.063,zz-.4),.058,'steel',6)
            n+=1
    assert n==61


def build():
    g, ship = Draw(), Model()
    split_hull(ship.add,shell.hull())
    marks(lambda name,*args:ship.add(name.replace(' 47',' 52'),*args))
    for module in (tico_deck,tico_towers,tico_spars,tico_fittings,bunker_detail):
        module.build(g)
    shell.refit(g)
    large(g,0,1,54.18,10.66975,calibers=62)
    large(g,1,-1,-72.425,6.895525,calibers=62)
    small(g,2,-1)
    small(g,3,1)
    covers(g,0)
    covers(g,1)
    g.flush(ship.add)
    bunker_paint.build(g.palette)
    ship.write("bunker",prefix="bunker")


if __name__ == '__main__':
    p=ArgumentParser(description=__doc__)
    p.add_argument('--reference',help='Optional Bunker_Hill.obj to check the baked deck landmarks')
    args=p.parse_args()
    if args.reference:
        shell.verify_reference(args.reference)
    build()
