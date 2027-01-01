import streamlit as st
import math
import random
import zipfile
import io
import pandas as pd

st.set_page_config(page_title="Simulateur Crescendo FDJ", layout="wide")
st.title("🎲 Analyse, Générateur & Historique : Crescendo FDJ")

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

def charger_historique_fdj(uploaded_file):
    raw_bytes = uploaded_file.read()
    if uploaded_file.name.lower().endswith(".zip"):
        with zipfile.ZipFile(io.BytesIO(raw_bytes)) as z:
            csv_names = [f for f in z.namelist() if f.lower().endswith(".csv")]
            if not csv_names:
                return None, "Aucun fichier CSV trouvé dans l'archive ZIP."
            raw_bytes = z.read(csv_names[0])

    df = None
    for enc in ["utf-8", "latin-1", "cp1252"]:
        try:
            df = pd.read_csv(io.BytesIO(raw_bytes), sep=None, engine="python", encoding=enc)
            break
        except Exception:
            continue
    if df is None or df.empty:
        return None, "Impossible de lire le fichier CSV."

    cols_boules = [c for c in df.columns if "boule" in c.lower() or "num" in c.lower()]
    if len(cols_boules) < 10:
        cols_boules = [c for c in df.columns if pd.api.types.is_numeric_dtype(df[c]) and df[c].dropna().between(1, 25).all()]
    if len(cols_boules) < 10:
        return None, "Colonnes des 10 numéros non détectées dans ce fichier."

    cols_boules = cols_boules[:10]
    col_lettre = next((c for c in df.columns if "lettre" in c.lower() or "chance" in c.lower() or "signe" in c.lower()), None)
    if col_lettre is None:
        for c in df.columns:
            vals = set(df[c].dropna().astype(str).str.strip().str.upper().unique())
            if vals and vals.issubset(set(LETTRES_FDJ)):
                col_lettre = c
                break

    tirages = []
    for _, row in df.iterrows():
        try:
            nums = sorted([int(row[c]) for c in cols_boules])
            if len(set(nums)) == 10 and all(1 <= n <= 25 for n in nums):
                let = str(row[col_lettre]).strip().upper() if col_lettre and pd.notna(row[col_lettre]) else ""
                tirages.append({"nums": nums, "lettre": let})
        except Exception:
            continue

    if not tirages:
        return None, "Aucun tirage valide (10 numéros entre 1 et 25) n'a pu être extrait."
    return tirages, None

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

tab_gen, tab_hist, tab1, tab2, tab3 = st.tabs([
    "🎯 Générateur",
    "📂 Historique FDJ",
    "📊 Rangs & Gains",
    "💶 Simulateur Global",
    "📅 Samedi (7 tirages)"
])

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

# === ONGLET 2 : ANALYSE HISTORIQUE FDJ ===
with tab_hist:
    st.subheader("Analyse d'un fichier historique officiel FDJ (.csv ou .zip)")
    st.markdown("Importez le fichier historique téléchargé depuis le site de la FDJ pour analyser les fréquences réelles et tester vos grilles.")
    fichier_fdj = st.file_uploader("Choisir le fichier CSV ou ZIP FDJ", type=["csv", "zip"])

    if fichier_fdj is not None:
        tirages_hist, err = charger_historique_fdj(fichier_fdj)
        if err:
            st.error(err)
        else:
            nb_t = len(tirages_hist)
            freq_nums = {n: 0 for n in range(1, 26)}
            ecart_nums = {n: 0 for n in range(1, 26)}
            trouve_ecart = {n: False for n in range(1, 26)}
            freq_lettres = {l: 0 for l in LETTRES_FDJ}
            sommes_hist = []

            for idx, t in enumerate(tirages_hist):
                sommes_hist.append(sum(t["nums"]))
                if t["lettre"] in freq_lettres:
                    freq_lettres[t["lettre"]] += 1
                for n in t["nums"]:
                    freq_nums[n] += 1
                    if not trouve_ecart[n]:
                        ecart_nums[n] = idx
                        trouve_ecart[n] = True

            for n in range(1, 26):
                if not trouve_ecart[n]:
                    ecart_nums[n] = nb_t

            k1, k2, k3 = st.columns(3)
            k1.metric("Tirages analysés", f"{nb_t:,}".replace(",", " "))
            k2.metric("Somme moyenne réelle", f"{sum(sommes_hist)/nb_t:.1f}", delta="Théorique : 130.0")
            num_top = max(freq_nums, key=freq_nums.get)
            k3.metric("Numéro le plus sorti", f"N° {num_top:02d}", delta=f"{freq_nums[num_top]} sorties ({freq_nums[num_top]/nb_t*100:.1f}%)")

            df_stats = pd.DataFrame([{
                "Numéro": f"{n:02d}",
                "Sorties": freq_nums[n],
                "Fréquence (%)": round((freq_nums[n] / nb_t) * 100, 1),
                "Écart actuel": ecart_nums[n]
            } for n in range(1, 26)])

            col_h1, col_h2 = st.columns([1, 1])
            with col_h1:
                st.markdown("**Tableau détaillé par numéro (cliquez sur une colonne pour trier)**")
                st.dataframe(df_stats, use_container_width=True, hide_index=True)
            with col_h2:
                st.markdown("**Fréquence de sortie des 25 numéros**")
                st.bar_chart(df_stats.set_index("Numéro")["Sorties"])
                if sum(freq_lettres.values()) > 0:
                    st.markdown("**Sorties par lettre (S, A, M, E, D, I)**")
                    st.bar_chart(pd.DataFrame({"Lettre": list(freq_lettres.keys()), "Sorties": list(freq_lettres.values())}).set_index("Lettre"))

            if st.session_state.grilles_filtrees:
                st.markdown("---")
                st.markdown(f"**Test rétroactif de vos {len(st.session_state.grilles_filtrees)} grille(s) générée(s) sur ces {nb_t} tirages réels**")
                if st.button("⏪ Calculer les gains passés de mes grilles", use_container_width=True):
                    mise_h = len(st.session_state.grilles_filtrees) * nb_t * PRIX_GRILLE
                    gains_h = 0.0
                    for t in tirages_hist:
                        t_set = set(t["nums"])
                        for g in st.session_state.grilles_filtrees:
                            gains_h += calculer_gain(len(set(g["nums"]) & t_set), g["lettre"] == t["lettre"], jackpot_fixe)
                    c_r1, c_r2, c_r3 = st.columns(3)
