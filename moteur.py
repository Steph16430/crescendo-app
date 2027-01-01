def simuler_samedi(grilles, affluence):
    jp, solde, hist = 100000.0, 0.0, []
    p_fr = 1 - ((1 - (1 / TOTAL_COMBOS)) ** affluence)
    for h in HORAIRES_SAMEDI:
        t_nums, t_let = set(random.sample(range(1, 26), 10)), random.choice(LETTRES_FDJ)
        g_h = sum(calculer_gain(len(gn & t_nums), gl == t_let, jp) for gn, gl in grilles)
        solde += g_h - (len(grilles) * PRIX_GRILLE)
        tombe = (random.random() < p_fr) or any(len(gn & t_nums) == 10 for gn, _ in grilles)
        hist.append({
            "Heure": h,
            "Jackpot": f"{jp:,.0f} €".replace(",", " "),
            "Statut": "🏆 Tombé" if tombe else "📈 +100k",
            "Gains": f"{g_h:.0f} €",
            "Solde cumulé": solde
        })
        jp = 100000.0 if tombe else min(700000.0, jp + 100000.0)
    return hist, solde
