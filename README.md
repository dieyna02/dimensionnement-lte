# Outil de dimensionnement LTE

Projet d'ingénierie des réseaux (ESP Dakar). L'outil estime le nombre de sites LTE nécessaires
(couverture et capacité), le coût, et génère un rapport PDF.

## Lancer l'application

    py -m pip install -r requirements.txt
    py -m streamlit run app.py

## Tests

    py -m unittest test_moteur_lte

## Fichiers

- `moteur_lte.py` : calculs (Okumura-Hata, COST 231-Hata)
- `app.py` : interface Streamlit
- `rapport.py` : rapport PDF
- `test_moteur_lte.py` : tests unitaires
