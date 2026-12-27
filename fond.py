"""Fond fleuri 4K et panneaux « verre dépoli »."""
import math
import random

from PIL import Image, ImageDraw, ImageFilter, ImageFont, ImageOps

def police(taille, gras=False):
    for nom in (("segoeuib.ttf", "DejaVuSans-Bold.ttf") if gras else ("segoeui.ttf", "DejaVuSans.ttf")):
        try:
            return ImageFont.truetype(nom, int(taille))
        except OSError:
            pass
    return ImageFont.load_default(int(taille))


def _petale(d, x, y, angle, long, larg, couleur):
    ca, sa = math.cos(angle), math.sin(angle)
    bords = [(i / 20, larg * math.sin(math.pi * i / 20) ** 0.6 * (0.55 + i / 40)) for i in range(21)]
    contour = bords + [(t, -l) for t, l in reversed(bords)]
    d.polygon([(x + t * long * ca - l * sa, y + t * long * sa + l * ca) for t, l in contour],
              fill=couleur, outline=tuple(min(255, c + 35) for c in couleur))
    d.line((x, y, x + long * 0.65 * ca, y + long * 0.65 * sa),
           fill=tuple(int(c * 0.85) for c in couleur), width=3)


def _fleur(d, x, y, r, couleur):
    depart = random.random() * math.tau
    for couche, (echelle, n) in enumerate(((1, 9), (0.74, 8), (0.48, 6))):
        teinte = tuple(int(c + (255 - c) * couche * 0.25) for c in couleur)
        for i in range(n):
            _petale(d, x, y, depart + couche * 0.4 + i * math.tau / n,
                    r * echelle, r * echelle * 0.33, teinte)
    for _ in range(45):
        a, k = random.random() * math.tau, r * 0.17 * math.sqrt(random.random())
        px, py, t = x + k * math.cos(a), y + k * math.sin(a), r * 0.028
        d.ellipse((px - t, py - t, px + t, py + t), fill=random.choice([(245, 190, 40), (205, 130, 20)]))


def creer_fleurs():
    """Peint le fond 3840×2160 en mémoire, sans aucun fichier."""
    random.seed(7)
    img = Image.linear_gradient("L").resize((3840, 2160))
    img = ImageOps.colorize(img, (28, 62, 78), (20, 58, 42))
    teintes = [(214, 51, 108), (240, 112, 140), (132, 94, 194), (238, 130, 60), (236, 222, 228)]
    for nombre, mini, maxi, flou in ((90, 60, 150, 16), (34, 170, 330, 0)):
        d = ImageDraw.Draw(img)
        for i in range(nombre):
            x, y = random.randrange(3840), random.randrange(2160)
            if not flou:  # les grandes fleurs encadrent l'écran
                bord = random.choice((random.randrange(0, 420), random.randrange(1740, 2160)))
                x, y = i * 3840 // nombre + random.randrange(100), bord
            for k in range(3):
                _petale(d, x, y, random.random() * math.tau, maxi * 1.5, maxi * 0.35, (44, 104 + 14 * k, 66))
            _fleur(d, x, y, random.randrange(mini, maxi), random.choice(teintes))
        if flou:
            img = img.filter(ImageFilter.GaussianBlur(flou))
    return img


class Fond:
    def __init__(self, chemin=None):
        try:
            self.source = Image.open(chemin).convert("RGB") if chemin else creer_fleurs()
        except OSError:
            self.source = creer_fleurs()
        self.adapter(1000, 680)

    def adapter(self, l, h):
        """Recadre sans déformer, puis prépare la version floutée."""
        self.net = ImageOps.fit(self.source, (l, h), Image.LANCZOS)
        self.flou = self.net.filter(ImageFilter.GaussianBlur(16))

    def verre(self, x, y, l, h, rayon=24, blanc=0.62):
        boite = (x, y, x + l, y + h)
        givre = self.flou.crop(boite)
        givre = Image.blend(givre, Image.new("RGB", givre.size, "white"), blanc)
        masque = Image.new("L", (l * 3, h * 3))
        ImageDraw.Draw(masque).rounded_rectangle((0, 0, l * 3 - 1, h * 3 - 1), rayon * 3, fill=255)
        img = Image.composite(givre, self.net.crop(boite), masque.resize((l, h), Image.LANCZOS))
        ImageDraw.Draw(img).rounded_rectangle((0, 0, l - 1, h - 1), rayon, outline="white", width=1)
        return img.convert("RGBA")
