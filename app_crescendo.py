import streamlit as st
import math
import random
import pandas as pd

# Configuration adaptée à l'écran de tablette
st.set_page_config(page_title="Simulateur Crescendo FDJ", layout="wide")

st.title("🎲 Analyse & Simulation : Crescendo FDJ")
st.markdown("Modélisation mathématique (10 numéros parmi 25 + 1 lettre parmi 7)")

# --- FONCTIONS MATHÉMATIQUES ---
TOTAL_NUMS = 25
DRAWN_NUMS = 10
TOTAL_COMBOS = math.comb(TOTAL_NUMS, DRAWN_NUMS) # 3 268 760

def proba_exacte_numeros(k):
    """Probabilité d'avoir exactement k bons numéros parmi 10"""
    cas_favorables = math.comb(DRAWN_NUMS, k) * math.comb(TOTAL_NUMS - DRAWN_NUMS, DRAWN_NUMS - k)
    return cas_favorables / TOTAL_COMBOS

# --- BARRE LATÉRALE (CONTRÔLES TACTILES) ---
st.sidebar.header("⚙️ Paramètres de simulation")
nb_grilles = st.sidebar.slider("Nombre de grilles jouées", min_value=1, max_value=100, value=10, step=1)
nb_simulations = st.sidebar.select_slider(
    "Nombre de tirages à simuler",
    options=[100, 1000, 10000, 50000, 100000],
    value=10000
)
inclure_lettre = st.sidebar.checkbox("Simuler la lettre bonus (1 chance sur 7)", value=True)

# --- ONGLET 1 : PROBABILITÉS THÉORIQUES ---
tab1, tab2 = st.tabs(["📊 Probabilités Exactes", "🎰 Simulateur de Tirages"])

with tab1:
    st.subheader("Répartition théorique des bons numéros (sans la lettre)")
    data_theo = []
    for k in range(11):
        p = proba_exacte_numeros(k)
        chance_sur = f"1 sur {round(1/p):,}".replace(",", " ") if p > 0 else "-"
        data_theo.append({
            "Bons numéros": f"{k} / 10",
            "Probabilité (%)": round(p * 100, 4),
            "1 chance sur...": chance_sur
        })
    df_theo = pd.DataFrame(data_theo)
    
    col1, col2 = st.columns([1, 1])
    with col1:
        st.dataframe(df_theo, use_container_width=True, hide_index=True)
    with col2:
        st.bar_chart(df_theo.set_index("Bons numéros")["Probabilité (%)"])

# --- ONGLET 2 : SIMULATION MONTE-CARLO ---
with tab2:
    st.subheader(f"Simulation sur {nb_simulations:,} tirages ({nb_grilles} grille(s)/tirage)".replace(",", " "))
    
    if st.button("🚀 Lancer la simulation", type="primary", use_container_width=True):
        # Génération de vos grilles fixes
        mes_grilles = [
            (set(random.sample(range(1, 26), 10)), random.randint(1, 7))
            for _ in range(nb_grilles)
        ]
        
        resultats_nums = {k: 0 for k in range(11)}
        grilles_gagnantes = 0
        
        progress_bar = st.progress(0)
        for i in range(nb_simulations):
            tirage_nums = set(random.sample(range(1, 26), 10))
            tirage_lettre = random.randint(1, 7)
            
            for g_nums, g_lettre in mes_grilles:
                bons = len(g_nums.intersection(tirage_nums))
                resultats_nums[bons] += 1
                
                # Condition de gain global Crescendo (6+ numéros OU la bonne lettre)
                a_lettre = (g_lettre == tirage_lettre) if inclure_lettre else False
                if bons >= 6 or a_lettre:
                    grilles_gagnantes += 1
                    
            if i % (nb_simulations // 10) == 0:
                progress_bar.progress((i + 1) / nb_simulations)
        progress_bar.empty()
        
        total_joue = nb_simulations * nb_grilles
        taux_reussite = (grilles_gagnantes / total_joue) * 100
        
        # Affichage des indicateurs clés
        m1, m2, m3 = st.columns(3)
        m1.metric("Grilles testées", f"{total_joue:,}".replace(",", " "))
        m2.metric("Grilles gagnantes (tous rangs)", f"{grilles_gagnantes:,}".replace(",", " "))
        m3.metric("Taux de gain observé", f"{taux_reussite:.2f} %", delta="Théorique : 25,51 %")
        
        df_simu = pd.DataFrame({
            "Bons numéros": [f"{k} / 10" for k in range(11)],
            "Occurrences": [resultats_nums[k] for k in range(11)]
        })
        st.bar_chart(df_simu.set_index("Bons numéros"))
