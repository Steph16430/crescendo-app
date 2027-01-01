import io
import streamlit as st
import random
import pandas as pd
from moteur import *

st.set_page_config(page_title="Simulateur Crescendo FDJ", layout="wide")
st.title("🎲 Analyse, Générateur & Historique : Crescendo FDJ")

for key, val in [("grilles_filtrees", []), ("chauds", []), ("retards", [])]:
    if key not in st.session_state:
        st.session_state[key] = val

st.sidebar.header("⚙️ Paramètres")
nb_grilles = st.sidebar.slider("Grilles jouées / tirage", 1, 50, 5)
nb_simu = st.sidebar.select_slider("Tirages (Simulateur Global)", [100, 1000, 10000, 50000], value=10000)
jackpot_fixe = st.sidebar.select_slider("Jackpot fixe (€)", [100000, 200000, 300000, 400000, 500000, 600000, 700000], value=300000)

if st.session_state.grilles_filtrees:
    st.sidebar.success(f"✅ {len(st.session_state.grilles_filtrees)} grille(s) en mémoire")
    if st.sidebar.button("🗑️ Effacer les grilles"):
        st.session_state.grilles_filtrees = []
        st.rerun()

tab_gen, tab_hist, tab1, tab2, tab3 = st.tabs(["🎯 Générateur", "📂 Historique FDJ", "📊 Rangs & Gains", "💶 Simulateur Global", "📅 Samedi (7 tirages)"])

with tab_gen:
    st.subheader("Générateur de grilles avec filtres statistiques")
    if st.session_state.chauds:
        st.info(f"🔥 **Top 5 Chauds (historique) :** {st.session_state.chauds}  |  ❄️ **Top 5 En retard :** {st.session_state.retards}")
    c1, c2 = st.columns(2)
    with c1:
        pairs_ok = st.multiselect("Numéros PAIRS autorisés", list(range(11)), default=[4, 5, 6])
        petits_ok = st.multiselect("PETITS numéros (1–12) autorisés", list(range(11)), default=[4, 5, 6])
        preset = st.radio("Option Historique FDJ", ["Aucun filtre chaud/retard", "Inclure les 5 numéros CHAUDS", "Inclure les 5 numéros EN RETARD", "Exclure les 5 numéros EN RETARD"], disabled=not bool(st.session_state.chauds))
    with c2:
        somme_ok = st.slider("Somme des 10 numéros (Moyenne = 130)", 55, 205, (110, 150), step=5)
        max_c = st.selectbox("Suite consécutive max", [2, 3, 4, 5, 10], index=1)
        lettre_mode = st.selectbox("Lettre bonus", ["Aléatoire"] + LETTRES_FDJ)
        inclus_perso = st.multiselect("Forcer d'autres numéros (max 10 au total)", list(range(1, 26)))
        exclus_perso = st.multiselect("Exclure des numéros", list(range(1, 26)))

    inclus_tot = set(inclus_perso)
    exclus_tot = set(exclus_perso)
    if preset == "Inclure les 5 numéros CHAUDS": inclus_tot.update(st.session_state.chauds)
    elif preset == "Inclure les 5 numéros EN RETARD": inclus_tot.update(st.session_state.retards)
    elif preset == "Exclure les 5 numéros EN RETARD": exclus_tot.update(st.session_state.retards)

    if st.button("✨ Générer mes grilles", type="primary", use_container_width=True):
        if len(inclus_tot) > 10 or inclus_tot & exclus_tot:
            st.error("Conflit entre les numéros forcés et exclus (ou plus de 10 numéros forcés).")
        elif pairs_ok and petits_ok:
            res = generer_grilles(nb_grilles, pairs_ok, petits_ok, somme_ok, max_c, lettre_mode, inclus_tot, exclus_tot)
            if not res:
                st.warning("Aucune grille trouvée avec cette combinaison de filtres. Élargissez vos plages.")
            else:
                st.session_state.grilles_filtrees = res
                st.rerun()

    if st.session_state.grilles_filtrees:
        df_g = pd.DataFrame([{"Grille": f"#{i}", "Numéros": " - ".join(f"{n:02d}" for n in g["nums"]), "Lettre": g["lettre"], "Pairs/Impairs": f"{g['pairs']}P/{10-g['pairs']}I", "Somme": g["somme"]} for i, g in enumerate(st.session_state.grilles_filtrees, 1)])
        st.dataframe(df_g, use_container_width=True, hide_index=True)

        # --- BOUTONS DE TÉLÉCHARGEMENT CSV & EXCEL ---
        df_export = pd.DataFrame([{"Grille": i, **{f"Boule_{j+1}": n for j, n in enumerate(g["nums"])}, "Lettre": g["lettre"], "Pairs": g["pairs"], "Petits": g["petits"], "Somme": g["somme"]} for i, g in enumerate(st.session_state.grilles_filtrees, 1)])
        col_dl1, col_dl2 = st.columns(2)
        with col_dl1:
            csv_data = df_export.to_csv(index=False, sep=";").encode("utf-8-sig")
            st.download_button("📥 Télécharger en CSV (.csv)", data=csv_data, file_name="grilles_crescendo.csv", mime="text/csv", use_container_width=True)
        with col_dl2:
            buf_xlsx = io.BytesIO()
            with pd.ExcelWriter(buf_xlsx, engine="openpyxl") as writer:
                df_export.to_excel(writer, index=False, sheet_name="Grilles_Crescendo")
            st.download_button("📊 Télécharger en Excel (.xlsx)", data=buf_xlsx.getvalue(), file_name="grilles_crescendo.xlsx", mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet", use_container_width=True)

with tab_hist:
    st.subheader("Analyse d'un fichier historique officiel FDJ (.csv ou .zip)")
    fichier_fdj = st.file_uploader("Choisir le fichier CSV ou ZIP FDJ", type=["csv", "zip"])
    if fichier_fdj is not None:
        tirages_hist, err = charger_historique_fdj(fichier_fdj)
        if err:
            st.error(err)
        else:
            nb_t = len(tirages_hist)
            freq = {n: sum(1 for t in tirages_hist if n in t["nums"]) for n in range(1, 26)}
            ecart = {n: next((i for i, t in enumerate(tirages_hist) if n in t["nums"]), nb_t) for n in range(1, 26)}
            st.session_state.chauds = sorted(sorted(freq, key=freq.get, reverse=True)[:5])
            st.session_state.retards = sorted(sorted(ecart, key=ecart.get, reverse=True)[:5])
            st.success(f"✅ {nb_t} tirages analysés | 🔥 Chauds : {st.session_state.chauds} | ❄️ En retard : {st.session_state.retards}")
            df_s = pd.DataFrame([{"Numéro": f"{n:02d}", "Sorties": freq[n], "Fréquence (%)": round(freq[n]/nb_t*100, 1), "Écart": ecart[n]} for n in range(1, 26)])
            col1, col2 = st.columns(2)
            col1.dataframe(df_s, use_container_width=True, hide_index=True)
            col2.bar_chart(df_s.set_index("Numéro")["Sorties"])
            if st.session_state.grilles_filtrees and st.button("⏪ Calculer les gains réels passés de mes grilles", use_container_width=True):
                mise_h = len(st.session_state.grilles_filtrees) * nb_t * PRIX_GRILLE
                gains_h = sum(t["rapports"].get(get_rang(len(set(g["nums"]) & set(t["nums"])), g["lettre"] == t["lettre"]), 0.0) for t in tirages_hist for g in st.session_state.grilles_filtrees)
                m1, m2, m3 = st.columns(3)
                m1.metric("Mise cumulée", f"{mise_h:,.2f} €".replace(",", " "))
                m2.metric("Gains réels", f"{gains_h:,.2f} €".replace(",", " "))
                m3.metric("Bilan", f"{gains_h - mise_h:+,.2f} €".replace(",", " "))

with tab1:
    st.subheader("Les 10 rangs officiels FDJ (mise : 1 €)")
    rangs = [("Rang 1 (Jackpot)", 10, None, f"{jackpot_fixe:,} €".replace(",", " ")), ("Rang 2", 9, True, "1 000 €"), ("Rang 3", 9, False, "500 €"), ("Rang 4", 8, True, "100 €"), ("Rang 5", 8, False, "50 €"), ("Rang 6", 7, True, "14 €"), ("Rang 7", 7, False, "7 €"), ("Rang 8", 6, True, "2 €"), ("Rang 9", 6, False, "1 €"), ("Rang 10 (Remboursement)", "0 à 5", True, "1 €")]
    rows = []
    for nom, nums, let, gain_txt in rangs:
        p = proba_k(10) if nums == 10 else (sum(proba_k(k) for k in range(6)) / 6 if nums == "0 à 5" else proba_k(nums) * (1/6 if let else 5/6))
        rows.append({"Rang": nom, "Bons numéros": f"{nums}/10", "Lettre": "Indifférent" if let is None else ("Oui" if let else "Non"), "Gain": gain_txt, "1 chance sur": f"{round(1/p):,}".replace(",", " ")})
    st.dataframe(pd.DataFrame(rows), use_container_width=True, hide_index=True)

with tab2:
    use_f = st.checkbox(f"Utiliser mes {len(st.session_state.grilles_filtrees)} grille(s) filtrée(s)", value=True, key="g_chk") if st.session_state.grilles_filtrees else False
    nb_g = len(st.session_state.grilles_filtrees) if use_f else nb_grilles
    mise_tot = nb_g * PRIX_GRILLE * nb_simu
    st.subheader(f"Simulation sur {nb_simu:,} tirages (Mise : {mise_tot:,.0f} €)".replace(",", " "))
    if st.button("🚀 Lancer la simulation", type="primary", use_container_width=True):
        grilles = [(set(g["nums"]), g["lettre"]) for g in st.session_state.grilles_filtrees] if use_f else [(set(random.sample(range(1, 26), 10)), random.choice(LETTRES_FDJ)) for _ in range(nb_grilles)]
        tot_gains, gag = 0.0, 0
        for _ in range(nb_simu):
            t_nums, t_let = set(random.sample(range(1, 26), 10)), random.choice(LETTRES_FDJ)
            for gn, gl in grilles:
                gain = calculer_gain(len(gn & t_nums), gl == t_let, jackpot_fixe)
                if gain > 0:
                    tot_gains += gain
                    gag += 1
        m1, m2, m3 = st.columns(3)
        m1.metric("Mise", f"{mise_tot:,.0f} €".replace(",", " "))
        m2.metric("Gains", f"{tot_gains:,.0f} €".replace(",", " "))
        m3.metric("Bilan Net", f"{tot_gains - mise_tot:+,.0f} €".replace(",", " "), delta=f"TRJ : {(tot_gains/mise_tot)*100:.1f}%")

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
            g_h = sum(calculer_gain(len(gn & t_nums), gl == t_let, jp) for gn, gl in grilles)
