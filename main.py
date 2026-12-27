"""Horloge PPRO : lancer ce fichier."""
import ctypes
import math
import time
import tkinter as tk
import unicodedata
from tkinter import filedialog, messagebox, ttk

from PIL import ImageDraw, ImageTk

import donnees
from fond import Fond, police
from horloges import ENCRE, JOURS, ROSE, cadran, maintenant
from notif import notifier

MAXI = 6 * 3600  # minuteur : 6 h
MAXI_CHRONO = 99 * 3600
ONGLETS = ("Horloges", "Chronomètre", "Minuteur")


def simplifier(texte):
    texte = unicodedata.normalize("NFD", texte.lower())
    return "".join(c for c in texte if not unicodedata.combining(c))


def duree(s):
    return f"{s // 3600:02}:{s // 60 % 60:02}:{s % 60:02}"


class Application(tk.Tk):
    def __init__(self):
        super().__init__()
        self.donnees = donnees.charger()
        self.k = self.winfo_fpixels("1i") / 96  # écrans haute résolution
        self.title("Horloge PPRO")
        self.minsize(self.p(880), self.p(600))
        l, h = self.donnees["taille"]
        self.geometry(f"{l}x{h}")
        if self.donnees["agrandie"]:
            try:
                self.state("zoomed")
            except tk.TclError:
                self.attributes("-zoomed", True)
        self.fond = Fond(self.donnees["fond"])
        self.c = tk.Canvas(self, highlightthickness=0)
        self.c.pack(fill="both", expand=True)
        self.onglet, self.widgets, self.vivants, self.attente = "Horloges", [], [], None
        self.directs = []
        self.th, self.tm, self.ts = tk.StringVar(value="0"), tk.StringVar(value="5"), tk.StringVar(value="0")
        self.ch_debut, self.ch_cumul, self.tours = self.donnees["chrono"]
        self.mi_fin, self.mi_reste, self.mi_total = self.donnees["minuteur"]
        self.c.bind("<Configure>", self.redimensionner)
        self.protocol("WM_DELETE_WINDOW", self.quitter)
        self.tic()

    def p(self, v):
        return int(v * self.k)

    def redimensionner(self, _):
        if self.attente:
            self.after_cancel(self.attente)
        self.attente = self.after(120, self.afficher)

    # ---------- briques graphiques ----------
    def image(self, img, x, y, item=None):
        photo = ImageTk.PhotoImage(img)
        if item:
            self.c.itemconfigure(item, image=photo)
        else:
            item = self.c.create_image(x, y, image=photo, anchor="nw")
        self.photos[item] = photo
        return item

    def texte(self, x, y, t, taille=11, gras=False, **options):
        police_tk = ("Segoe UI", -self.p(taille * 1.35), "bold" if gras else "normal")
        return self.c.create_text(x, y, text=t, font=police_tk,
                                  fill=options.pop("fill", ENCRE), **options)

    def bouton(self, x, y, t, action, l=130, actif=False):
        l, h, r = self.p(l), self.p(34), self.p(17)
        pts = [r, 0, r, 0, l - r, 0, l - r, 0, l, 0, l, r, l, r, l, h - r, l, h - r, l, h,
               l - r, h, l - r, h, r, h, r, h, 0, h, 0, h - r, 0, h - r, 0, r, 0, r, 0, 0]
        tag = f"b{self.c.create_polygon(pts, smooth=True, fill=ROSE if actif else 'white')}"
        fond_id = int(tag[1:])
        self.c.move(fond_id, x, y)
        self.c.addtag_withtag(tag, fond_id)
        self.texte(x + l / 2, y + h / 2, t, 10, True, fill="white" if actif else ENCRE, tags=tag)
        self.c.tag_bind(tag, "<Button-1>", lambda e: self.after_idle(action))

    def champ(self, x, y, widget):
        self.widgets.append(widget)
        self.c.create_window(x, y, window=widget, anchor="nw")
        return widget

    def nombre(self, x, y, var, maxi):
        valeur = var.get()
        self.champ(x, y, tk.Spinbox(self.c, from_=0, to=maxi, textvariable=var, width=3,
                                    wrap=True, font=("Segoe UI", 18), justify="center"))
        var.set(valeur)  # Spinbox remet sinon la valeur à zéro

    def vivant(self, x, y, fabrique, cle):
        """Image redessinée seulement quand sa clé change."""
        self.vivants.append([self.image(fabrique(), x, y), fabrique, cle, cle()])

    def panneau(self, x, y, l, h):
        self.image(self.fond.verre(x, y, l, h), x, y)

    # ---------- écrans ----------
    def afficher(self):
        self.attente = None
        L, H = self.c.winfo_width(), self.c.winfo_height()
        if L < 100:
            return
        if self.fond.net.size != (L, H):
            self.fond.adapter(L, H)
        self.c.delete("all")
        for w in self.widgets:
            w.destroy()
        self.widgets, self.vivants, self.directs, self.photos = [], [], [], {}
        self.image(self.fond.net, 0, 0)
        m = self.p(16)
        self.panneau(m, m, L - 2 * m, self.p(66))
        self.texte(2 * m, m + self.p(33), "Horloge PPRO", 15, True, anchor="w")
        for i, nom in enumerate(ONGLETS):
            self.bouton(self.p(230 + i * 118), self.p(32), nom,
                        lambda n=nom: self.aller(n), 112, nom == self.onglet)
        self.bouton(L - self.p(140), self.p(32), "Changer le fond", self.choisir_fond, 112)
        ecran = {"Horloges": self.ecran_horloges, 
                 "Chronomètre": self.ecran_chrono, "Minuteur": self.ecran_minuteur}
        ecran[self.onglet](m, self.p(98), L - 2 * m, H - self.p(98) - m)

    def aller(self, onglet):
        self.onglet = onglet
        self.afficher()

    def choisir_fond(self):
        chemin = filedialog.askopenfilename(filetypes=[("Images", "*.jpg *.jpeg *.png *.webp")])
        if chemin:
            self.donnees["fond"] = chemin
            self.fond = Fond(chemin)
            self.enregistrer()

    def sauver(self):
        self.donnees["chrono"] = [self.ch_debut, self.ch_cumul, self.tours]
        self.donnees["minuteur"] = [self.mi_fin, self.mi_reste, self.mi_total]
        donnees.sauvegarder(self.donnees)

    def enregistrer(self):
        self.sauver()
        self.afficher()

    def ecran_horloges(self, x, y, L, H):
        choisis = self.donnees["horloges"]
        grand = self.donnees["en_grand"]
        if grand in choisis:
            self.bouton(x, y, "← Retour", lambda: self.voir(None))
            self.carte(grand, x + (L - min(L, H)) // 2, y + self.p(40), min(L, H), H - self.p(40))
            return
        libres = [n for n in donnees.PAYS if n not in choisis]
        liste = self.champ(x, y, ttk.Combobox(self.c, values=libres, width=28))

        def filtrer(e):
            if e.keysym != "Return":
                liste["values"] = [n for n in libres if simplifier(liste.get()) in simplifier(n)]

        def ajouter(_=None):
            cherche = simplifier(liste.get().strip())
            trouves = [n for n in libres if cherche and cherche in simplifier(n)]
            if trouves:
                choisis[trouves[0]] = "aiguilles"
                self.enregistrer()

        liste.bind("<KeyRelease>", filtrer)
        liste.bind("<Return>", ajouter)
        liste.bind("<<ComboboxSelected>>", ajouter)
        self.panneau(x + self.p(228), y - self.p(3), self.p(500), self.p(30))
        self.texte(x + self.p(240), y + self.p(12), "Tapez ou choisissez un pays à ajouter. Clic droit sur une horloge : options.",
                   10, anchor="w")
        groupes = [(g, [n for n in choisis if donnees.PAYS[n][0] == g])
                   for g in ("Europe", "Amérique du Nord")]
        groupes = [(g, noms) for g, noms in groupes if noms]
        if not groupes:
            return
        y, H, titre, m = y + self.p(36), H - self.p(36), self.p(34), self.p(12)

        def taille(cols):
            rangs = sum(math.ceil(len(n) / cols) for _, n in groupes)
            return min((L - m * (cols - 1)) // cols,
                       int((H - titre * len(groupes) - m * rangs) / rangs / 1.18))

        cols = max(range(1, 11), key=taille)
        cote = max(90, min(self.p(290), taille(cols)))
        haut = int(cote * 1.18)
        for groupe, noms in groupes:
            self.panneau(x, y, self.p(180), self.p(28))
            self.texte(x + self.p(90), y + self.p(14), groupe, 10, True)
            y += titre
            for i, nom in enumerate(noms):
                self.carte(nom, x + (i % cols) * (cote + m), y + (i // cols) * (haut + m), cote, haut)
            y += math.ceil(len(noms) / cols) * (haut + m)

    def carte(self, nom, x, y, l, h):
        mode = self.donnees["horloges"][nom]
        base = self.fond.verre(x, y, l, h)

        def dessin():
            t = maintenant(nom)
            img = base.copy()
            d = ImageDraw.Draw(img)
            taille = int(min(l * 0.84, h * 0.7))
            img.alpha_composite(cadran(taille, t, mode), ((l - taille) // 2, int(h * 0.16)))
            d.text((l / 2, h * 0.09), nom, fill=ENCRE, anchor="mm", font=police(l * 0.085, True))
            d.text((l / 2, h * 0.93), f"{JOURS[t.weekday()]} {t:%d/%m/%Y}", fill=ENCRE,
                   anchor="mm", font=police(l * 0.06))
            return img

        self.vivant(x, y, dessin, lambda: int(time.time()))
        item = self.vivants[-1][0]
        self.c.tag_bind(item, "<Button-1>", lambda e: self.after_idle(self.voir, nom))
        clics = ["<Button-3>"]
        if self.tk.call("tk", "windowingsystem") == "aqua":
            clics = ["<Button-2>", "<Control-Button-1>"]
        for clic in clics:
            self.c.tag_bind(item, clic, lambda e: self.menu(e, nom))

    def voir(self, nom):
        self.donnees["en_grand"] = nom
        self.enregistrer()

    def menu(self, e, nom):
        def mode(m):
            self.donnees["horloges"][nom] = m
            self.enregistrer()

        def supprimer():
            del self.donnees["horloges"][nom]
            self.donnees["en_grand"] = None
            self.enregistrer()

        menu = tk.Menu(self, tearoff=0)
        menu.add_command(label="Affichage numérique", command=lambda: mode("numerique"))
        menu.add_command(label="Affichage à aiguilles", command=lambda: mode("aiguilles"))
        menu.add_separator()
        menu.add_command(label="Supprimer", command=supprimer)
        menu.tk_popup(e.x_root, e.y_root)

    def ecoule(self):
        t = self.ch_cumul + (time.time() - self.ch_debut if self.ch_debut else 0)
        return max(0, min(MAXI_CHRONO, t))

    def restant(self):
        return max(0, self.mi_fin - time.time()) if self.mi_fin else self.mi_reste

    def grand_anneau(self, x, y, L, H, valeur, fraction):
        self.panneau(x, y, L, H)
        t = max(100, min(L - self.p(40), H - self.p(150)))
        gx, gy, e = x + (L - t) // 2, y + self.p(12), max(6, t // 30)
        boite = (gx + e, gy + e, gx + t - e, gy + t - e)
        self.c.create_oval(*boite, fill="white", outline="#C9D6D2", width=e)
        arc = self.c.create_arc(*boite, start=90, extent=0, style="arc", outline=ROSE, width=e)
        texte = self.c.create_text(gx + t // 2, gy + t // 2, fill=ENCRE,
                                   font=("Segoe UI", -t // 8, "bold"))

        def maj():
            self.c.itemconfigure(texte, text=valeur())
            self.c.itemconfigure(arc, extent=-min(359.9, 360 * fraction()))

        maj()
        self.directs.append(maj)
        return x + L // 2, gy + t + self.p(10)

    def ecran_chrono(self, x, y, L, H):
        def valeur():
            t = self.ecoule()
            return f"{duree(int(t))}.{int(t * 10) % 10}"

        cx, by = self.grand_anneau(x, y, L, H, valeur, lambda: self.ecoule() % 60 / 60)
        self.bouton(cx - self.p(205), by, "Pause" if self.ch_debut else "Démarrer", self.chrono, actif=True)
        self.bouton(cx - self.p(65), by, "Tour", self.tour)
        self.bouton(cx + self.p(75), by, "Remettre à zéro", self.zero)
        self.texte(cx, by + self.p(60), "   ".join(self.tours[-4:]) or "99 heures au maximum")

    def chrono(self):
        if self.ch_debut:
            self.ch_cumul, self.ch_debut = self.ecoule(), None
        elif self.ch_cumul < MAXI_CHRONO:
            self.ch_debut = time.time()
        self.enregistrer()

    def tour(self):
        if self.ch_debut:
            self.tours.append(f"Tour {len(self.tours) + 1} : {duree(int(self.ecoule()))}")
            self.enregistrer()

    def zero(self):
        self.ch_debut, self.ch_cumul, self.tours = None, 0.0, []
        self.enregistrer()

    def ecran_minuteur(self, x, y, L, H):
        cx, by = self.grand_anneau(x, y, L, H, lambda: duree(math.ceil(self.restant())),
                                   lambda: self.restant() / self.mi_total if self.mi_total else 0)
        self.bouton(cx - self.p(135), by, "Pause" if self.mi_fin else "Démarrer", self.minuteur, actif=True)
        self.bouton(cx + self.p(5), by, "Annuler", self.annuler)
        by += self.p(46)
        for i, (var, maxi, unite) in enumerate(((self.th, 6, "h"), (self.tm, 59, "min"), (self.ts, 59, "s"))):
            self.nombre(cx + self.p(-170 + i * 120), by, var, maxi)
            self.texte(cx + self.p(-105 + i * 120), by + self.p(18), unite, anchor="w")

    def minuteur(self):
        if self.mi_fin:
            self.mi_reste, self.mi_fin = self.restant(), None
        else:
            if not self.mi_reste:
                try:
                    s = int(self.th.get()) * 3600 + int(self.tm.get()) * 60 + int(self.ts.get())
                except ValueError:
                    s = 0
                if not 0 < s <= MAXI:
                    return messagebox.showerror("Minuteur", "Choisissez une durée entre 1 s et 6 h.")
                self.mi_total = self.mi_reste = s
            self.mi_fin = time.time() + self.mi_reste
        self.enregistrer()

    def annuler(self):
        self.mi_fin, self.mi_reste, self.mi_total = None, 0, 0
        self.enregistrer()

    # ---------- boucle ----------
    def tic(self):
        try:
            if self.mi_fin and time.time() >= self.mi_fin:
                self.annuler()
                notifier(self, "Minuteur terminé", "Le temps est écoulé.")
            if self.ch_debut and self.ecoule() >= MAXI_CHRONO:
                self.chrono()
                notifier(self, "Chronomètre", "Limite de 99 heures atteinte.")
            for v in self.vivants:
                item, fabrique, cle, ancienne = v
                nouvelle = cle()
                if nouvelle != ancienne:
                    self.image(fabrique(), 0, 0, item)
                    v[3] = nouvelle
            for maj in self.directs:
                maj()
        finally:
            self.after(100, self.tic)

    def quitter(self):
        try:
            agrandie = self.state() == "zoomed" or bool(self.attributes("-zoomed"))
        except tk.TclError:
            agrandie = self.state() == "zoomed"
        self.donnees["agrandie"] = agrandie
        if not agrandie:
            self.donnees["taille"] = [self.winfo_width(), self.winfo_height()]
        self.sauver()
        self.destroy()


if __name__ == "__main__":
    try:
        ctypes.windll.shcore.SetProcessDpiAwareness(1)  # image nette sous Windows
    except (AttributeError, OSError):
        pass
    try:
        Application().mainloop()
    except KeyError as erreur:
        if "time zone" not in str(erreur):
            raise
        messagebox.showerror("Horloge PPRO", "Fuseaux horaires absents.\nTapez : pip install tzdata")
