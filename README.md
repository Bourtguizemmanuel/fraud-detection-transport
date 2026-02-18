# 🚍 Analyse des Performances Opérationnelles et Stress Mécanique

<div align="center">

![Python](https://img.shields.io/badge/Python-3776AB?style=for-the-badge&logo=python&logoColor=white)
![Pandas](https://img.shields.io/badge/Pandas-150458?style=for-the-badge&logo=pandas&logoColor=white)
![Power BI](https://img.shields.io/badge/Power_BI-F2C811?style=for-the-badge&logo=powerbi&logoColor=black)
![Jupyter](https://img.shields.io/badge/Jupyter-F37626?style=for-the-badge&logo=jupyter&logoColor=white)

### 📊 Système d'analyse et de catégorisation des conducteurs par niveau de stress mécanique

</div>

---

## 🎯 Objectifs du Projet

<table>
<tr>
<td width="50%">

### 📈 KPI Métiers
Créer les indicateurs clés de performance nécessaires à l'analyse de la performance opérationnelle du parc de véhicules

</td>
<td width="50%">

### ⚙️ Catégorisation
Classifier les conducteurs par niveau de stress mécanique généré sur le matériel roulant

</td>
</tr>
</table>

---

## 🛠️ Technologies Utilisées

```python
├── 🐍 Python
│   ├── 📊 Pandas          # Manipulation et analyse de données
│   ├── 📉 Matplotlib      # Visualisations graphiques
│   ├── 🎨 Seaborn        # Visualisations statistiques avancées
│   └── 🔢 NumPy          # Calculs numériques
│
└── 📊 Power BI            # Tableaux de bord interactifs
```

---

## 📚 Contenu du Projet

### 📓 Notebook 1 : Analyse des Trajets
```
📁 Analyse_Trajets.ipynb
└── 🎯 Objectif : Calculer le nombre de trajets réalisés par moyen/jour
    ├── 📊 Visualisations temporelles
    ├── 📈 Tendances et patterns
    └── 🔍 Analyse comparative par véhicule
```

### 📓 Notebook 2 : Score de Stress Mécanique
```
📁 Score_Stress_Mecanique.ipynb
└── 🎯 Objectif : Calculer un score de stress mécanique par conducteur
    ├── 🚗 Analyse comportement de conduite
    ├── ⚠️ Identification des événements critiques
    ├── 📊 Score global par conducteur
    └── 🏆 Classement et catégorisation
```

---

## 📊 Indicateurs Clés (KPI)

<table>
<tr>
<th>KPI</th>
<th>Description</th>
<th>Métrique</th>
</tr>
<tr>
<td>🚦 Trajets/Jour</td>
<td>Nombre moyen de trajets par véhicule</td>
<td>Moyenne, Min, Max</td>
</tr>
<tr>
<td>⚡ Score Stress</td>
<td>Niveau de stress mécanique généré</td>
<td>0-100 (échelle)</td>
</tr>
<tr>
<td>🔧 Événements Critiques</td>
<td>Freinages brusques, accélérations</td>
<td>Fréquence/100km</td>
</tr>
<tr>
<td>⚙️ Usure Matériel</td>
<td>Impact estimé sur le matériel</td>
<td>Indice composite</td>
</tr>
</table>

---

## 🚀 Démarrage Rapide

### 📋 Prérequis

```bash
Python 3.8+
Jupyter Notebook
Power BI Desktop
```

### 💾 Installation

```bash
# 1. Cloner le repository
git clone [url-du-repo]

# 2. Accéder au dossier
cd analyse-performances-operationnelles

# 3. Installer les dépendances
pip install -r requirements.txt

# 4. Lancer Jupyter
jupyter notebook
```

### 📦 Dépendances

```python
pandas>=1.5.0
numpy>=1.23.0
matplotlib>=3.6.0
seaborn>=0.12.0
jupyter>=1.0.0
```

---

## 📂 Structure du Projet

```
📦 Analyse-Performances-Operationnelles/
┣ 📂 data/
┃ ┣ 📄 trajets_raw.csv
┃ ┣ 📄 comportement_conduite.csv
┃ └ 📄 vehicules_metadata.csv
┣ 📂 notebooks/
┃ ┣ 📓 01_Analyse_Trajets.ipynb
┃ ┗ 📓 02_Score_Stress_Mecanique.ipynb
┣ 📂 dashboards/
┃ └ 📊 Dashboard_Performance.pbix
┣ 📂 src/
┃ ┣ 🐍 data_processing.py
┃ ┣ 🐍 stress_calculator.py
┃ └ 🐍 visualizations.py
┣ 📂 outputs/
┃ ┣ 📊 graphs/
┃ └ 📄 reports/
┣ 📄 requirements.txt
└ 📄 README.md
```

---

## 📈 Exemples de Visualisations

### 🎯 Catégorisation des Conducteurs

```
┌─────────────────────────────────────┐
│  Niveau de Stress Mécanique         │
├─────────────────────────────────────┤
│  🟢 Faible    (0-30)   : 45%        │
│  🟡 Modéré    (31-60)  : 35%        │
│  🟠 Élevé     (61-80)  : 15%        │
│  🔴 Critique  (81-100) : 5%         │
└─────────────────────────────────────┘
```

### 📊 Métriques de Performance

- **Trajets quotidiens** : Distribution et tendances
- **Événements de conduite** : Heatmaps par conducteur
- **Scores comparatifs** : Rankings et benchmarks
- **Évolution temporelle** : Suivi des améliorations

---

## 🔍 Méthodologie de Calcul du Score

Le score de stress mécanique est calculé selon la formule :

```python
Score = (
    w1 * freinages_brusques +
    w2 * accelerations_brutales +
    w3 * vitesse_excessive +
    w4 * virages_serres +
    w5 * ralenti_prolonge
) / facteur_normalisation
```

**Coefficients de pondération** :
- w1 = 0.30 (Freinages)
- w2 = 0.25 (Accélérations)
- w3 = 0.20 (Vitesse)
- w4 = 0.15 (Virages)
- w5 = 0.10 (Ralenti)

---

## 📊 Dashboard Power BI

Le tableau de bord Power BI inclut :

✅ **Vue d'ensemble** : KPI globaux et tendances  
✅ **Analyse par conducteur** : Scores individuels et classement  
✅ **Analyse par véhicule** : Performance du parc  
✅ **Analyse temporelle** : Évolutions et saisonnalité  
✅ **Alertes** : Conducteurs à risque élevé  

---

## 🎓 Insights et Recommandations

### 📌 Utilisation du Score

- **🎯 Formation** : Identifier les conducteurs nécessitant un accompagnement
- **💰 Maintenance** : Prioriser l'entretien des véhicules fortement sollicités
- **📈 Performance** : Suivre l'amélioration des pratiques de conduite
- **💡 Optimisation** : Réduire les coûts de maintenance préventive

---

## 👥 Contributeurs

Développé pour l'optimisation de la gestion de flotte et la réduction de l'usure mécanique.

---

## 📝 License

Ce projet est sous licence MIT - voir le fichier [LICENSE](LICENSE) pour plus de détails.

---

<div align="center">

### 🌟 N'hésitez pas à star le projet si vous le trouvez utile !

**Fait avec ❤️ pour l'optimisation des performances opérationnelles**

</div>
