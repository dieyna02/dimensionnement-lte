"""Rapport PDF du dimensionnement LTE."""
from dataclasses import asdict
from datetime import date
from io import BytesIO

from reportlab.graphics.charts.barcharts import VerticalBarChart
from reportlab.graphics.shapes import Drawing, Group, String
from reportlab.lib import colors
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.platypus import Paragraph, SimpleDocTemplate, Table, TableStyle

LIBELLES = {
    "surface_km2": "Surface (km²)", "zone": "Type de zone", "abonnes": "Abonnés",
    "freq_mhz": "Fréquence (MHz)", "bande_mhz": "Bande (MHz)",
    "h_enb_m": "Hauteur eNodeB (m)", "h_ue_m": "Hauteur mobile (m)",
    "marge_masquage_db": "Marge de masquage (dB)", "penetration_db": "Marge de pénétration (dB)",
    "charge_max": "Charge maximale", "capex_site": "CAPEX par site",
    "opex_site_an": "OPEX par site et par an", "annees": "Durée (années)",
    "p_tx_dbm": "Puissance d'émission (dBm)", "g_tx_db": "Gain d'émission (dBi)",
    "g_rx_db": "Gain de réception (dBi)", "pertes_db": "Pertes (dB)",
    "nf_db": "Facteur de bruit (dB)", "debit_bord_kbps": "Débit en bord de cellule (kbit/s)",
    "prb_alloues": "PRB alloués", "marge_interf_db": "Marge d'interférence (dB)",
    "debit_abonne_kbps": "Débit moyen par abonné (kbit/s)",
    "efficacite": "Efficacité spectrale (bit/s/Hz)",
}


def tableau(lignes):
    t = Table(lignes, repeatRows=1, hAlign="LEFT")
    t.setStyle(TableStyle([("GRID", (0, 0), (-1, -1), 0.5, colors.grey),
                           ("BACKGROUND", (0, 0), (-1, 0), colors.lightgrey),
                           ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold")]))
    return t


def nombre(v):
    return f"{v:.2f}" if isinstance(v, float) else str(v)


def graphique(r):
    d = Drawing(420, 210)
    g = VerticalBarChart()
    g.x, g.y, g.width, g.height = 60, 40, 330, 150
    g.data = [[r["sites_couverture"], r["sites_capacite"]]]
    g.categoryAxis.categoryNames = ["Couverture", "Capacité"]
    g.valueAxis.valueMin = 0
    g.barLabelFormat = "%d"
    g.barLabels.nudge = 8
    d.add(g)
    d.add(String(160, 8, "Critère de dimensionnement", fontSize=10))
    titre_y = Group(String(0, 0, "Nombre de sites (unités)", fontSize=10, textAnchor="middle"))
    titre_y.translate(20, 115)
    titre_y.rotate(90)
    d.add(titre_y)
    return d


def generer_pdf(p, r):
    s = getSampleStyleSheet()
    entrees = asdict(p)
    dl, ul = entrees.pop("dl"), entrees.pop("ul")
    contenu = [
        Paragraph("Rapport de dimensionnement LTE", s["Title"]),
        Paragraph(f"Généré le {date.today():%d/%m/%Y}", s["Normal"]),
        Paragraph("Zone et paramètres généraux", s["Heading2"]),
        tableau([["Paramètre", "Valeur"]] + [[LIBELLES[k], nombre(v)] for k, v in entrees.items()]),
        Paragraph("Paramètres de liaison", s["Heading2"]),
        tableau([["Paramètre", "DL", "UL"]] +
                [[LIBELLES[k], nombre(dl[k]), nombre(ul[k])] for k in dl]),
        Paragraph("Résultats", s["Heading2"]),
        tableau([["Résultat", "DL", "UL"]] + [
            [nom, nombre(r["dl"][k]), nombre(r["ul"][k])] for nom, k in (
                ("MAPL (dB)", "mapl_db"), ("Rayon (km)", "rayon_km"),
                ("Demande (Mbit/s)", "demande_mbps"),
                ("Capacité par site (Mbit/s)", "capacite_site_mbps"),
                ("Sites pour la capacité", "sites_capacite"))]),
        Paragraph(f"Sites pour la couverture : {r['sites_couverture']}<br/>"
                  f"<b>Sites à déployer : {r['sites']}</b> (contrainte : {r['limite']})<br/>"
                  f"PRB par secteur : {r['prb_par_secteur']}, réutilisation de fréquence 1<br/>"
                  f"Coût total : {r['cout_total']:.0f}", s["Normal"]),
        Paragraph("Sites nécessaires", s["Heading2"]),
        graphique(r),
    ]
    tampon = BytesIO()
    SimpleDocTemplate(tampon, title="Dimensionnement LTE").build(contenu)
    return tampon.getvalue()
