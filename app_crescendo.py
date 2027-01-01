import streamlit as st
import math
import random
import pandas as pd

st.set_page_config(page_title="Simulateur Crescendo FDJ", layout="wide")
st.title("🎲 Analyse, Générateur & Gains : Crescendo FDJ")

TOTAL_NUMS, DRAWN_NUMS, PRIX_GRILLE = 25, 10, 1.0
LETTRES_FDJ = ["S", "A", "M", "E", "D", "I"]
TOTAL_COMBOS = math.comb(TOTAL_NUMS, DRAWN_NUMS)
HORAIRES_SAMEDI = ["13h00", "14h00", "15h00", "16h00", "17h00", "18h00", "19h00"]
GAINS_FIXES = {(9, True): 1000.0, (9, False): 500.0, (8, True): 100.0, (8, False): 50.0, (7, True): 14.0, (7, False): 7.0, (6, True): 2.0, (6, False): 1.0}

if "grilles_filtrees" not in st.session_state:
    st.session_state.grilles_filtrees = []

def calculer_gain(bons, lettre_ok, jackpot):
    if bons == 10:
        return float(jackpot)
    if bons >= 6:
        return GAINS_FIXES[(bons, lettre_ok)]
    return 1.0 if lettre_ok else 0.0

def proba_k(k):
    return (math.comb(DRAWN_NUMS, k) * math.comb(TOTAL_NUMS - DRAWN_NUMS, DRAWN_NUMS - k)) / TOTAL_COMBOS

def max_consecutifs(g):
    m = c = 1
    for i in range(1, len(g)):
        c = c + 1 if g[i] == g[i - 1] + 1 else 1
        m = max(m, c)
    return m

def generer_grilles(nb, pairs_ok, petits_ok, somme_ok, max_c, lettre_mode):
    res, essais = [], 0
    while len(res) < nb and essais < nb * 5000:
        essais += 1
        cand = sorted(random.sample(range(1, 26), 10))
        nb_p = sum(1 for n in cand if n % 2 == 0)
        nb_pet = sum(1 for n in cand if n <= 12)
        som = sum(cand)
        if nb_p not in pairs_ok or nb_pet not in petits_ok:
            continue
        if not (somme_ok[0] <= som <= somme_ok[1]) or max_consecutifs(cand) > max_c:
            continue
        if any(g["nums"] == cand for g in res):
            continue
        let = random.choice(LETTRES_FDJ) if lettre_mode == "Aléatoire" else lettre_mode
        res.append({"nums": cand, "lettre": let, "pairs": nb_p, "petits": nb_pet, "somme": som, "consec": max_consecutifs(cand)})
    return res

# --- BARRE LATÉRALE ---
st.sidebar.header("⚙️ Paramètres")
nb_grilles = st.sidebar.slider("Grilles jouées / tirage", 1, 50, 5)
nb_simu = st.sidebar.select_slider("Tirages (Simulateur Global)", [100, 1000, 10000, 50000], value=10000)
jackpot_fixe = st.sidebar.select_slider("Jackpot fixe (€)", [100000, 200000, 300000, 400000, 500000, 600000, 700000], value=300000)

if st.session_state.grilles_filtrees:
    st.sidebar.success(f"✅ {len(st.session_state.grilles_filtrees)} grille(s) en mémoire")
    if st.sidebar.button("🗑️ Effacer les grilles"):
        st.session_state.grilles_filtrees = []
        st.rerun()

tab_gen, tab1, tab2, tab3 = st.tabs(["🎯 Générateur Filtré", "📊 Rangs & Gains", "💶 Simulateur Global", "📅 Samedi (7 tirages)"])

# === ONGLET 1 : GÉNÉRATEUR ===
with tab_gen:
    st.subheader("Générateur de grilles avec filtres statistiques")
    c1, c2 = st.columns(2)
    with c1:
        pairs_ok = st.multiselect("Numéros PAIRS autorisés", list(range(11)), default=[4, 5, 6])
        petits_ok = st.multiselect("PETITS numéros (1–12) autorisés", list(range(11)), default=[4, 5, 6])
    with c2:
        somme_ok = st.slider("Somme des 10 numéros (Moyenne = 130)", 55, 205, (110, 150), step=5)
        max_c = st.selectbox("Suite consécutive max", [2, 3, 4, 5, 10], index=1)
        lettre_mode = st.selectbox("Lettre bonus", ["Aléatoire"] + LETTRES_FDJ)

    if st.button("✨ Générer mes grilles", type="primary", use_container_width=True):
        if pairs_ok and petits_ok:
            st.session_state.grilles_filtrees = generer_grilles(nb_grilles, pairs_ok, petits_ok, somme_ok, max_c, lettre_mode)
            st.rerun()
        else:
            st.error("Sélectionnez au moins un choix pour les pairs et les petits numéros.")

    if st.session_state.grilles_filtrees:
        df_g = pd.DataFrame([{
            "Grille": f"#{i}",
            "Numéros": " - ".join(f"{n:02d}" for n in g["nums"]),
            "Lettre": g["lettre"],
            "Pairs/Impairs": f"{g['pairs']}P / {10-g['pairs']}I",
            "Petits/Grands": f"{g['petits']} / {10-g['petits']}",
            "Somme": g["somme"]
        } for i, g in enumerate(st.session_state.grilles_filtrees, 1)])
        st.dataframe(df_g, use_container_width=True, hide_index=True)

# === ONGLET 2 : RANGS OFFICIELS ===
with tab1:
    st.subheader("Les 10 rangs officiels FDJ (mise : 1 €)")
    rangs = [
        ("Rang 1 (Jackpot)", 10, None, f"{jackpot_fixe:,} €".replace(",", " ")),
        ("Rang 2", 9, True, "1 000 €"), ("Rang 3", 9, False, "500 €"),
        ("Rang 4", 8, True, "100 €"), ("Rang 5", 8, False, "50 €"),
        ("Rang 6", 7, True, "14 €"), ("Rang 7", 7, False, "7 €"),
        ("Rang 8", 6, True, "2 €"), ("Rang 9", 6, False, "1 €"),
        ("Rang 10 (Remboursement)", "0 à 5", True, "1 €")
    ]
    rows = []
    for nom, nums, let, gain_txt in rangs:
        p = proba_k(10) if nums == 10 else (sum(proba_k(k) for k in range(6)) / 6 if nums == "0 à 5" else proba_k(nums) * (1/6 if let else 5/6))
        rows.append({"Rang": nom, "Bons numéros": f"{nums}/10", "Lettre": "Indifférent" if let is None else ("Oui" if let else "Non"), "Gain": gain_txt, "1 chance sur": f"{round(1/p):,}".replace(",", " ")})
    st.dataframe(pd.DataFrame(rows), use_container_width=True, hide_index=True)

# === ONGLET 3 : SIMULATEUR GLOBAL ===
with tab2:
    use_f = st.checkbox(f"Utiliser mes {len(st.session_state.grilles_filtrees)} grille(s) filtrée(s)", value=True, key="g_chk") if st.session_state.grilles_filtrees else False
    nb_g = len(st.session_state.grilles_filtrees) if use_f else nb_grilles
    mise_tot = nb_g * PRIX_GRILLE * nb_simu
    st.subheader(f"Simulation sur {nb_simu:,} tirages (Mise : {mise_tot:,.0f} €)".replace(",", " "))

    if st.button("🚀 Lancer la simulation", type="primary", use_container_width=True):
        grilles = [(set(g["nums"]), g["lettre"]) for g in st.session_state.grilles_filtrees] if use_f else [(set(random.sample(range(1, 26), 10)), random.choice(LETTRES_FDJ)) for _ in range(nb_grilles)]
        tot_gains, gag = 0.0, 0
        cats = {"1 €": 0, "2 €": 0, "7-14 €": 0, "50-100 €": 0, "500-1000 €": 0, "Jackpot": 0}
        for _ in range(nb_simu):
            t_nums, t_let = set(random.sample(range(1, 26), 10)), random.choice(LETTRES_FDJ)
            for gn, gl in grilles:
                gain = calculer_gain(len(gn & t_nums), gl == t_let, jackpot_fixe)
                if gain > 0:
                    tot_gains += gain
                    gag += 1
                    k = "1 €" if gain == 1 else ("2 €" if gain == 2 else ("7-14 €" if gain in (7, 14) else ("50-100 €" if gain in (50, 100) else ("500-1000 €" if gain in (500, 1000) else "Jackpot"))))
                    cats[k] += 1
        net = tot_gains - mise_tot
        m1, m2, m3, m4 = st.columns(4)
        m1.metric("Mise", f"{mise_tot:,.0f} €".replace(",", " "))
        m2.metric("Gains", f"{tot_gains:,.0f} €".replace(",", " "))
        m3.metric("Bilan Net", f"{net:+,.0f} €".replace(",", " "), delta=f"TRJ : {(tot_gains/mise_tot)*100:.1f}%")
        m4.metric("Taux de gain", f"{(gag/(nb_simu*nb_g))*100:.2f}%")
        st.bar_chart(pd.DataFrame({"Gain": list(cats.keys()), "Occurrences": list(cats.values())}).set_index("Gain"))

# === ONGLET 4 : JOURNÉE DU SAMEDI ===
with tab3:
    use_fs = st.checkbox(f"Jouer mes {len(st.session_state.grilles_filtrees)} grille(s) filtrée(s)", value=True, key="s_chk") if st.session_state.grilles_filtrees else False
    affluence = st.slider("Grilles jouées en France par tirage", 50000, 1000000, 350000, step=50000)
    nb_gs = len(st.session_state.grilles_filtrees) if use_fs else nb_grilles

    if st.button("🗓️ Simuler mon samedi (7 tirages)", type="primary", use_container_width=True):
        jp, solde, hist = 100000.0, 0.0, []
        grilles = [(set(g["nums"]), g["lettre"]) for g in st.session_state.grilles_filtrees] if use_fs else [(set(random.sample(range(1, 26), 10)), random.choice(LETTRES_FDJ)) for _ in range(nb_grilles)]
        p_fr = 1 - ((1 - (1 / TOTAL_COMBOS)) ** affluence)
        for h in HORAIRES_SAMEDI:
            t_nums, t_let = set(random.sample(range(1, 26), 10)), random.choice(LETTRES_FDJ)
            g_h, best, jp_moi = 0.0, 0, False
            for gn, gl in grilles:
                b = len(gn & t_nums)
                best = max(best, b)
                if b == 10:
                    jp_moi = True
                g_h += calculer_gain(b, gl == t_let, jp)
            solde += g_h - (nb_gs * PRIX_GRILLE)
            tombe = jp_moi or (random.random() < p_fr)
            hist.append({"Heure": h, "Jackpot": f"{jp:,.0f} €".replace(",", " "), "Statut": "🏆 Tombé" if tombe else "📈 +100k", "Score max": f"{best}/10", "Gains": f"{g_h:.0f} €", "Solde cumulé": solde})
            jp = 100000.0 if tombe else min(700000.0, jp + 100000.0)
        df_s = pd.DataFrame(hist)
        st.metric("Bilan final à 19h00", f"{solde:+,.0f} €".replace(",", " "))
        st.dataframe(df_s, use_container_width=True, hide_index=True)
        st.line_chart(df_s.set_index("Heure")["Solde cumulé"])
