from pathlib import Path
from textwrap import wrap
import matplotlib.pyplot as plt
from matplotlib.backends.backend_pdf import PdfPages
from matplotlib.patches import FancyBboxPatch, FancyArrowPatch

OUT = Path('docs/omar_ml_defense_guide.pdf')
OUT.parent.mkdir(parents=True, exist_ok=True)

NAVY = '#17324D'
BLUE = '#2878A8'
TEAL = '#168A87'
ORANGE = '#D77A32'
RED = '#B94A48'
GREEN = '#39805A'
INK = '#1F2933'
MUTED = '#52606D'
PALE = '#F3F7FA'

plt.rcParams['font.family'] = 'DejaVu Sans'
plt.rcParams['axes.titleweight'] = 'bold'


def page(title, subtitle=None):
    fig = plt.figure(figsize=(11.69, 8.27), facecolor='white')
    fig.text(0.06, 0.93, title, fontsize=24, color=NAVY, weight='bold')
    if subtitle:
        fig.text(0.06, 0.885, subtitle, fontsize=11, color=MUTED)
    fig.text(0.06, 0.035, 'FormTrust Auditor — Partie ML / Data — Guide de soutenance', fontsize=8, color=MUTED)
    return fig


def text_block(fig, x, y, text, width=92, size=11, color=INK, leading=1.35, weight='normal'):
    lines = []
    for para in text.split('\n'):
        lines.extend(wrap(para, width=width) if para else [''])
    fig.text(x, y, '\n'.join(lines), fontsize=size, color=color, va='top', linespacing=leading, weight=weight)
    return y - 0.035 * len(lines) * leading


def box(ax, x, y, w, h, label, color=BLUE, subtitle=None, text_color='white'):
    patch = FancyBboxPatch((x, y), w, h, boxstyle='round,pad=0.012,rounding_size=0.02',
                           facecolor=color, edgecolor=color, linewidth=1.2)
    ax.add_patch(patch)
    ax.text(x+w/2, y+h*0.60, label, ha='center', va='center', color=text_color, fontsize=11, weight='bold')
    if subtitle:
        ax.text(x+w/2, y+h*0.27, subtitle, ha='center', va='center', color=text_color, fontsize=8)


def arrow(ax, x1, y1, x2, y2, color=MUTED):
    ax.add_patch(FancyArrowPatch((x1, y1), (x2, y2), arrowstyle='-|>', mutation_scale=14,
                                 linewidth=1.5, color=color))

with PdfPages(OUT) as pdf:
    # 1 cover
    fig = page('FormTrust Auditor', 'Guide de soutenance — génération des données, features et pipeline ML')
    fig.text(0.08, 0.70, 'Détection et qualification des soumissions suspectes', fontsize=27, color=TEAL, weight='bold')
    fig.text(0.08, 0.62, 'Partie réalisée : Data Generation & Machine Learning', fontsize=17, color=NAVY)
    text_block(fig, 0.08, 0.49, 'Objectif : ne pas seulement répondre « suspect ou légitime ? », mais aussi expliquer le type de suspicion détecté : doublon, bot ou fausses données.', width=75, size=14, color=INK)
    fig.text(0.08, 0.20, 'À retenir à l’oral\n1. Les données sont préparées et transformées en signaux mesurables.\n2. Deux modèles LightGBM sont utilisés en cascade.\n3. La sortie combine décision, score, raison et explication en français.', fontsize=14, color=NAVY, linespacing=1.5)
    pdf.savefig(fig, bbox_inches='tight'); plt.close(fig)

    # 2 scope and structure
    fig = page('1. Périmètre de ma partie', 'Ce que le composant ML reçoit, produit et transmet au reste de l’équipe')
    text_block(fig, 0.07, 0.82, 'Ma partie transforme des soumissions de formulaires en prédictions exploitables par le backend et le frontend. Le système est conçu pour être reproductible, explicable et compatible avec le contrat JSON de l’équipe.', width=88, size=12)
    ax = fig.add_axes([0.07, 0.17, 0.86, 0.52]); ax.set_xlim(0, 1); ax.set_ylim(0, 1); ax.axis('off')
    box(ax, .02, .36, .18, .22, 'CSV', '#5B7185', 'soumissions')
    box(ax, .27, .36, .18, .22, 'Feature\nengineering', BLUE, 'signaux numériques')
    box(ax, .52, .58, .19, .22, 'Modèle 1', TEAL, 'légitime / suspect')
    box(ax, .52, .14, .19, .22, 'Modèle 2', ORANGE, 'raison du suspect')
    box(ax, .79, .36, .19, .22, 'JSON', NAVY, 'API / interface')
    arrow(ax, .20, .47, .27, .47); arrow(ax, .45, .50, .52, .68); arrow(ax, .45, .44, .52, .26)
    arrow(ax, .71, .68, .79, .50); arrow(ax, .71, .26, .79, .44)
    ax.text(.62, .49, 'si suspect', ha='center', va='center', fontsize=9, color=RED, weight='bold')
    text_block(fig, 0.08, 0.13, 'Fichiers principaux : scripts/data/generate_synthetic_data.py, scripts/ml/feature_engineering.py et scripts/ml/train_lightgbm.py.', width=100, size=10, color=MUTED)
    pdf.savefig(fig, bbox_inches='tight'); plt.close(fig)

    # 3 repo structure
    fig = page('2. Structure du projet', 'Séparation claire entre données, code ML, modèles, résultats et documentation')
    ax = fig.add_axes([0.08, 0.12, .84, .75]); ax.axis('off'); ax.set_xlim(0,1); ax.set_ylim(0,1)
    folders = [
        ('.', .05, .74, NAVY, 'racine du projet'),
        ('data/synthetic/', .30, .74, BLUE, 'datasets et features'),
        ('scripts/data/', .55, .74, TEAL, 'génération'),
        ('scripts/ml/', .05, .43, ORANGE, 'extraction + entraînement'),
        ('models/', .30, .43, GREEN, 'modèles persistés'),
        ('results/outputs/', .55, .43, RED, 'prédictions + SHAP'),
        ('docs/', .80, .43, '#6B5B95', 'documentation'),
    ]
    for label,x,y,c,sub in folders: box(ax,x,y,.18,.15,label,c,sub)
    arrow(ax,.23,.81,.30,.81); arrow(ax,.23,.81,.55,.81); arrow(ax,.14,.74,.14,.58)
    arrow(ax,.39,.74,.39,.58); arrow(ax,.64,.74,.64,.58); arrow(ax,.73,.50,.80,.50)
    text_block(fig, .09, .32, 'La structure permet de relancer chaque étape indépendamment : on peut régénérer les données, recalculer les features, réentraîner les modèles et contrôler les sorties.', width=92, size=12)
    pdf.savefig(fig, bbox_inches='tight'); plt.close(fig)

    # 4 data
    fig = page('3. Données synthétiques', 'Pourquoi les créer et quelles classes représentent-elles ?')
    text_block(fig, .07, .82, 'En attendant un jeu réel partagé par le backend, un générateur reproductible produit des exemples français. Une graine aléatoire fixe (42) rend les résultats comparables entre deux exécutions.', width=92, size=12)
    ax = fig.add_axes([.10,.22,.80,.48]); ax.axis('off'); ax.set_xlim(0,1); ax.set_ylim(0,1)
    data=[('legitimate','50','soumission normale',GREEN),('duplicate','10','profil / identité répétée',ORANGE),('bot','5','remplissage automatisé',RED),('fake_data','5','données incohérentes', '#6B5B95')]
    for i,(a,b,c,col) in enumerate(data):
        x=.03+i*.245; box(ax,x,.38,.20,.28,a,col,b); ax.text(x+.10,.27,'exemples',ha='center',fontsize=9,color=MUTED)
    text_block(fig,.09,.16,'Total actuel : 70 soumissions. Limite importante : ce volume est suffisant pour valider le pipeline, mais trop petit pour conclure sur une performance de production. Le prochain jalon est un dataset de 500 lignes ou plus.',width=92,size=11,color=INK)
    pdf.savefig(fig, bbox_inches='tight'); plt.close(fig)

    # 5 features
    fig = page('4. Feature engineering', 'Transformer des champs bruts en indicateurs compréhensibles par le modèle')
    text_block(fig,.07,.83,'Un modèle ne lit pas directement « un email » ou « un message ». Nous calculons des variables numériques qui capturent la validité, la complexité du texte, le comportement et les signaux de duplication.',width=92,size=12)
    rows=[('Validité','email_valid_format, email_junk, phone_valid_format, postcode_valid','Le champ respecte-t-il les règles attendues ?'),('Texte','entropy_nom, entropy_email, entropy_message','Le texte est-il varié ou artificiel ?'),('Répétition','repeated_chars_nom/email/message','Y a-t-il une répétition anormale ?'),('Comportement','fill_time_fast, fill_time_very_fast','Le formulaire est-il rempli trop vite ?'),('Duplication','email_domain_count, postcode_match_ratio','Y a-t-il des ressemblances ou regroupements ?')]
    y=.66
    for title,features,meaning in rows:
        fig.text(.09,y,title,fontsize=12,color=NAVY,weight='bold'); fig.text(.25,y,features,fontsize=10,color=TEAL); fig.text(.25,y-.027,meaning,fontsize=9,color=MUTED); y-=.105
    text_block(fig,.09,.14,'Exemple : une durée très courte + un message vide + un user-agent atypique constituent des signaux utiles pour la classe bot. La feature engineering rend ces signaux mesurables et répétables.',width=90,size=11)
    pdf.savefig(fig,bbox_inches='tight'); plt.close(fig)

    # 6 architecture
    fig = page('5. Architecture du modèle : classification hiérarchique', 'Une décision en deux niveaux, adaptée au besoin métier')
    ax=fig.add_axes([.08,.16,.84,.68]); ax.axis('off'); ax.set_xlim(0,1); ax.set_ylim(0,1)
    box(ax,.02,.40,.20,.20,'Features',BLUE,'15 variables')
    box(ax,.35,.62,.24,.20,'Niveau 1',TEAL,'binaire')
    box(ax,.35,.18,.24,.20,'Niveau 2',ORANGE,'multiclasse')
    box(ax,.72,.62,.22,.20,'LEGITIMATE',GREEN,'classe finale')
    box(ax,.72,.18,.24,.20,'SUSPICIOUS',RED,'+ raison')
    arrow(ax,.22,.50,.35,.72); arrow(ax,.22,.50,.35,.28); arrow(ax,.59,.72,.72,.72); arrow(ax,.59,.28,.72,.28)
    ax.text(.47,.52,'décision',ha='center',fontsize=10,color=MUTED)
    ax.text(.84,.10,'Puis : duplicate / bot / fake_data',ha='center',fontsize=10,color=ORANGE,weight='bold')
    text_block(fig,.09,.11,'Pourquoi cette architecture ? Le premier modèle répond à la question principale : faut-il alerter ? Le second ne s’active que pour les alertes et apporte une catégorie métier. Cela évite de mélanger directement une classe légitime avec plusieurs types de suspicion.',width=92,size=11)
    pdf.savefig(fig,bbox_inches='tight'); plt.close(fig)

    # 7 model choice
    fig=page('6. Pourquoi LightGBM ?', 'Choix technique pour des données tabulaires et hétérogènes')
    points=[('Adapté aux données tabulaires','Les features sont des colonnes numériques issues de règles, textes et comportements.'),('Rapide et compact','Le gradient boosting sur arbres donne de bonnes performances sans réseau profond lourd.'),('Gère les relations non linéaires','Un seuil ou une combinaison de signaux peut être appris : durée courte ET texte répétitif.'),('Interprétable','Les importances de variables et SHAP aident à justifier une alerte devant l’équipe et le jury.'),('Deux objectifs compatibles','LightGBM entraîne un modèle binaire puis un modèle multiclass avec les mêmes features.')]
    y=.80
    for title,desc in points:
        fig.text(.10,y,'• '+title,fontsize=13,color=NAVY,weight='bold'); fig.text(.13,y-.035,' '.join(wrap(desc,100)),fontsize=10,color=INK); y-=.125
    text_block(fig,.10,.15,'Ce choix ne signifie pas que LightGBM est toujours le meilleur modèle. Il est un choix pragmatique pour le prototype : rapide à entraîner, performant sur les tableaux et explicable. Une comparaison XGBoost/CatBoost ou une recherche d’hyperparamètres pourra être ajoutée après obtention de données réelles.',width=90,size=11,color=MUTED)
    pdf.savefig(fig,bbox_inches='tight'); plt.close(fig)

    # 8 workflow
    fig=page('7. Workflow complet d’entraînement', 'De la donnée brute jusqu’aux artefacts utilisables')
    ax=fig.add_axes([.06,.22,.88,.48]); ax.axis('off'); ax.set_xlim(0,1); ax.set_ylim(0,1)
    labels=[('1','Générer','CSV'),('2','Extraire','features'),('3','Séparer','train / val / test'),('4','Entraîner','2 LightGBM'),('5','Évaluer','métriques'),('6','Expliquer','SHAP + raisons'),('7','Sauver','modèles + JSON')]
    for i,(n,a,b) in enumerate(labels):
        x=.01+i*.14; box(ax,x,.38,.115,.25,n, NAVY, a+'\n'+b)
        if i<6: arrow(ax,x+.115,.505,x+.14,.505)
    text_block(fig,.08,.15,'Le jeu de test reste séparé de l’entraînement. Le split est stratifié sur legitimate/suspicious afin de conserver les proportions de classes. Les résultats actuels sont des résultats de validation du pipeline, pas une garantie de production.',width=95,size=11)
    pdf.savefig(fig,bbox_inches='tight'); plt.close(fig)

    # 9 inference
    fig=page('8. Workflow d’une prédiction', 'Ce qui se passe lorsqu’une nouvelle soumission arrive')
    ax=fig.add_axes([.07,.20,.86,.56]); ax.axis('off'); ax.set_xlim(0,1); ax.set_ylim(0,1)
    steps=[('Soumission','nom, email, message,\ndurée, adresse'),('Features','mêmes transformations\nqu’à l’entraînement'),('Binaire','P(suspicious)'),('Si suspect','P(duplicate/bot/\nfake_data)'),('Réponse','score + reason +\nphrases françaises')]
    cols=[BLUE,TEAL,NAVY,ORANGE,RED]
    for i,((a,b),c) in enumerate(zip(steps,cols)):
        x=.01+i*.195; box(ax,x,.40,.16,.25,a,c,b)
        if i<4: arrow(ax,x+.16,.525,x+.195,.525)
    text_block(fig,.09,.12,'Le score publié est la probabilité suspicious × 100. La raison est calculée uniquement après la décision suspicious. Pour legitimate, la sortie indique qu’aucune anomalie majeure n’a été détectée.',width=92,size=11)
    pdf.savefig(fig,bbox_inches='tight'); plt.close(fig)

    # 10 output
    fig=page('9. Format de sortie et explicabilité', 'Un résultat lisible par le backend, le frontend et un analyste')
    code='''{\n  "id": 64,\n  "prediction": "suspicious",\n  "reason": "duplicate",\n  "score": 51.5,\n  "reasons": [\n    "profil potentiellement dupliqué",\n    "identifiants similaires trouvés"\n  ]\n}'''
    fig.text(.10,.72,code,fontsize=15,color=INK,family='DejaVu Sans Mono',linespacing=1.45,bbox=dict(boxstyle='round,pad=.6',facecolor=PALE,edgecolor='#D5E2EA'))
    text_block(fig,.58,.77,'Les champs ont chacun un rôle :\n\n• prediction : décision binaire finale.\n• reason : catégorie issue du second modèle.\n• score : niveau de confiance du premier modèle.\n• reasons : phrases courtes pour rendre la décision compréhensible.\n\nL’explication n’est donc pas un simple score opaque : elle donne une décision, une catégorie et des indices lisibles.',width=45,size=11)
    pdf.savefig(fig,bbox_inches='tight'); plt.close(fig)

    # 11 metrics
    fig=page('10. Résultats actuels et limites', 'Interpréter correctement les métriques')
    fig.text(.10,.78,'Modèle binaire — test (11 lignes)',fontsize=14,color=NAVY,weight='bold')
    metrics=[('Accuracy','81.8%'),('Precision suspicious','100%'),('Recall suspicious','33.3%'),('F1 suspicious','50.0%')]
    for i,(a,b) in enumerate(metrics):
        x=.10+i*.21; boxax=fig.add_axes([x,.57,.17,.12]); boxax.axis('off'); box(boxax,0,0,1,1,b,NAVY,a)
    fig.text(.10,.49,'Modèle des raisons — test suspicious (3 lignes)',fontsize=14,color=NAVY,weight='bold')
    text_block(fig,.10,.43,'Accuracy observée : environ 66.7%. Mais seulement trois exemples suspects sont présents dans le test : un bot, deux duplicates et aucun fake_data. Cette taille est trop faible pour comparer sérieusement les catégories.',width=82,size=12)
    text_block(fig,.10,.28,'Limites à annoncer honnêtement :\n• dataset synthétique et court ;\n• classes déséquilibrées ;\n• validation et test très petits ;\n• plusieurs features sont constantes sur ce jeu ;\n• les performances doivent être recalculées sur les 500 lignes réelles.',width=82,size=11,color=RED)
    pdf.savefig(fig,bbox_inches='tight'); plt.close(fig)

    # 12 defense script
    fig=page('11. Ce que je peux dire devant le jury', 'Réponse courte, structurée et défendable')
    text_block(fig,.08,.83,'« Ma contribution consiste à construire la chaîne data-to-model de FormTrust. Je génère d’abord des données synthétiques étiquetées pour représenter quatre situations : légitime, doublon, bot et fausses données. Je transforme ensuite les champs bruts en features de validité, de texte, de comportement et de duplication. »',width=92,size=12,color=NAVY)
    text_block(fig,.08,.58,'« Pour respecter le besoin métier, j’ai choisi une architecture hiérarchique. Le premier modèle LightGBM réalise la classification binaire légitime versus suspect. Si la soumission est suspecte, un second modèle multiclass identifie la raison : duplicate, bot ou fake_data. La sortie contient le score, la classe, la raison et des phrases explicatives en français. »',width=92,size=12,color=TEAL)
    text_block(fig,.08,.33,'« Le pipeline est fonctionnel de bout en bout et les artefacts sont sauvegardés. Les métriques actuelles valident l’implémentation, mais pas encore la production : le dataset est trop petit. La prochaine étape est d’évaluer sur au moins 500 lignes réelles, puis de régler le seuil, traiter le déséquilibre et améliorer la détection fuzzy des doublons. »',width=92,size=12,color=ORANGE)
    pdf.savefig(fig,bbox_inches='tight'); plt.close(fig)

    # 13 questions
    fig=page('12. Questions probables du jury', 'Réponses préparées')
    qa=[('Pourquoi deux modèles ?', 'La question « faut-il alerter ? » est différente de « pourquoi ? ». La cascade est plus lisible et alignée avec le besoin métier.'),('Pourquoi pas un deep learning ?', 'Les données sont tabulaires et le volume est faible. LightGBM est plus proportionné, rapide et interprétable.'),('Le score est-il une certitude ?', 'Non. C’est une probabilité estimée par le modèle. Elle doit être calibrée et validée sur des données réelles.'),('Comment expliquer une décision ?', 'Par la classe predicted, la catégorie reason, des règles de formulation et SHAP pour l’importance des features.'),('Quelle est la prochaine amélioration ?', 'Plus de données, class weights, tuning du seuil, métriques Precision@20/Recall@100 et similarité fuzzy pour les doublons.'),('Que faites-vous si une classe est absente du test ?', 'Je le signale : une métrique sur une classe sans exemples n’est pas interprétable. Il faut un split stratifié et davantage de données.')]
    y=.82
    for q,a in qa:
        fig.text(.09,y,'Q — '+q,fontsize=11,color=NAVY,weight='bold'); fig.text(.12,y-.031,'R — '+a,fontsize=10,color=INK); y-=.115
    pdf.savefig(fig,bbox_inches='tight'); plt.close(fig)

    # 14 commands
    fig=page('13. Démonstration reproductible', 'Commandes à montrer si le jury demande une preuve')
    code='''python scripts/data/generate_synthetic_data.py\n\npython scripts/ml/feature_engineering.py \\\n  --input data/synthetic/synthetic_dataset.csv \\\n  --output data/synthetic/feature_matrix.csv \\\n  --duplicate-ids data/synthetic/duplicate_ids.json\n\npython scripts/ml/train_lightgbm.py \\\n  --features data/synthetic/feature_matrix.csv \\\n  --duplicate-ids data/synthetic/duplicate_ids.json \\\n  --top-n 20'''
    fig.text(.09,.76,code,fontsize=13,color=INK,family='DejaVu Sans Mono',linespacing=1.5,bbox=dict(boxstyle='round,pad=.6',facecolor=PALE,edgecolor='#D5E2EA'))
    text_block(fig,.09,.26,'Résultats produits :\nmodels/formtrust_binary_model.txt\nmodels/formtrust_reason_model.txt\nmodels/feature_importance.csv\nresults/outputs/predictions_subset.json\nresults/outputs/shap_values.csv',width=90,size=12,color=TEAL)
    pdf.savefig(fig,bbox_inches='tight'); plt.close(fig)

    # 15 conclusion
    fig=page('Conclusion', 'Le message à retenir')
    fig.text(.10,.70,'Données → Features → Décision → Raison → Explication',fontsize=23,color=TEAL,weight='bold')
    text_block(fig,.10,.55,'La valeur de ma partie n’est pas seulement de produire un modèle. Elle est de fournir une chaîne complète, reproductible et intégrable : les données sont préparées, les signaux sont calculés, la décision est hiérarchique, la raison est identifiée et le résultat est transmis dans un format utilisable.',width=78,size=15,color=NAVY)
    fig.text(.10,.20,'Point fort : pipeline fonctionnel et explicable.\nPoint à améliorer : validation sur un volume réel plus important.',fontsize=15,color=ORANGE,linespacing=1.6,weight='bold')
    pdf.savefig(fig,bbox_inches='tight'); plt.close(fig)

print(f'PDF created: {OUT}')
