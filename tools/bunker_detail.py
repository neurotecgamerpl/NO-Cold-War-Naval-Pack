"""CG-52 bridge trim and hangar wall, in the coordinates of the shared loft.

The two overlapping shutters, shifted centre seam and lights on the right
follow the supplied Bunker Hill artwork. Drawn with the ship's existing
palette. Call after tico_fittings.build.
"""


def hangar(g):
    key = 'Tico structure Hangar shutter'
    g.groups.pop(key, None)
    g.group(key)
    # The bulkhead in the common loft is at -29.30. The shutter faces are
    # staggered, with the exposed edge of the second leaf over the first.
    g.box((-1.775, 12.57, -29.36), (7.18, 5.3, .185), 'charcoal')
    for lo, hi, face, paint in ((-5.23, -1.68, -29.74, 'steel'),
                                (-1.68, 1.68, -29.97, 'haze')):
        x = (lo + hi) / 2
        w = hi - lo
        g.box((x, 12.555, (face - 29.4) / 2), (w - .024, 5.155, -29.4 - face), paint)
        for j in range(1, 15):
            y = 9.98 + j * .344
            g.box((x, y, face - .003), (w - .028, .024, .023), 'rail')
        for q in (lo + .07, hi - .07):
            g.box((q, 12.56, face - .025), (.084, 5.15, .076), 'light')
        for q in (x - .525, x + .525):
            g.box((q, 12.56, face - .023), (.153, 5.14, .029), 'white')
        g.box((x, 10.04, face - .035), (w - .04, .135, .083), 'rubber')
        for q in (lo + .308, hi - .308):
            g.box((q, 10.65, face - .062), (.25, .055, .128), 'charcoal')
    # Ribbed header and the row of small deck lights below the overhang.
    g.box((-1.779, 15.26, -29.717), (7.65, .267, .946), 'steel')
    g.box((-1.779, 15.401, -29.767), (7.78, .075, 1.027), 'light')
    for x in (-5.394, 1.87):
        g.box((x, 12.56, -29.689), (.25, 5.19, .809), 'light')
        g.box((x, 12.56, -30.102), (.129, 5.19, .051), 'steel')
    for x in (-6.89, -6.17, -4.25, -3.48, 3.22, 3.98, 5.03, 5.45):
        g.beam((x, 15.54, -29.23), (x, 15.54, -30.29), .077, .109, 'rail')
        g.rod((x, 15.55, -30.25), (x, 15.411, -30.51), .134, 'steel', 7, .17)
        g.rod((x, 15.411, -30.51), (x, 15.39, -30.56), .124, 'cream', 7)
    # Small access door, painted safety bands, vertical light strip and
    # coiled hose on the free end of the port-side wall.
    g.box((5.19, 11.093, -29.376), (1.049, 2.15, .175), 'rail')
    g.box((5.19, 11.093, -29.471), (.944, 2.04, .107), 'light')
    g.box((5.435, 11.07, -29.558), (.243, .071, .147), 'rail')
    for y in (10.53, 11.67):
        g.box((4.728, y, -29.552), (.145, .167, .099), 'steel')
    for i in range(5):
        g.box((4.79 + i * .203, 12.29, -29.362), (.203, .113, .145),
              'yellow' if not i % 2 else 'black')
    g.box((2.797, 12.62, -29.58), (.41, 5.235, .636), 'rail')
    for y, shade in ((10.15, 'red'), (11.7, 'yellow'), (13.61, 'green'), (15.09, 'cream')):
        g.rod((2.797, y, -29.89), (2.797, y, -30.036), .163, 'charcoal', 8)
        g.rod((2.797, y, -30.036), (2.797, y, -30.062), .124, shade, 8)
    g.box((-6.603, 13.586, -29.46), (.992, .967, .357), 'steel')
    for z in (-29.654, -29.764):
        g.ring((-6.603, 13.586, z), .39, .061, 'rubber', 14, (0, 0, 1), 4)
    g.rod((-6.603, 13.586, -29.59), (-6.603, 13.586, -29.845), .15, 'red', 8)
    g.rod((-6.178, 13.55, -29.665), (-6.178, 12.627, -29.665), .055, 'rubber', 6)
    g.rod((-6.178, 12.627, -29.665), (-6.178, 12.35, -29.665), .078, 'brass', 6)
    # The ladder follows the far edge of the hangar near the outer catwalk.
    for x in (-7.81, -7.273):
        g.rod((x, 9.956, -29.642), (x, 15.91, -29.642), .049, 'steel', 5)
        for y in (10.268, 12.755, 15.741):
            g.box((x, y, -29.456), (.091, .093, .387), 'light')
    for i in range(17):
        g.rod((-7.81, 10.252 + .324 * i, -29.642), (-7.273, 10.252 + .324 * i, -29.642),
              .029, 'light', 5, caps=False)


def bridge(g):
    g.group('CG-52 bridge trim')
    # Blades and bearing ends over the original ten panes.
    for i in range(10):
        x = (i - 4.5) * .844
        g.box((x + .261, 20.794, 30.155), (.043, .377, .041), 'black')
        g.beam((x - .189, 21.281, 30.154), (x + .261, 20.807, 30.154),
               .038, .034, 'charcoal')
    # Shallow wraparound spray screens on the wing bulwarks.
    for sign in (-1, 1):
        for i in range(4):
            x = sign * (4.414 + i * .988)
            g.beam((x, 20.63, 29.916), (x, 21.014, 30.067), .052, .047, 'light')
            if i < 3:
                u, v = x + sign * .026, x + sign * .962
                g.face([(u, 20.665, 29.93), (v, 20.665, 29.93),
                        (v, 20.972, 30.049), (u, 20.972, 30.049)], 'glass', both=True)
        g.box((5.896 * sign, 21.001, 30.061), (3.03, .065, .069), 'light')
        x = 7.397 * sign
        g.beam((x, 20.648, 29.913), (8.416 * sign, 20.558, 29.78), .068, .086, 'light')
        # Side-facing raised coaming strips and two thin handrails.
        for z in (26.06, 27.846, 29.49):
            g.box((8.49 * sign, 19.966, z), (.106, 1.191, .078), 'light')
        for y in (19.57, 20.357):
            g.rod((8.553 * sign, y, 25.91), (8.553 * sign, y, 29.634), .033, 'steel', 6)
        # Cable trunks on the lower front face sit just inboard of the doors.
        x = 4.956 * sign
        g.rod((x, 7.184, 33.811), (x, 12.713, 33.811), .081, 'steel', 7)
        g.rod((x, 12.713, 33.811), (x, 12.913, 33.612), .081, 'steel', 7)
        for y in (7.586, 9.79, 11.908):
            g.box((x, y, 33.782), (.236, .096, .267), 'light')
        g.box((sign * 6.61, 8.214, 33.851), (.208, .054, .115), 'rail')
        g.box((sign * 6.675, 9.236, 33.854), (1.14, .102, .36), 'light')
        for w, h in ((.415, .078), (.078, .417)):
            g.box((sign * 5.58, 8.18, 33.855), (w, h, .04), 'white')
        # Louvered recess and thin moulding on the smooth side shell.
        for z in (24.324, 25.324):
            def wall(y):
                return (8.13 - .236 * (33.7 - z) / 11.1 * (13.89 - y) / 6.86) * sign
            x = wall(10.73)
            g.box((x, 10.73, z), (.142, 1.413, .788), 'steel')
            g.box((x + .072 * sign, 10.73, z), (.042, 1.245, .683), 'charcoal')
            for j in range(8):
                y = 10.156 + .157 * j
                g.face([(x + sign * dx, y + dy, z + dz)
                        for dx, dy, dz in ((.116, .02, -.34), (.116, .02, .34),
                                           (.164, -.056, .34), (.164, -.056, -.34))],
                       'haze', normal=(sign, 0, 0))


def build(g):
    hangar(g)
    bridge(g)
