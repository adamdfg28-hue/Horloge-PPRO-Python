"""Liste des pays et sauvegarde permanente."""
import json
import os
from pathlib import Path

# nom affiché : (groupe, fuseau horaire)
PAYS = {
    "France": ("Europe", "Europe/Paris"),
    "Italie": ("Europe", "Europe/Rome"),
    "Portugal": ("Europe", "Europe/Lisbon"),
    "Norvège": ("Europe", "Europe/Oslo"),
    "Irlande": ("Europe", "Europe/Dublin"),
    "Allemagne": ("Europe", "Europe/Berlin"),
    "Texas": ("Amérique du Nord", "America/Chicago"),
    "New York": ("Amérique du Nord", "America/New_York"),
    "Washington": ("Amérique du Nord", "America/New_York"),  # Washington D.C.
    "Canada": ("Amérique du Nord", "America/Toronto"),       # Ottawa
}

# Le fichier est toujours créé à côté des fichiers Python
FICHIER = Path(__file__).resolve().parent / "sauvegarde.json"


def defaut():
    return {"horloges": {"France": "aiguilles"}, "taille": [1000, 680],
            "agrandie": False, "en_grand": None, "alarmes": [], "fond": None,
            "chrono": [None, 0, []], "minuteur": [None, 0, 0]}


def charger():
    donnees = defaut()
    try:
        lu = json.loads(FICHIER.read_text(encoding="utf-8"))
        donnees.update(lu)
        donnees["horloges"] = {n: m for n, m in donnees["horloges"].items() if n in PAYS}
    except (OSError, ValueError, AttributeError, TypeError):
        return defaut()  # premier lancement ou fichier abîmé
    return donnees


def sauvegarder(donnees):
    temporaire = FICHIER.with_suffix(".tmp")
    try:
        temporaire.write_text(json.dumps(donnees, ensure_ascii=False, indent=2),
                              encoding="utf-8")
        os.replace(temporaire, FICHIER)  # évite un fichier à moitié écrit
    except OSError as erreur:
        print("Sauvegarde impossible :", erreur)
