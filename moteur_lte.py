"""Moteur de dimensionnement LTE : couverture, capacité, coûts."""
from dataclasses import dataclass, field
from math import ceil, log10

PRB = {1.4: 6, 3: 15, 5: 25, 10: 50, 15: 75, 20: 100}  # bande (MHz) -> nombre de PRB
ALPHA = 0.6      # écart à la limite de Shannon (à vérifier avec le cours)
SECTEURS = 3


@dataclass
class Liaison:
    """Paramètres d'un sens (DL ou UL)."""
    p_tx_dbm: float
    g_tx_db: float
    g_rx_db: float
    pertes_db: float            # câbles, connecteurs, corps
    nf_db: float
    debit_bord_kbps: float
    prb_alloues: int
    marge_interf_db: float
    debit_abonne_kbps: float    # débit moyen par abonné à l'heure chargée
    efficacite: float           # efficacité spectrale moyenne (bit/s/Hz)


@dataclass
class Projet:
    surface_km2: float
    zone: str                   # "urbain dense", "urbain", "suburbain" ou "rural"
    abonnes: int
    freq_mhz: float
    bande_mhz: float
    h_enb_m: float
    h_ue_m: float
    marge_masquage_db: float    # dépend de la probabilité de couverture visée
    penetration_db: float
    charge_max: float           # ex. 0.7
    capex_site: float
    opex_site_an: float
    annees: int
    dl: Liaison = field(default=None)
    ul: Liaison = field(default=None)


def verifier(p):
    if p.bande_mhz not in PRB:
        raise ValueError(f"Bande invalide : choisir parmi {list(PRB)} MHz")
    if not 150 <= p.freq_mhz <= 2100:
        raise ValueError("Fréquence hors modèle (150 à 2100 MHz)")
    if p.zone not in ("urbain dense", "urbain", "suburbain", "rural"):
        raise ValueError("Zone : urbain dense, urbain, suburbain ou rural")
    if p.surface_km2 <= 0 or p.abonnes < 0 or not 0 < p.charge_max <= 1:
        raise ValueError("Surface, abonnés ou charge invalides")
    for l in (p.dl, p.ul):
        if not 1 <= l.prb_alloues <= PRB[p.bande_mhz]:
            raise ValueError("PRB alloués incompatibles avec la bande")


def mapl(p, l, sens):
    """Affaiblissement maximal admissible (dB)."""
    bande_hz = l.prb_alloues * 180_000
    sinr = 10 * log10(2 ** (l.debit_bord_kbps * 1000 / (ALPHA * bande_hz)) - 1)
    sensibilite = -174 + 10 * log10(bande_hz) + l.nf_db + sinr
    p_tx = l.p_tx_dbm
    if sens == "dl":            # seule la puissance des PRB alloués compte
        p_tx -= 10 * log10(PRB[p.bande_mhz] / l.prb_alloues)
    return (p_tx + l.g_tx_db + l.g_rx_db - l.pertes_db - sensibilite
            - l.marge_interf_db - p.marge_masquage_db - p.penetration_db)


def rayon_km(p, affaiblissement):
    """Inversion d'Okumura-Hata (<= 1500 MHz) ou de COST 231-Hata (au-delà)."""
    lf, lh = log10(p.freq_mhz), log10(p.h_enb_m)
    a_hm = (1.1 * lf - 0.7) * p.h_ue_m - (1.56 * lf - 0.8)
    base, pente_f = (69.55, 26.16) if p.freq_mhz <= 1500 else (46.3, 33.9)
    a = base + pente_f * lf - 13.82 * lh - a_hm
    if p.zone == "urbain dense" and p.freq_mhz > 1500:
        a += 3                  # C_m de COST 231-Hata
    elif p.zone == "suburbain":
        a -= 2 * log10(p.freq_mhz / 28) ** 2 + 5.4
    elif p.zone == "rural":
        a -= 4.78 * lf ** 2 - 18.33 * lf + 40.94
    b = 44.9 - 6.55 * lh
    return 10 ** ((affaiblissement - a) / b)


def dimensionner(p):
    verifier(p)
    res = {}
    for sens, l in (("dl", p.dl), ("ul", p.ul)):
        pl = mapl(p, l, sens)
        capacite = SECTEURS * p.bande_mhz * l.efficacite * p.charge_max  # Mbit/s
        demande = p.abonnes * l.debit_abonne_kbps / 1000                 # Mbit/s
        res[sens] = {"mapl_db": pl, "rayon_km": rayon_km(p, pl),
                     "capacite_site_mbps": capacite, "demande_mbps": demande,
                     "sites_capacite": ceil(demande / capacite)}
    rayon = min(res["dl"]["rayon_km"], res["ul"]["rayon_km"])
    n_couv = ceil(p.surface_km2 / (1.95 * rayon ** 2))
    n_cap = max(res["dl"]["sites_capacite"], res["ul"]["sites_capacite"])
    n = max(n_couv, n_cap)
    res.update(rayon_km=rayon, sites_couverture=n_couv, sites_capacite=n_cap,
               sites=n, limite="couverture" if n_couv >= n_cap else "capacité",
               prb_par_secteur=PRB[p.bande_mhz],
               cout_total=n * (p.capex_site + p.opex_site_an * p.annees))
    return res


def exemple():
    """Valeurs d'illustration, à remplacer par celles du cours."""
    return Projet(80, "urbain", 50_000, 800, 20, 30, 1.5, 8, 15, 0.7,
                  100_000, 10_000, 5,
                  dl=Liaison(46, 18, 0, 3, 7, 1000, 10, 4, 50, 1.6),
                  ul=Liaison(23, 0, 18, 3, 2.5, 256, 4, 2, 10, 1.0))


if __name__ == "__main__":
    for cle, valeur in dimensionner(exemple()).items():
        print(cle, ":", valeur)
