"""Cadrans lissés (aiguilles, numérique, anneau de progression)."""
import math
from datetime import datetime
from zoneinfo import ZoneInfo

from PIL import Image, ImageDraw

from donnees import PAYS
from fond import police

ENCRE, ROSE, PALE = "#14302A", "#C2306B", (20, 48, 42, 40)
JOURS = ["Lundi", "Mardi", "Mercredi", "Jeudi", "Vendredi", "Samedi", "Dimanche"]


def maintenant(nom):
    return datetime.now(ZoneInfo(PAYS[nom][1]))


def anneau(taille, texte, fraction, sous=""):
    s = taille * 3
    img = Image.new("RGBA", (s, s))
    d = ImageDraw.Draw(img)
    boite = (s * 0.04, s * 0.04, s * 0.96, s * 0.96)
    d.ellipse(boite, fill=(255, 255, 255, 110), outline=PALE, width=int(s * 0.035))
    if fraction > 0:
        d.arc(boite, -90, -90 + 360 * min(1, fraction), fill=ROSE, width=int(s * 0.035))
    d.text((s / 2, s / 2), texte, fill=ENCRE, anchor="mm", font=police(s * min(0.17, 1.3 / len(texte)), True))
    d.text((s / 2, s * 0.68), sous, fill=ENCRE, anchor="mm", font=police(s * 0.07))
    return img.reduce(3)


def cadran(taille, heure, mode):
    if mode == "numerique":
        return anneau(taille, f"{heure:%H:%M}", heure.second / 60, f"{heure:%S} s")
    s = taille * 3
    c = s / 2
    img = Image.new("RGBA", (s, s))
    d = ImageDraw.Draw(img)
    d.ellipse((s * 0.02, s * 0.02, s * 0.98, s * 0.98), fill=(255, 255, 255, 140),
              outline="white", width=max(3, s // 90))

    def point(tour, r):
        a = math.tau * tour - math.pi / 2
        return c + s * r * math.cos(a), c + s * r * math.sin(a)

    for i in range(60):
        gros = i % 5 == 0
        d.line((point(i / 60, 0.39 if gros else 0.43), point(i / 60, 0.45)),
               fill=ENCRE if gros else PALE, width=max(2, s // (80 if gros else 200)))
    for n in (12, 3, 6, 9):
        d.text(point(n / 12, 0.31), str(n), fill=ENCRE, anchor="mm", font=police(s * 0.085, True))
    for tour, long, ep, couleur in (
        ((heure.hour % 12 + heure.minute / 60) / 12, 0.23, 0.035, ENCRE),
        ((heure.minute + heure.second / 60) / 60, 0.35, 0.023, ENCRE),
        (heure.second / 60, 0.39, 0.009, ROSE),
    ):
        fin, e = point(tour, long), s * ep / 2
        d.line(((c, c), fin), fill=couleur, width=int(e * 2))
        for x, y in ((c, c), fin):
            d.ellipse((x - e, y - e, x + e, y + e), fill=couleur)
    d.ellipse((c - s * 0.025, c - s * 0.025, c + s * 0.025, c + s * 0.025), fill=ROSE)
    return img.reduce(3)
