import math, random, zipfile, io
import pandas as pd

TOTAL_NUMS, DRAWN_NUMS, PRIX_GRILLE = 25, 10, 1.0
LETTRES_FDJ = ["S", "A", "M", "E", "D", "I"]
TOTAL_COMBOS = math.comb(TOTAL_NUMS, DRAWN_NUMS)
HORAIRES_SAMEDI = ["13h00", "14h00", "15h00", "16h00", "17h00", "18h00", "19h00"]
GAINS_FIXES = {(9, True): 1000.0, (9, False): 500.0, (8, True): 100.0, (8, False): 50.0, (7, True): 14.0, (7, False): 7.0, (6, True): 2.0, (6, False): 1.0}

def get_rang(bons, lettre_ok):
    if bons == 10: return 1
    if bons == 9: return 2 if lettre_ok else 3
    if bons == 8: return 4 if lettre_ok else 5
    if bons == 7: return 6 if lettre_ok else 7
    if bons == 6: return 8 if lettre_ok else 9
    return 10 if lettre_ok else 0

def calculer_gain(bons, lettre_ok, jackpot):
    if bons == 10: return float(jackpot)
    if bons >= 6: return GAINS_FIXES[(bons, lettre_ok)]
    return 1.0 if lettre_ok else 0.0

def proba_k(k):
    return (math.comb(DRAWN_NUMS, k) * math.comb(TOTAL_NUMS - DRAWN_NUMS, DRAWN_NUMS - k)) / TOTAL_COMBOS

def max_consecutifs(g):
    m = c = 1
    for i in range(1, len(g)):
        c = c + 1 if g[i] == g[i - 1] + 1 else 1
        m = max(m, c)
    return m

def generer_grilles(nb, pairs_ok, petits_ok, somme_ok, max_c, lettre_mode, inclus=None, exclus=None):
    inclus, exclus = set(inclus or []), set(exclus or [])
    pool = [n for n in range(1, 26) if n not in exclus and n not in inclus]
    a_tirer = 10 - len(inclus)
    if a_tirer < 0 or len(pool) < a_tirer:
        return []
    res, essais = [], 0
    while len(res) < nb and essais < nb * 8000:
        essais += 1
        cand = sorted(list(inclus) + random.sample(pool, a_tirer))
        nb_p = sum(1 for n in cand if n % 2 == 0)
        nb_pet = sum(1 for n in cand if n <= 12)
        som = sum(cand)
        if nb_p not in pairs_ok or nb_pet not in petits_ok: continue
        if not (somme_ok[0] <= som <= somme_ok[1]) or max_consecutifs(cand) > max_c: continue
        if any(g["nums"] == cand for g in res): continue
        let = random.choice(LETTRES_FDJ) if lettre_mode == "Aléatoire" else lettre_mode
        res.append({"nums": cand, "lettre": let, "pairs": nb_p, "petits": nb_pet, "somme": som})
    return res

def charger_historique_fdj(uploaded_file):
    raw_bytes = uploaded_file.read()
    if uploaded_file.name.lower().endswith(".zip"):
        with zipfile.ZipFile(io.BytesIO(raw_bytes)) as z:
            csv_names = [f for f in z.namelist() if f.lower().endswith(".csv")]
            if not csv_names: return None, "Aucun fichier CSV dans le ZIP."
            raw_bytes = z.read(csv_names[0])
    df = None
    for enc in ["utf-8", "latin-1", "cp1252"]:
        try:
            df = pd.read_csv(io.BytesIO(raw_bytes), sep=";", encoding=enc, index_col=False)
            break
        except Exception: continue
    if df is None or df.empty: return None, "Impossible de lire le fichier."
    df.columns = [str(c).strip().lower() for c in df.columns]
    cols_b = [f"boule{i}" for i in range(1, 11) if f"boule{i}" in df.columns]
    if len(cols_b) < 10: return None, "Colonnes boule1..boule10 introuvables."
    tirages = []
    for _, row in df.iterrows():
        try:
            nums = sorted([int(float(row[c])) for c in cols_b])
            if len(set(nums)) == 10 and all(1 <= n <= 25 for n in nums):
                let = str(row["lettre"]).strip().upper() if "lettre" in df.columns and pd.notna(row["lettre"]) else ""
                raps = {r: float(str(row[f"rapport_du_rang{r}"]).replace(",", ".").strip()) for r in range(1, 11) if f"rapport_du_rang{r}" in df.columns and pd.notna(row[f"rapport_du_rang{r}"])}
                tirages.append({"date": str(row.get("date_de_tirage", "")).strip(), "heure": str(row.get("heure_de_tirage", "")).strip(), "nums": nums, "lettre": let, "rapports": raps})
        except Exception: continue
    return (tirages, None) if tirages else (None, "Aucun tirage valide extrait.")

def simuler_samedi(grilles, affluence):
    jp, solde, hist = 100000.0, 0.0, []
    p_fr = 1 - ((1 - (1 / TOTAL_COMBOS)) ** affluence)
    for h in HORAIRES_SAMEDI:
        t_nums, t_let = set(random.sample(range(1, 26), 10)), random.choice(LETTRES_FDJ)
        g_h = sum(calculer_gain(len(gn & t_nums), gl == t_let, jp) for gn, gl in grilles)
        solde += g_h - (len(grilles) * PRIX_GRILLE)
        tombe = (random.random() < p_fr) or any(len(gn & t_nums) == 10 for gn, _ in grilles)
        hist.append({"Heure": h, "Jackpot": f"{jp:,.0f} €".replace(",", " "), "Statut": "🏆 Tombé" if tombe else "📈 +100k", "Gains": f"{g_h:.0f} €", "Solde cumulé": solde})
        jp = 100000.0 if tombe else min(700000.0, jp + 100000.0)
    return hist, solde
