import streamlit as st
import math
import random
import pandas as pd

# Configuration adaptée à l'écran de tablette
st.set_page_config(page_title="Simulateur Crescendo FDJ", layout="wide")

st.title("🎲 Analyse & Gains : Crescendo FDJ")
st.markdown("Modélisation mathématique et financière (10 numéros parmi 25 + 1 lettre parmi 6, mise : 1 €)")

# --- CONSTANTES & RÈGLEMENT OFFICIEL FDJ ---
TOTAL_NUMS = 25
DRAWN_NUMS = 10
NB_LETTRES = 6  # S, A, M, E, D, I
PRIX_GRILLE = 1.0  # 1 € par grille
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

def calculer_gain(bons_numeros, bonne_lettre, jackpot_actuel):
    """Calcule le gain en euros d'une grille selon le règlement FDJ"""
    if bons_numeros == 10:
        return float(jackpot_actuel)
    elif bons_numeros >= 6:
        return GAINS_FIXES[(bons_numeros, bonne_lettre)]
    elif bonne_lettre:
        return 1.0  # Remboursement de la grille (0 à 5 bons numéros + lettre)
    return 0.0

def proba_exacte_numeros(k):
    """Probabilité d'avoir exactement k bons numéros parmi 10"""
    cas_favorables = math.comb(DRAWN_NUMS, k) * math.comb(TOTAL_NUMS - DRAWN_NUMS, DRAWN_NUMS - k)
    return cas_favorables / TOTAL_COMBOS

# --- BARRE LATÉRALE (CONTRÔLES TACTILES) ---
st.sidebar.header("⚙️ Paramètres généraux")
nb_grilles = st.sidebar.slider("Nombre de grilles jouées / tirage", min_value=1, max_value=100, value=5, step=1)
nb_simulations = st.sidebar.select_slider(
    "Nombre de tirages (Onglet 2)",
    options=[100, 1000, 10000, 50000, 100000],
    value=10000
)
jackpot_moyen = st.sidebar.select_slider(
    "Montant du Jackpot fixe (Onglets 1 & 2)",
    options=[100000, 200000, 300000, 400000, 500000, 600000, 700000],
    value=300000,
    format_func=lambda x: f"{x:,} €".replace(",", " ")
)

# --- ONGLETS ---
tab1, tab2, tab3 = st.tabs([
    "📊 Rangs & Probabilités", 
    "💶 Simulateur Global", 
    "📅 Journée du Samedi (7 tirages)"
])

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
        
    df_rangs = pd.DataFrame(rangs_data)
    st.dataframe(df_rangs, use_container_width=True, hide_index=True)

# === ONGLET 2 : SIMULATEUR GLOBAL MONTE-CARLO ===
with tab2:
    mise_par_tirage = nb_grilles * PRIX_GRILLE
    mise_totale = mise_par_tirage * nb_simulations
    
    st.subheader(f"Bilan sur {nb_simulations:,} tirages (Mise totale : {mise_totale:,.0f} €)".replace(",", " "))
    
    if st.button("🚀 Lancer la simulation globale", type="primary", use_container_width=True):
        mes_grilles = [
            (set(random.sample(range(1, 26), 10)), random.randint(1, NB_LETTRES))
            for _ in range(nb_grilles)
        ]
        
        total_gains = 0.0
        grilles_gagnantes = 0
        gains_par_categorie = {
            "1 € (Rang 9 & 10)": 0,
            "2 € (Rang 8)": 0,
            "7 € à 14 € (Rang 6 & 7)": 0,
            "50 € à 100 € (Rang 4 & 5)": 0,
            "500 € à 1 000 € (Rang 2 & 3)": 0,
            "Jackpot (Rang 1)": 0
        }
        
        progress_bar = st.progress(0)
        step_progress = max(1, nb_simulations // 20)
        
        for i in range(nb_simulations):
            tirage_nums = set(random.sample(range(1, 26), 10))
            tirage_lettre = random.randint(1, NB_LETTRES)
            
            for g_nums, g_lettre in mes_grilles:
                bons = len(g_nums.intersection(tirage_nums))
                a_lettre = (g_lettre == tirage_lettre)
                gain = calculer_gain(bons, a_lettre, jackpot_moyen)
                
                if gain > 0:
                    total_gains += gain
                    grilles_gagnantes += 1
                    
                    if gain == 1.0:
                        gains_par_categorie["1 € (Rang 9 & 10)"] += 1
                    elif gain == 2.0:
                        gains_par_categorie["2 € (Rang 8)"] += 1
                    elif gain in (7.0, 14.0):
                        gains_par_categorie["7 € à 14 € (Rang 6 & 7)"] += 1
                    elif gain in (50.0, 100.0):
                        gains_par_categorie["50 € à 100 € (Rang 4 & 5)"] += 1
                    elif gain in (500.0, 1000.0):
                        gains_par_categorie["500 € à 1 000 € (Rang 2 & 3)"] += 1
                    else:
                        gains_par_categorie["Jackpot (Rang 1)"] += 1
                        
            if i % step_progress == 0:
                progress_bar.progress((i + 1) / nb_simulations)
        progress_bar.empty()
        
        bilan_net = total_gains - mise_totale
        taux_retour = (total_gains / mise_totale) * 100
        total_grilles_jouees = nb_simulations * nb_grilles
        taux_reussite = (grilles_gagnantes / total_grilles_jouees) * 100
        
        c1, c2, c3, c4 = st.columns(4)
        c1.metric("Mise totale", f"{mise_totale:,.0f} €".replace(",", " "))
        c2.metric("Gains cumulés", f"{total_gains:,.0f} €".replace(",", " "))
        c3.metric(
            "Bilan Net", 
            f"{bilan_net:+,.0f} €".replace(",", " "),
            delta=f"TRJ : {taux_retour:.1f} %",
            delta_color="normal" if bilan_net >= 0 else "inverse"
        )
        c4.metric("Grilles gagnantes", f"{taux_reussite:.2f} %", delta="Théorique : 25,51 %")
        
        st.markdown("### Répartition des lots gagnés durant la simulation")
        df_lots = pd.DataFrame({
            "Catégorie de gain": list(gains_par_categorie.keys()),
            "Nombre de fois gagné": list(gains_par_categorie.values())
        })
        st.bar_chart(df_lots.set_index("Catégorie de gain"))

# === ONGLET 3 : JOURNÉE COMPLÈTE DU SAMEDI (7 TIRAGES) ===
with tab3:
    st.subheader("Simulation d'un samedi complet (7 tirages de 13h00 à 19h00)")
    st.markdown(
        "À chaque tirage sans gagnant au Rang 1, le jackpot augmente de **+100 000 €** "
        "(jusqu'à **700 000 €** à 19h00). S'il est remporté, il redescend à **100 000 €** au tirage suivant."
    )
    
    col_opt1, col_opt2 = st.columns(2)
    with col_opt1:
        affluence_moyenne = st.slider(
            "Grilles jouées en France par tirage (estime la probabilité qu'un autre joueur décroche le jackpot)",
            min_value=50000, max_value=1000000, value=350000, step=50000
        )
    with col_opt2:
        mode_grilles = st.radio(
            "Stratégie de jeu sur la journée",
            ["Garder les mêmes grilles toute la journée", "Générer de nouvelles grilles à chaque heure"]
        )
        
    mise_journee = nb_grilles * 7 * PRIX_GRILLE
    st.info(f"💡 Budget pour cette journée : **{nb_grilles} grille(s) × 7 tirages = {mise_journee:.0f} €**")
    
    if st.button("🗓️ Simuler mon samedi", type="primary", use_container_width=True):
        jackpot_en_cours = 100000.0
        solde_cumule = 0.0
        historique_samedi = []
        
        # Création des grilles de départ
        grilles_joueur = [
            (set(random.sample(range(1, 26), 10)), random.randint(1, NB_LETTRES))
            for _ in range(nb_grilles)
        ]
        
        # Probabilité qu'au moins un autre joueur en France trouve les 10 numéros sur ce tirage
        proba_gagnant_france = 1 - ((1 - (1 / TOTAL_COMBOS)) ** affluence_moyenne)
        
        for heure in HORAIRES_SAMEDI:
            if mode_grilles == "Générer de nouvelles grilles à chaque heure":
                grilles_joueur = [
                    (set(random.sample(range(1, 26), 10)), random.randint(1, NB_LETTRES))
                    for _ in range(nb_grilles)
                ]
                
            tirage_nums = set(random.sample(range(1, 26), 10))
            tirage_lettre = random.randint(1, NB_LETTRES)
            
            gains_tirage = 0.0
            meilleur_score = 0
            jackpot_gagne_par_moi = False
            
            for g_nums, g_lettre in grilles_joueur:
                bons = len(g_nums.intersection(tirage_nums))
                a_lettre = (g_lettre == tirage_lettre)
                if bons > meilleur_score:
                    meilleur_score = bons
                if bons == 10:
                    jackpot_gagne_par_moi = True
                gains_tirage += calculer_gain(bons, a_lettre, jackpot_en_cours)
                
            mise_heure = nb_grilles * PRIX_GRILLE
            net_heure = gains_tirage - mise_heure
            solde_cumule += net_heure
            
