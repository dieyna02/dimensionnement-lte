"""Interface Streamlit de l'outil de dimensionnement LTE."""
from statistics import NormalDist

import streamlit as st

from moteur_lte import PRB, Liaison, Projet, dimensionner
from rapport import generer_pdf

st.set_page_config(page_title="Dimensionnement LTE", layout="wide")
st.title("Dimensionnement d'un réseau LTE")


def champ(col, texte, defaut, mini=0.0, **kw):
    return col.number_input(texte, value=float(defaut), min_value=float(mini), **kw)


zone_tab, radio_tab, qos_tab, cout_tab = st.tabs(["Zone et trafic", "Radio", "QoS", "Coûts"])

c1, c2 = zone_tab.columns(2)
surface = champ(c1, "Surface (km²)", 80, 0.1)
zone = c1.selectbox("Type de zone", ["urbain dense", "urbain", "suburbain", "rural"], index=1)
abonnes = int(champ(c2, "Nombre d'abonnés", 50000, step=1000.0))
debit_dl = champ(c2, "Débit moyen par abonné à l'heure chargée, DL (kbit/s)", 50)
debit_ul = champ(c2, "Débit moyen par abonné à l'heure chargée, UL (kbit/s)", 10)

c0, c1, c2 = radio_tab.columns(3)
freq = champ(c0, "Fréquence (MHz)", 800, 150, max_value=2100.0)
bande = c0.selectbox("Largeur de bande (MHz)", list(PRB), index=5)
h_enb = champ(c0, "Hauteur eNodeB (m)", 30, 1)
h_ue = champ(c0, "Hauteur mobile (m)", 1.5, 1)
penetration = champ(c0, "Marge de pénétration (dB)", 15)

liaisons = {}
for col, sens, d in ((c1, "DL", (46, 18, 0, 3, 7, 10, 4, 1.6)),
                     (c2, "UL", (23, 0, 18, 3, 2.5, 4, 2, 1.0))):
    col.subheader(sens)
    liaisons[sens] = dict(
        p_tx_dbm=champ(col, f"Puissance d'émission {sens} (dBm)", d[0]),
        g_tx_db=champ(col, f"Gain d'émission {sens} (dBi)", d[1]),
        g_rx_db=champ(col, f"Gain de réception {sens} (dBi)", d[2]),
        pertes_db=champ(col, f"Pertes {sens} (dB)", d[3]),
        nf_db=champ(col, f"Facteur de bruit {sens} (dB)", d[4]),
        prb_alloues=int(champ(col, f"PRB alloués en bord de cellule {sens}", d[5], 1, step=1.0)),
        marge_interf_db=champ(col, f"Marge d'interférence {sens} (dB)", d[6]),
        efficacite=champ(col, f"Efficacité spectrale {sens} (bit/s/Hz)", d[7], 0.1),
    )

bord_dl = champ(qos_tab, "Débit en bord de cellule DL (kbit/s)", 1000, 1)
bord_ul = champ(qos_tab, "Débit en bord de cellule UL (kbit/s)", 256, 1)
proba = qos_tab.slider("Probabilité de couverture en bord de cellule (%)", 50, 99, 84)
sigma = champ(qos_tab, "Écart type du masquage (dB)", 8)
charge = qos_tab.slider("Charge maximale des cellules (%)", 10, 100, 70) / 100
marge = NormalDist().inv_cdf(proba / 100) * sigma
qos_tab.write(f"Marge de masquage calculée : **{marge:.1f} dB**")

capex = champ(cout_tab, "CAPEX par site", 100000, step=1000.0)
opex = champ(cout_tab, "OPEX par site et par an", 10000, step=1000.0)
annees = int(champ(cout_tab, "Durée (années)", 5, 1, step=1.0))

projet = Projet(surface, zone, abonnes, freq, bande, h_enb, h_ue, marge, penetration,
                charge, capex, opex, annees,
                dl=Liaison(debit_bord_kbps=bord_dl, debit_abonne_kbps=debit_dl, **liaisons["DL"]),
                ul=Liaison(debit_bord_kbps=bord_ul, debit_abonne_kbps=debit_ul, **liaisons["UL"]))

st.header("Résultats")
try:
    r = dimensionner(projet)
except ValueError as erreur:
    st.error(str(erreur))
    st.stop()

a, b, c, d = st.columns(4)
a.metric("Sites à déployer", r["sites"])
b.metric("Rayon de cellule", f"{r['rayon_km']:.2f} km")
c.metric("PRB par secteur", r["prb_par_secteur"])
d.metric("Coût total", f"{r['cout_total']:,.0f}".replace(",", " "))
st.write(f"Contrainte dominante : **{r['limite']}**. Réutilisation de fréquence 1.")

st.table({"Sens": ["DL", "UL"],
          "MAPL (dB)": [f"{r[s]['mapl_db']:.1f}" for s in ("dl", "ul")],
          "Rayon (km)": [f"{r[s]['rayon_km']:.2f}" for s in ("dl", "ul")],
          "Demande (Mbit/s)": [f"{r[s]['demande_mbps']:.0f}" for s in ("dl", "ul")],
          "Capacité par site (Mbit/s)": [f"{r[s]['capacite_site_mbps']:.1f}" for s in ("dl", "ul")]})

st.subheader("Sites nécessaires")
st.bar_chart({"Critère": ["Couverture", "Capacité"],
              "Sites": [r["sites_couverture"], r["sites_capacite"]]}, x="Critère", y="Sites",
             x_label="Critère de dimensionnement", y_label="Nombre de sites (unités)")

st.download_button("Télécharger le rapport PDF", generer_pdf(projet, r),
                   file_name="rapport_dimensionnement_lte.pdf", mime="application/pdf")
