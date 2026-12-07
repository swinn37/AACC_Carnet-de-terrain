"""Ce que la voix du carnet doit dire : les chiffres en toutes lettres, les heures, les familles latines à la française.

    python tools/test_voix.py
"""
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
from carnet.voix import dit, lettres, phrases, proche, norm  # noqa: E402

for n, attendu in ((0, "zéro"), (17, "dix-sept"), (21, "vingt et un"), (71, "soixante et onze"), (80, "quatre-vingts"),
                   (81, "quatre-vingt-un"), (99, "quatre-vingt-dix-neuf"), (100, "cent"), (200, "deux cents"), (260, "deux cent soixante"),
                   (2023, "deux mille vingt-trois"), (200000, "deux cent mille"), (950000, "neuf cent cinquante mille")):
    assert lettres(n) == attendu, (n, lettres(n))
cas = {
    "Jeudi 18 mai 2023": "Jeudi dix-huit mai deux mille vingt-trois",
    "7 h 21 de balade, 18,8 km de sentiers": "sept heures vingt et un de balade, dix-huit virgule huit kilomètres de sentiers",
    "Numéro 3, 11 h 05, Mont Ussy": "Numéro trois, onze heures cinq, Mont Ussy",
    "1 h 10 de balade, 21 espèces": "une heure dix de balade, vingt et une espèces",
    "à 15 h 00 près du phare": "à quinze heures près du phare",
    "BirdNET n'en est sûr qu'à 50 %.": "Beurd-Nète n'en est sûr qu'à cinquante pour cent.",
    "intervalles de 0,7 seconde, parmi 950 000 espèces": "intervalles de zéro virgule sept seconde, parmi neuf cent cinquante mille espèces",
    "la famille des Scarabaeidae, sous-famille des Pyrginae, des Geraniaceae": "la famille des Scarabéidés, sous-famille des Pyrginés, des Geraniacées",
    "« La Roche qui pleure »": "La Roche qui pleure",
}
for texte, attendu in cas.items():
    assert dit(texte) == attendu, (texte, dit(texte))
assert phrases("Ce que j'ai vu. Numéro 1, 10 h 24 : Aurore. Vue et photographiée.") == [
    "Ce que j'ai vu. Numéro 1, 10 h 24 : Aurore. Vue et photographiée."]
assert norm("10 heures 24") == norm("10h24") and proche(norm("phare de la Gacholle"), norm("le phare de la Gachole, centaurée")) > 0.9
print("ok")
