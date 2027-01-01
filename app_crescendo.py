import streamlit as st
import math
import random
import pandas as pd

# Configuration adaptée à l'écran de tablette
st.set_page_config(page_title="Simulateur Crescendo FDJ", layout="wide")

st.title("🎲 Analyse, Générateur & Gains : Crescendo FDJ")
st.markdown("Modélisation mathématique, filtres statistiques et bilan financier (10 numéros parmi 25 + 1 lettre parmi 6)")

# --- CONSTANTES & RÈGLEMENT OFFICIEL FDJ ---
TOTAL_NUMS = 25
DRAWN_NUMS = 10
LETTRES_FDJ = ["S", "A", "M", "E", "D", "I"]
NB_LETTRES = len(LETTRES_FDJ)
PRIX_GRILLE = 1.0
TOTAL_COMBOS = math.comb(TOTAL_NUMS, DRAWN_NUMS)  # 3 268 760
HORAIRES_SAMEDI = ["13h00", "14h00", "15h00", "16h00", "17h00", "18h00", "19h00"]

GAINS_FIXES = {
    (9, True): 1000.0,
    (9, False): 500.0,
    (8, True): 100.0,
    (8, False): 50.0,
    (7, True): 14.0,
    (7, False): 7.0,
    (6, True): 2.0,
    (6, False): 1.0,
}

# Initialisation de la mémoire pour conserver les grilles générées entre les onglets
if "grilles_filtrees" not in st.session_state:
    st.session_state.grilles_filtrees = []

def calculer_gain(bons_numeros, bonne_lettre, jackpot_actuel):
    """Calcule le gain en euros d'une grille selon le règlement FDJ"""
    if bons_numeros == 10:
        return float(jackpot_actuel)
    elif bons_numeros >= 6:
        return GAINS_FIXES[(bons_numeros, bonne_lettre)]
    elif bonne_lettre:
        return 1.0
    return 0.0

def proba_exacte_numeros(k):
    """Probabilité d'avoir exactement k bons numéros parmi 10"""
    cas_favorables = math.comb(DRAWN_NUMS, k) * math.comb(TOTAL_NUMS - DRAWN_NUMS, DRAWN_NUMS - k)
    return cas_favorables / TOTAL_COMBOS

def max_consecutifs(grille_triee):
    """Calcule la plus longue suite de numéros consécutifs dans une grille"""
    max_seq = 1
    seq_actuelle = 1
    for i in range(1, len(grille_triee)):
        if grille_triee[i] == grille_triee[i - 1] + 1:
            seq_actuelle += 1
            max_seq = max(max_seq, seq_actuelle)
        else:
            seq_actuelle = 1
    return max_seq

def generer_grilles_filtrees(nb, pairs_autorises, petits_autorises, plage_somme, max_consec, lettre_fixe):
    """Génère des grilles respectant strictement les filtres statistiques"""
    grilles_valides = []
    tentatives = 0
    max_tentatives = nb * 5000  # Sécurité anti-boucle infinie si les filtres sont impossibles

    while len(grilles_valides) < nb and tentatives < max_tentatives:
        tentatives += 1
        candidat = sorted(random.sample(range(1, TOTAL_NUMS + 1), DRAWN_NUMS))

        # 1. Filtre Pairs / Impairs
        nb_pairs = sum(1 for n in candidat if n % 2 == 0)
        if nb_pairs not in pairs_autorises:
            continue

        # 2. Filtre Petits (1-12) / Grands (13-25)
        nb_petits = sum(1 for n in candidat if n <= 12)
        if nb_petits not in petits_autorises:
            continue

        # 3. Filtre Somme des 10 numéros (moyenne théorique = 130)
        somme = sum(candidat)
        if not (plage_somme[0] <= somme <= plage_somme[1]):
            continue

        # 4. Filtre Numéros consécutifs maximum
        if max_consecutifs(candidat) > max_consec:
            continue

        # Éviter les doublons dans le lot généré
        set_candidat = tuple(candidat)
        if any(tuple(g["nums"]) == set_candidat for g in grilles_valides):
            continue

        lettre = random.choice(LETTRES_FDJ) if lettre_fixe == "Aléatoire (S,A,M,E,D,I)" else lettre_fixe
        grilles_valides.append({
            "nums": candidat,
            "lettre": lettre,
            "pairs": nb_pairs,
            "petits": nb_petits,
            "somme": somme,
            "consec": max_consecutifs(candidat)
        })

    return grilles_valides, tentatives

# --- BARRE LATÉRALE (CONTRÔLES TACTILES) ---
st.sidebar.header("⚙️ Paramètres généraux")
nb_grilles = st.sidebar.slider("Nombre de grilles jouées / tirage", min_value=1, max_value=50, value=5, step=1)
nb_simulations = st.sidebar.select_slider(
    "Nombre de tirages (Onglet 3)",
    options=[100, 1000, 10000, 50000, 100000],
    value=10000
)
jackpot_moyen = st.sidebar.select_slider(
    "Montant du Jackpot fixe",
    options=[100000, 200000, 300000, 400000, 500000, 600000, 700000],
    value=300000,
    format_func=lambda x: f"{x:,} €".replace(",", " ")
)

if st.session_state.grilles_filtrees:
    st.sidebar.success(f"✅ {len(st.session_state.grilles_filtrees)} grille(s) filtrée(s) en mémoire")
    if st.sidebar.button("🗑️ Effacer mes grilles filtrées"):
        st.session_state.grilles_filtrees = []
        st.rerun()

# --- ONGLETS ---
tab_gen, tab1, tab2, tab3 = st.tabs([
    "🎯 Générateur Filtré",
    "📊 Rangs & Probabilités",
    "💶 Simulateur Global",
    "📅 Journée du Samedi"
])

# === ONGLET 0 : GÉNÉRATEUR DE GRILLES AVEC FILTRES STATISTIQUES ===
with tab_gen:
    st.subheader("Générateur de grilles optimisées (Filtres statistiques)")
    st.markdown(
        "La moyenne mathématique d'un tirage Crescendo (10 numéros parmi 25) se situe autour de "
        "**4 à 6 numéros pairs**, **4 à 6 petits numéros (1–12)** et une **somme totale proche de 130**."
    )

    col_f1, col_f2 = st.columns(2)
    with col_f1:
        pairs_choisis = st.multiselect(
            "Nombre de numéros PAIRS autorisés (sur 10)",
            options=list(range(11)),
            default=[4, 5, 6]
        )
        petits_choisis = st.multiselect(
            "Nombre de PETITS numéros (1 à 12) autorisés",
            options=list(range(11)),
            default=[4, 5, 6]
        )

    with col_f2:
        somme_range = st.slider(
            "Plage de la SOMME des 10 numéros (Min théorique : 55 | Max : 205)",
            min_value=55, max_value=205, value=(110, 150), step=5
        )
        c_sub1, c_sub2 = st.columns(2)
        with c_sub1:
            max_consec_autorise = st.selectbox(
                "Suite consécutive max",
                options=[2, 3, 4, 5, 10],
                index=1,
                format_func=lambda x: f"Max {x} numéros qui se suivent" if x < 10 else "Aucune limite"
            )
        with c_sub2:
            choix_lettre = st.selectbox(
                "Lettre bonus",
                options=["Aléatoire (S,A,M,E,D,I)"] + LETTRES_FDJ
            )

    if st.button("✨ Générer mes grilles filtrées", type="primary", use_container_width=True):
        if not pairs_choisis or not petits_choisis:
            st.error("Veuillez sélectionner au moins une valeur pour les numéros pairs et les petits numéros.")
        else:
            grilles_gen, essais = generer_grilles_filtrees(
                nb_grilles, pairs_choisis, petits_choisis, somme_range, max_consec_autorise, choix_lettre
            )
            if len(grilles_gen) < nb_grilles:
                st.warning(
                    f"Seulement {len(grilles_gen)} grille(s) trouvée(s) après {essais:,} essais. "
                    "Élargissez un peu vos filtres pour obtenir plus de grilles."
                )
            st.session_state.grilles_filtrees = grilles_gen

    # Affichage des grilles générées
    if st.session_state.grilles_filtrees:
        st.markdown(f"### Vos {len(st.session_state.grilles_filtrees)} grille(s) prête(s) à jouer")
        affichage_grilles = []
        for idx, g in enumerate(st.session_state.grilles_filtrees, 1):
            nums_str = " - ".join(f"{n:02d}" for n in g["nums"])
            affichage_grilles.append({
                "Grille": f"#{idx}",
                "Numéros sélectionnés": nums_str,
                "Lettre": g["lettre"],
                "Pairs / Impairs": f"{g['pairs']}P / {10 - g['pairs']}I",
                "Petits / Grands": f"{g['petits']} / {10 - g['petits']}",
                "Somme": g["somme"],
                "Suite max": g["consec"]
            })
        st.dataframe(pd.DataFrame(affichage_grilles), use_container_width=True, hide_index=True)
        st.info("💡 Ces grilles sont automatiquement enregistrées : vous pouvez maintenant les tester dans les onglets **Simulateur Global** et **Journée du Samedi** !")

# === ONGLET 1 : TABLEAU OFFICIEL ===
with tab1:
    st.subheader("Tableau officiel des 10 rangs de gains (mise : 1 €)")
    rangs_data = []
    details_rangs = [
        ("Rang 1 (Jackpot)", 10, None, f"{jackpot_moyen:,} €".replace(",", " ")),
        ("Rang 2", 9, True, "1 000 €"),
        ("Rang 3", 9, False, "500 €"),
        ("Rang 4", 8, True, "100 €"),
        ("Rang 5", 8, False, "50 €"),
        ("Rang 6", 7, True, "14 €"),
        ("Rang 7", 7, False, "7 €"),
        ("Rang 8", 6, True, "2 €"),
        ("Rang 9", 6, False, "1 €"),
        ("Rang 10 (Remboursement)", "0 à 5", True, "1 €"),
    ]

    p_lettre = 1 / NB_LETTRES
    for nom_rang, nums, lettre, gain_txt in details_rangs:
        if nums == 10:
            p = proba_exacte_numeros(10)
        elif nums == "0 à 5":
            p = sum(proba_exacte_numeros(k) for k in range(6)) * p_lettre
        else:
            p = proba_exacte_numeros(nums) * (p_lettre if lettre else (1 - p_lettre))

        rangs_data.append({
            "Rang": nom_rang,
            "Bons numéros": f"{nums} / 10",
            "Lettre gagnante": "Indifférent" if lettre is None else ("Oui" if lettre else "Non"),
            "Gain": gain_txt,
            "Probabilité (%)": round(p * 100, 4),
            "1 chance sur...": f"{round(1/p):,}".replace(",", " ")
        })

    st.dataframe(pd.DataFrame(rangs_data), use_container_width=True, hide_index=True)

# === ONGLET 2 : SIMULATEUR GLOBAL MONTE-CARLO ===
with tab2:
    utiliser_filtrees = False
    if st.session_state.grilles_filtrees:
        utiliser_filtrees = st.checkbox(
            f"Utiliser mes {len(st.session_state.grilles_filtrees)} grille(s) filtrée(s) du générateur",
            value=True
        )

    nb_grilles_simu = len(st.session_state.grilles_filtrees) if utiliser_filtrees else nb_grilles
    mise_totale = nb_grilles_simu * PRIX_GRILLE * nb_simulations

