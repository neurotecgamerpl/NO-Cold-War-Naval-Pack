"""CG-47 deck props. Keep the node names and origins shared with the plugin."""
from tico_turret_art import large, small
from tico_round_art import display
from tico_platform_art import twin, bank


def build(g):
    large(g,0,1,54.18,10.66975,calibers=54)
    large(g,1,-1,-72.425,6.895525,calibers=54)
    small(g,2,-1)
    small(g,3,1)
    twin(g,0,1,43.27,10.504)
    twin(g,1,-1,-62.223,10.06)
    bank(g)
