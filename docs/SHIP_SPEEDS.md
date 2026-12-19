# Ship speeds

These are the maximum speeds used by the mod in open water. The in-game encyclopedia stores kilometres per hour. The Unity simulation uses metres per second. One knot is 1.852 km/h.

| Mission editor entry | Maximum speed | Reference and interpretation |
| --- | ---: | --- |
| USS Ticonderoga CG-47 | 32.5 kn | [SeaForces class particulars](https://www.seaforces.org/usnships/cg/Ticonderoga-class.htm) give a class-wide figure. |
| USS Bunker Hill CG-52 | 32.5 kn | The [U.S. Navy entry for CG-52](https://www.history.navy.mil/research/histories/ship-histories/danfs/b/bunker-hill--cg-52--ii-1986-.html) lists 30+ knots. The mod uses the same class value as CG-47. |
| USS Kidd DDG-993 | 30 kn | The [U.S. Navy history of DDG-993](https://www.history.navy.mil/content/history/nhhc/research/histories/ship-histories/danfs/k/kidd-ii.html) and [NavSource](https://www.navsource.net/archives/05/993.htm) give the figure for this ship. |
| Prj. 1164 Atlant | 32.5 kn | [Moskva, Project 1164](https://wardroom.ru/museum/exhibits/proekt-1164-atlant-121-raketnyy-kreyser-moskva/) lists full speed. |
| Prj. 1144 Orlan | 31 kn | [Kola Encyclopedia](https://ke-culture.gov-murman.ru/slovnik/?ELEMENT_ID=95651) gives the maximum for Kirov, the first ship of the class. |
| Prj. 956 Sarych | 32.7 kn | [Severnoye Design Bureau](https://severnoepkb.ru/archives/2602) reports this mean speed during the lead ship’s trials. |

The two U.S. cruisers share a class estimate. These figures describe the game settings. A ship may travel more slowly while turning, following a formation, approaching a waypoint or coping with damage.

The plugin copies each ship’s speed card and limits horizontal velocity on the machine running the simulation. It keeps vertical wave movement and leaves remote copies to the game’s network updates. When a base hull has a lower speed rating, the plugin scales its propulsion using a quadratic drag estimate. Actual sustained speeds still need an in-game check.
