#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
============================================================
  SCRIPT DE DÉTECTION DE FRAUDE — RÉUTILISABLE
============================================================
  Mode d'emploi :
  1. Modifier la section CONFIGURATION ci-dessous
  2. Lancer : python3 lancer_analyse_fraude.py
  3. Le rapport s'ouvre automatiquement dans le navigateur
============================================================
"""

import pandas as pd
import numpy as np
from math import radians, cos, sin, asin, sqrt
import plotly.express as px
import plotly.graph_objects as go
from plotly.subplots import make_subplots
import plotly.io as pio
import folium
from folium.plugins import MarkerCluster
import os
import webbrowser
import sys

# ╔════════════════════════════════════════════════════════════╗
# ║                    CONFIGURATION                          ║
# ║  Modifier uniquement cette section pour chaque analyse    ║
# ╚════════════════════════════════════════════════════════════╝

# Fichier des domiciles géocodés (ne change pas sauf si nouveau personnel)
FICHIER_HOMES = "homes.csv"

# Fichiers d'activité à analyser (ajouter/retirer selon les mois)
FICHIERS_ACTIVITE = [
    {
        "chemin": "/Users/bourtguize/Desktop/dataSuits/FORMATION DATA ANALYST - Septembre 2025/DOSSIER MODULE 6 - Projet final & Prépa pro/Data-projet/temps de service_avril.xlsx",
        "mois": "Avril"
    },
    {
        "chemin": "/Users/bourtguize/Desktop/dataSuits/FORMATION DATA ANALYST - Septembre 2025/DOSSIER MODULE 6 - Projet final & Prépa pro/Data-projet/temps de service_mai.xlsx",
        "mois": "Mai"
    },
    {
        "chemin": "/Users/bourtguize/Desktop/dataSuits/FORMATION DATA ANALYST - Septembre 2025/DOSSIER MODULE 6 - Projet final & Prépa pro/Data-projet/temps de service_juin.xlsx",
        "mois": "Juin"
    },
]

# Seuils de détection
DISTANCE_MAX_METRES = 300   # Distance max au domicile (en mètres)
DUREE_MIN_MINUTES = 10      # Durée minimum pour déclencher une alerte
CODE_TRAVAIL = "AA"         # Code de travail à surveiller (AA = Travail)

# Dossier de sortie (là où seront générés les fichiers)
DOSSIER_SORTIE = os.path.dirname(os.path.abspath(__file__))

# Ouvrir le rapport dans le navigateur automatiquement ?
OUVRIR_NAVIGATEUR = True


# ╔════════════════════════════════════════════════════════════╗
# ║          NE PAS MODIFIER EN DESSOUS DE CETTE LIGNE        ║
# ╚════════════════════════════════════════════════════════════╝

def haversine(lat1, lon1, lat2, lon2):
    """Calcule la distance en mètres entre 2 points GPS"""
    R = 6371000
    lat1, lon1, lat2, lon2 = map(radians, [lat1, lon1, lat2, lon2])
    dlat = lat2 - lat1; dlon = lon2 - lon1
    a = sin(dlat/2)**2 + cos(lat1)*cos(lat2)*sin(dlon/2)**2
    return R * 2 * asin(sqrt(a))

def duree_to_minutes(d):
    """Convertit un objet time en minutes"""
    if pd.isna(d): return 0
    if hasattr(d, 'hour'): return d.hour*60 + d.minute + d.second/60
    return 0

def fig_to_div(fig, div_id):
    """Convertit un graphique Plotly en HTML div"""
    return pio.to_html(fig, full_html=False, include_plotlyjs=False, div_id=div_id)

def print_banner(text):
    print(f"\n{'='*60}")
    print(f"  {text}")
    print(f"{'='*60}")


# ── ÉTAPE 1 : Chargement des données ──────────────────────────
print_banner("ÉTAPE 1 — Chargement des données")

# Vérifier le fichier homes
homes_path = os.path.join(DOSSIER_SORTIE, FICHIER_HOMES)
if not os.path.exists(homes_path):
    print(f"❌ ERREUR : Fichier homes introuvable : {homes_path}")
    print("   Lancez d'abord le géocodage des adresses du personnel.")
    sys.exit(1)

homes = pd.read_csv(homes_path, sep=';')
print(f"  ✅ Homes chargé : {len(homes)} employés")

# Colonnes standard attendues dans les fichiers d'activité
COLS_STANDARD = [
    'Date et heure de début', 'Date et heure de fin', 'Latitude', 'Longitude',
    'Position', 'Véhicule', 'Chauffeur', 'Code de travail', 'Description', 'Durée'
]

# Charger et concaténer les fichiers d'activité
dfs = []
for f in FICHIERS_ACTIVITE:
    if not os.path.exists(f["chemin"]):
        print(f"  ⚠️  Fichier introuvable, ignoré : {f['chemin']}")
        continue
    df = pd.read_excel(f["chemin"])
    df = df[COLS_STANDARD]
    df['Mois'] = f["mois"]
    dfs.append(df)
    print(f"  ✅ {f['mois']} : {len(df):,} lignes — {f['chemin'].split('/')[-1]}")

if not dfs:
    print("❌ ERREUR : Aucun fichier d'activité chargé.")
    sys.exit(1)

activite = pd.concat(dfs, ignore_index=True)
activite['Durée_minutes'] = activite['Durée'].apply(duree_to_minutes)
activite['chauffeur_key'] = activite['Chauffeur'].str.strip().str.upper()
print(f"\n  📊 Total : {len(activite):,} enregistrements | {activite['Chauffeur'].nunique()} chauffeurs")

# Extraire la liste des mois pour le titre
mois_liste = [f["mois"] for f in FICHIERS_ACTIVITE]
mois_texte = ", ".join(mois_liste)


# ── ÉTAPE 2 : Matching domiciles ──────────────────────────────
print_banner("ÉTAPE 2 — Matching domiciles")

homes['nom_complet_key'] = (homes['Prénom'].str.strip().str.upper()+' '+homes['Nom'].str.strip().str.upper()).str.strip()
homes['nom_complet_key2'] = (homes['Nom'].str.strip().str.upper()+' '+homes['Prénom'].str.strip().str.upper()).str.strip()

home_coords = {}
for _, row in homes.iterrows():
    if pd.notna(row['lat_domicile']):
        home_coords[row['nom_complet_key']] = (row['lat_domicile'], row['lon_domicile'])
        home_coords[row['nom_complet_key2']] = (row['lat_domicile'], row['lon_domicile'])

# Gestion des noms spéciaux (ajouter ici si besoin)
home_coords['MATHIAS  SIMON'] = home_coords.get('MATHIAS SIMON', home_coords.get('SIMON MATHIAS', (None,None)))
for k, v in list(home_coords.items()):
    if 'OBLETTE' in k: home_coords['JEAN PASCAL OBLETTE'] = v; break

# Vérifier le matching
chauffeurs = activite['chauffeur_key'].unique()
matched = sum(1 for c in chauffeurs if c in home_coords)
print(f"  Chauffeurs matchés avec un domicile : {matched}/{len(chauffeurs)}")


# ── ÉTAPE 3 : Calcul des distances ────────────────────────────
print_banner("ÉTAPE 3 — Calcul des distances")

distances = []
for _, row in activite.iterrows():
    key = row['chauffeur_key']
    if key in home_coords and home_coords[key][0] is not None:
        distances.append(haversine(row['Latitude'], row['Longitude'], home_coords[key][0], home_coords[key][1]))
    else:
        distances.append(np.nan)
activite['distance_domicile_m'] = distances
print(f"  ✅ Distances calculées pour {activite['distance_domicile_m'].notna().sum():,} enregistrements")


# ── ÉTAPE 4 : Détection de fraude ─────────────────────────────
print_banner("ÉTAPE 4 — Détection de fraude")
print(f"  Critères : Code={CODE_TRAVAIL} + Distance<{DISTANCE_MAX_METRES}m + Durée>{DUREE_MIN_MINUTES}min")

suspects = activite[
    (activite['distance_domicile_m'] < DISTANCE_MAX_METRES) &
    (activite['Durée_minutes'] > DUREE_MIN_MINUTES) &
    (activite['Code de travail'] == CODE_TRAVAIL)
].copy()

print(f"\n  🚨 Alertes détectées : {len(suspects)}")
print(f"  👤 Chauffeurs impliqués : {suspects['Chauffeur'].nunique()}")
print(f"  ⏱  Durée suspecte totale : {suspects['Durée_minutes'].sum():.0f} min ({suspects['Durée_minutes'].sum()/60:.1f}h)")

# Résumé par chauffeur
summary = suspects.groupby('Chauffeur').agg(
    nb_alertes=('distance_domicile_m', 'count'),
    duree_totale_min=('Durée_minutes', 'sum'),
    distance_moy_m=('distance_domicile_m', 'mean'),
    distance_min_m=('distance_domicile_m', 'min'),
    nb_jours=('Date et heure de début', lambda x: x.dt.date.nunique())
).sort_values('nb_alertes', ascending=False).reset_index()
summary['duree_totale_h'] = (summary['duree_totale_min'] / 60).round(2)

print("\n  Récapitulatif :")
for _, r in summary.iterrows():
    print(f"    {r['Chauffeur']:40s} | {int(r['nb_alertes']):3d} alertes | {int(r['duree_totale_min']):5d} min | {r['distance_moy_m']:.0f}m moy")


# ── ÉTAPE 5 : Sauvegarde CSV ──────────────────────────────────
print_banner("ÉTAPE 5 — Sauvegarde des fichiers CSV")

activite.to_csv(os.path.join(DOSSIER_SORTIE, 'activite_enrichie.csv'), index=False, sep=';')
suspects.to_csv(os.path.join(DOSSIER_SORTIE, 'alertes_fraude.csv'), index=False, sep=';')
summary.to_csv(os.path.join(DOSSIER_SORTIE, 'resume_alertes.csv'), index=False, sep=';')
print(f"  ✅ activite_enrichie.csv ({len(activite):,} lignes)")
print(f"  ✅ alertes_fraude.csv ({len(suspects)} alertes)")
print(f"  ✅ resume_alertes.csv ({len(summary)} chauffeurs)")


# ── ÉTAPE 6 : Graphiques ──────────────────────────────────────
print_banner("ÉTAPE 6 — Génération des graphiques")

# Graph 1 : Alertes par chauffeur
fig1 = px.bar(summary.sort_values('nb_alertes'), y='Chauffeur', x='nb_alertes', orientation='h',
              color='duree_totale_h', color_continuous_scale='YlOrRd', text='nb_alertes',
              labels={'nb_alertes': "Nombre d'alertes", 'duree_totale_h': 'Durée totale (h)'},
              title=f"Alertes par chauffeur — Travail à <{DISTANCE_MAX_METRES}m du domicile, durée >{DUREE_MIN_MINUTES}min")
fig1.update_traces(textposition='outside')
fig1.update_layout(height=max(400, len(summary)*35+100), yaxis_title='', margin=dict(l=250))
print("  ✅ Graph 1 — Alertes par chauffeur")

# Graph 2 : Évolution mensuelle
monthly = suspects.groupby('Mois').agg(nb_alertes=('distance_domicile_m','count'), duree_min=('Durée_minutes','sum')).reset_index()
monthly['Mois'] = pd.Categorical(monthly['Mois'], categories=mois_liste, ordered=True)
monthly = monthly.sort_values('Mois')
fig2 = make_subplots(rows=1, cols=2, subplot_titles=("Nombre d'alertes par mois", "Durée suspecte par mois (min)"))
colors = ['#3498db','#e74c3c','#f39c12','#2ecc71','#9b59b6','#1abc9c'][:len(monthly)]
fig2.add_trace(go.Bar(x=monthly['Mois'], y=monthly['nb_alertes'], marker_color=colors,
                       text=monthly['nb_alertes'], textposition='outside', name='Alertes'), row=1, col=1)
fig2.add_trace(go.Bar(x=monthly['Mois'], y=monthly['duree_min'], marker_color=colors,
                       text=monthly['duree_min'].astype(int), textposition='outside', name='Durée'), row=1, col=2)
fig2.update_layout(height=450, showlegend=False, title="Évolution mensuelle des alertes")
print("  ✅ Graph 2 — Évolution mensuelle")

# Graph 3 : Distance vs Durée
fig3 = px.scatter(suspects, x='distance_domicile_m', y='Durée_minutes',
                  color='Chauffeur', size='Durée_minutes',
                  hover_data=['Position', 'Date et heure de début', 'Mois'],
                  title="Distance au domicile vs Durée",
                  labels={'distance_domicile_m': 'Distance (m)', 'Durée_minutes': 'Durée (min)'})
fig3.add_vline(x=150, line_dash="dash", line_color="red", annotation_text="150m")
fig3.update_layout(height=600)
print("  ✅ Graph 3 — Distance vs Durée")

# Graph 4 : Heatmap
suspects['jour_semaine'] = suspects['Date et heure de début'].dt.day_name()
suspects['heure'] = suspects['Date et heure de début'].dt.hour
jours_fr = {'Monday':'Lundi','Tuesday':'Mardi','Wednesday':'Mercredi','Thursday':'Jeudi','Friday':'Vendredi','Saturday':'Samedi','Sunday':'Dimanche'}
hd = suspects.groupby(['jour_semaine','heure']).size().reset_index(name='count')
hd['jour_fr'] = hd['jour_semaine'].map(jours_fr)
hp = hd.pivot_table(index='jour_fr', columns='heure', values='count', fill_value=0)
jours_order = ['Lundi','Mardi','Mercredi','Jeudi','Vendredi','Samedi','Dimanche']
hp = hp.reindex([j for j in jours_order if j in hp.index])
fig4 = px.imshow(hp, color_continuous_scale='YlOrRd', title="Heatmap — Jour x Heure",
                 labels={'x':'Heure','y':'Jour','color':"Nb alertes"})
fig4.update_layout(height=400)
print("  ✅ Graph 4 — Heatmap")

# Graph 5 : Top 5 détail mensuel
top_n = min(5, len(summary))
top5 = summary.head(top_n)['Chauffeur'].values
top5_data = suspects[suspects['Chauffeur'].isin(top5)]
top5_m = top5_data.groupby(['Chauffeur','Mois']).agg(nb_alertes=('distance_domicile_m','count'), duree_min=('Durée_minutes','sum')).reset_index()
fig5 = px.bar(top5_m, x='Chauffeur', y='duree_min', color='Mois', barmode='group', text='nb_alertes',
              color_discrete_sequence=colors,
              title=f"Top {top_n} chauffeurs — Détail mensuel",
              labels={'duree_min':'Durée (min)','Chauffeur':''})
fig5.update_traces(textposition='outside')
fig5.update_layout(height=500)
print("  ✅ Graph 5 — Top chauffeurs détail mensuel")

# Convertir en divs
div1 = fig_to_div(fig1, 'c1')
div2 = fig_to_div(fig2, 'c2')
div3 = fig_to_div(fig3, 'c3')
div4 = fig_to_div(fig4, 'c4')
div5 = fig_to_div(fig5, 'c5')


# ── ÉTAPE 7 : Carte ───────────────────────────────────────────
print_banner("ÉTAPE 7 — Carte interactive")

m = folium.Map(location=[44.0, 2.5], zoom_start=6, tiles='OpenStreetMap')
home_group = folium.FeatureGroup(name='Domiciles', show=True)
chauffeurs_suspects = suspects['chauffeur_key'].unique()
seen = set()
for key in chauffeurs_suspects:
    if key in home_coords and home_coords[key][0] is not None and key not in seen:
        seen.add(key)
        lat, lon = home_coords[key]
        nb = suspects[suspects['chauffeur_key']==key].shape[0]
        folium.Marker(location=[lat, lon], icon=folium.Icon(color='blue', icon='home', prefix='fa'),
                      popup=f"<b>Domicile: {key}</b><br>{nb} alertes", tooltip=f"Domicile: {key} ({nb} alertes)").add_to(home_group)
        folium.Circle(location=[lat, lon], radius=DISTANCE_MAX_METRES, color='orange', fill=True, fill_opacity=0.15, weight=2).add_to(home_group)
home_group.add_to(m)

sc = MarkerCluster(name='Alertes Travail')
for _, row in suspects.iterrows():
    popup = f"""<div style="font-family:Arial;font-size:12px;">
    <b style="color:red;">ALERTE</b><br><b>{row['Chauffeur']}</b><br>
    {str(row['Date et heure de début'])[:16]}<br>{str(row['Position'])[:60]}<br>
    Durée: <b>{row['Durée_minutes']:.0f}min</b> | Dist: <b>{row['distance_domicile_m']:.0f}m</b></div>"""
    folium.CircleMarker(location=[row['Latitude'], row['Longitude']], radius=7,
        color='red', fill=True, fill_color='red', fill_opacity=0.7,
        popup=folium.Popup(popup, max_width=350),
        tooltip=f"{row['Chauffeur']} - {row['Durée_minutes']:.0f}min").add_to(sc)
sc.add_to(m)
folium.LayerControl().add_to(m)
carte_html = m._repr_html_()
print("  ✅ Carte générée")


# ── ÉTAPE 8 : Rapport HTML ────────────────────────────────────
print_banner("ÉTAPE 8 — Assemblage du rapport HTML")

nb_chauffeurs_total = activite['Chauffeur'].nunique()
nb_suspects_count = suspects['Chauffeur'].nunique()

# Tableaux HTML
table_rows = ""
for _, row in summary.iterrows():
    risk_class = "critical" if row['nb_alertes'] >= 5 else ("warning" if row['nb_alertes'] >= 3 else "low")
    risk_label = "Critique" if row['nb_alertes'] >= 5 else ("Élevé" if row['nb_alertes'] >= 3 else "Modéré")
    risk_color = "#e74c3c" if row['nb_alertes'] >= 5 else ("#f39c12" if row['nb_alertes'] >= 3 else "#f1c40f")
    table_rows += f"""<tr class="{risk_class}">
        <td><b>{row['Chauffeur']}</b></td>
        <td class="center">{int(row['nb_alertes'])}</td>
        <td class="center">{int(row['duree_totale_min'])} min ({row['duree_totale_h']:.1f}h)</td>
        <td class="center">{row['distance_moy_m']:.0f} m</td>
        <td class="center">{row['distance_min_m']:.0f} m</td>
        <td class="center">{int(row['nb_jours'])}</td>
        <td class="center"><span style="background:{risk_color};color:white;padding:3px 12px;border-radius:10px;font-size:0.85em;">{risk_label}</span></td>
    </tr>"""

top20 = suspects.nlargest(20, 'Durée_minutes')
detail_rows = ""
for _, row in top20.iterrows():
    detail_rows += f"""<tr>
        <td><b>{row['Chauffeur']}</b></td>
        <td>{str(row['Date et heure de début'])[:16]}</td>
        <td title="{row['Position']}">{str(row['Position'])[:55]}...</td>
        <td class="center"><b>{float(row['Durée_minutes']):.0f} min</b></td>
        <td class="center">{float(row['distance_domicile_m']):.0f} m</td>
        <td class="center">{row['Mois']}</td>
    </tr>"""

attention_items = ""
for _, r in summary.head(3).iterrows():
    attention_items += f"<li><b>{r['Chauffeur']}</b> — {int(r['nb_alertes'])} alertes sur {int(r['nb_jours'])} jours, {int(r['duree_totale_min'])} min ({r['duree_totale_h']:.1f}h). Distance moy: {r['distance_moy_m']:.0f}m.</li>\n"

rapport = f"""<!DOCTYPE html>
<html lang="fr">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Rapport Détection de Fraude — {mois_texte} 2024</title>
    <script src="https://cdn.plot.ly/plotly-2.27.0.min.js"></script>
    <style>
        *{{margin:0;padding:0;box-sizing:border-box}}
        body{{font-family:'Segoe UI',Tahoma,Geneva,Verdana,sans-serif;background:#f0f2f5;color:#2c3e50;line-height:1.6}}
        .header{{background:linear-gradient(135deg,#1a1a2e 0%,#16213e 50%,#0f3460 100%);color:white;padding:40px 60px}}
        .header h1{{font-size:2.2em;margin-bottom:8px}}
        .header .subtitle{{font-size:1.1em;opacity:0.85}}
        .header .date{{font-size:0.9em;opacity:0.6;margin-top:10px}}
        .container{{max-width:1400px;margin:0 auto;padding:30px}}
        .kpi-grid{{display:grid;grid-template-columns:repeat(4,1fr);gap:20px;margin:30px 0}}
        .kpi-card{{background:white;border-radius:12px;padding:25px;text-align:center;box-shadow:0 4px 15px rgba(0,0,0,0.08);border-top:5px solid;transition:transform 0.2s}}
        .kpi-card:hover{{transform:translateY(-3px)}}
        .kpi-card.red{{border-color:#e74c3c}}.kpi-card.orange{{border-color:#f39c12}}
        .kpi-card.blue{{border-color:#3498db}}.kpi-card.green{{border-color:#27ae60}}
        .kpi-value{{font-size:2.8em;font-weight:800;margin:10px 0 5px}}
        .kpi-label{{font-size:0.85em;color:#95a5a6;text-transform:uppercase;letter-spacing:1.5px;font-weight:600}}
        .kpi-sub{{font-size:0.85em;color:#7f8c8d}}
        .kpi-card.red .kpi-value{{color:#e74c3c}}.kpi-card.orange .kpi-value{{color:#e67e22}}
        .kpi-card.blue .kpi-value{{color:#2980b9}}.kpi-card.green .kpi-value{{color:#27ae60}}
        .section{{background:white;border-radius:12px;padding:35px;margin:25px 0;box-shadow:0 4px 15px rgba(0,0,0,0.08)}}
        .section h2{{font-size:1.4em;margin-bottom:20px;color:#1a1a2e;border-bottom:3px solid #3498db;padding-bottom:10px}}
        .methodology{{background:#f8f9fb;border-left:4px solid #3498db;padding:20px 25px;border-radius:0 8px 8px 0;margin:15px 0}}
        .methodology ul{{margin-left:20px}}.methodology li{{margin:6px 0}}
        table{{width:100%;border-collapse:collapse;margin:15px 0;font-size:0.9em}}
        th{{background:#1a1a2e;color:white;padding:12px 15px;text-align:left;font-weight:600}}
        td{{padding:10px 15px;border-bottom:1px solid #ecf0f1}}
        tr:hover{{background:#f8f9fa}}.center{{text-align:center}}
        tr.critical{{background:#fff0f0}}tr.critical:hover{{background:#ffe0e0}}
        tr.warning{{background:#fff8ee}}tr.warning:hover{{background:#fff0dd}}
        .carte-wrapper{{width:100%;height:600px;border-radius:8px;overflow:hidden;border:1px solid #ddd}}
        .alert-box{{background:linear-gradient(135deg,#fff5f5,#ffe8e8);border:2px solid #e74c3c;border-radius:12px;padding:25px;margin:25px 0}}
        .alert-box h3{{color:#c0392b;font-size:1.2em;margin-bottom:12px}}
        .alert-box li{{margin:8px 0}}
        .footer{{text-align:center;padding:30px;color:#95a5a6;font-size:0.85em;margin-top:40px;border-top:1px solid #ecf0f1}}
        @media(max-width:768px){{.kpi-grid{{grid-template-columns:repeat(2,1fr)}}.header{{padding:20px}}.header h1{{font-size:1.5em}}}}
    </style>
</head>
<body>
<div class="header">
    <h1>Rapport de Détection de Fraude</h1>
    <div class="subtitle">Analyse des positions de travail déclaré à proximité du domicile — {mois_texte} 2024</div>
    <div class="date">Généré le {pd.Timestamp.now().strftime('%d/%m/%Y à %H:%M')} | Géocodage : API Adresse data.gouv.fr</div>
</div>
<div class="container">
    <div class="kpi-grid">
        <div class="kpi-card red"><div class="kpi-label">Alertes détectées</div><div class="kpi-value">{len(suspects)}</div><div class="kpi-sub">positions suspectes</div></div>
        <div class="kpi-card orange"><div class="kpi-label">Chauffeurs impliqués</div><div class="kpi-value">{nb_suspects_count}</div><div class="kpi-sub">sur {nb_chauffeurs_total} analysés ({nb_suspects_count/nb_chauffeurs_total*100:.0f}%)</div></div>
        <div class="kpi-card blue"><div class="kpi-label">Durée suspecte</div><div class="kpi-value">{suspects['Durée_minutes'].sum()/60:.1f}h</div><div class="kpi-sub">{int(suspects['Durée_minutes'].sum())} min de travail déclaré à domicile</div></div>
        <div class="kpi-card green"><div class="kpi-label">Base analysée</div><div class="kpi-value">{len(activite):,}</div><div class="kpi-sub">enregistrements GPS ({mois_texte})</div></div>
    </div>
    <div class="section">
        <h2>Méthodologie</h2>
        <div class="methodology">
            <p><b>Objectif :</b> Identifier les enregistrements où un chauffeur déclare du <b>temps de travail (Code {CODE_TRAVAIL})</b> alors que son véhicule est à proximité de son domicile.</p>
            <h3 style="margin-top:15px;">Critères :</h3>
            <ul>
                <li><b>Code de travail = {CODE_TRAVAIL}</b> (Travail uniquement)</li>
                <li><b>Distance domicile &lt; {DISTANCE_MAX_METRES} m</b></li>
                <li><b>Durée &gt; {DUREE_MIN_MINUTES} min</b></li>
            </ul>
        </div>
    </div>
    <div class="section">
        <h2>Récapitulatif par chauffeur</h2>
        <table><thead><tr><th>Chauffeur</th><th class="center">Alertes</th><th class="center">Durée</th><th class="center">Dist. moy.</th><th class="center">Dist. min.</th><th class="center">Jours</th><th class="center">Niveau</th></tr></thead>
        <tbody>{table_rows}</tbody></table>
    </div>
    <div class="section"><h2>Alertes par chauffeur</h2>{div1}</div>
    <div class="section"><h2>Évolution mensuelle</h2>{div2}</div>
    <div class="section"><h2>Distance vs Durée</h2><p style="color:#7f8c8d;margin-bottom:10px;">Chaque point = 1 alerte.</p>{div3}</div>
    <div class="section"><h2>Heatmap Jour x Heure</h2>{div4}</div>
    <div class="section"><h2>Top chauffeurs — Détail mensuel</h2>{div5}</div>
    <div class="section"><h2>Carte interactive</h2>
        <p style="color:#7f8c8d;margin-bottom:10px;">Bleu = domiciles | Rouge = alertes | Cercles = zone {DISTANCE_MAX_METRES}m</p>
        <div class="carte-wrapper">{carte_html}</div>
    </div>
    <div class="section"><h2>Top 20 alertes les plus longues</h2>
        <table><thead><tr><th>Chauffeur</th><th>Date/Heure</th><th>Position</th><th class="center">Durée</th><th class="center">Distance</th><th class="center">Mois</th></tr></thead>
        <tbody>{detail_rows}</tbody></table>
    </div>
    <div class="alert-box"><h3>Points d'attention</h3><ul style="margin:10px 20px;">{attention_items}</ul></div>
</div>
<div class="footer">Rapport de détection de fraude — {mois_texte} 2024<br>
Critères : Code {CODE_TRAVAIL} + Distance &lt; {DISTANCE_MAX_METRES}m + Durée &gt; {DUREE_MIN_MINUTES} min</div>
</body></html>"""

output_file = os.path.join(DOSSIER_SORTIE, 'rapport_fraude_complet.html')
with open(output_file, 'w', encoding='utf-8') as f:
    f.write(rapport)

size = os.path.getsize(output_file) / (1024*1024)
print(f"  ✅ rapport_fraude_complet.html ({size:.1f} Mo)")


# ── TERMINÉ ───────────────────────────────────────────────────
print_banner("TERMINÉ")
print(f"  📊 {len(suspects)} alertes détectées sur {nb_suspects_count} chauffeurs")
print(f"  ⏱  {suspects['Durée_minutes'].sum()/60:.1f}h de travail suspect")
print(f"  📁 Fichiers dans : {DOSSIER_SORTIE}")
print(f"  🌐 Rapport : rapport_fraude_complet.html")

if OUVRIR_NAVIGATEUR:
    webbrowser.open(f"file://{output_file}")
    print(f"  🖥  Rapport ouvert dans le navigateur")
