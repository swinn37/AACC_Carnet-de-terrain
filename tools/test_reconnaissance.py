"""Quick checks of the offline data behind the identification (no model needed).

    python tools/test_reconnaissance.py
"""
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
from carnet import checklist  # noqa: E402

cl = checklist.load()

# old names still used by BirdNET and BioCLIP lead to the current name of the checklist
assert cl.get("Corvus monedula")["sci"] == "Coloeus monedula"
assert cl.get("Troglodytes troglodytes")["fr"] == cl.get("Nannus troglodytes")["fr"]
assert cl.get("Sylvia conspicillata")["sci"] == "Curruca conspicillata"

# the walk's cell and its 8 neighbours
cells = checklist.around(43.5, 4.6)
assert len(set(cells)) == 9 and checklist.cell_of(43.5, 4.6) in cells

# where and when: a Mediterranean gull in the Camargue in May, not in Lorraine in January
camargue, lorraine = (43.5, 4.6), (48.7, 6.2)
assert cl.prior("Ichthyaetus melanocephalus", *camargue, 5) > 10 * cl.prior("Ichthyaetus melanocephalus", *lorraine, 1)
# a southern and a northern grizzled skipper swap places between Provence and Alsace
south = cl.prior("Pyrgus malvoides", *camargue, 6) / cl.prior("Pyrgus malvae", *camargue, 6)
north = cl.prior("Pyrgus malvoides", 48.6, 7.7, 6) / cl.prior("Pyrgus malvae", 48.6, 7.7, 6)
assert south > 1 > north, (south, north)
# an orange-tip flies in spring, not in December
assert cl.prior("Anthocharis cardamines", 48.4, 2.7, 4) > 20 * cl.prior("Anthocharis cardamines", 48.4, 2.7, 12)
print("ok")
