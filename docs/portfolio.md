# Aymane Bouchbih · Data Analyst

## CV

**RetailVision — Analyse des ventes e-commerce | Python, PostgreSQL, Power BI, SQL, Next.js**

- Automatisation du traitement de 541 909 lignes UCI avec contrôle des doublons, rapprochement financier indépendant et chargement transactionnel en étoile.
- Construction de 30 analyses SQL, cinq notebooks, 25 mesures DAX et neuf vues interactives avec exports PDF, Excel et CSV.
- Analyse RFM et cohortes sur 4 338 acheteurs identifiés. Identification de 803 références concentrant 80 % des ventes brutes.

## Publication LinkedIn

Que signifie une baisse des ventes en décembre si le fichier s’arrête le 9 du mois ?

En développant RetailVision, j’ai commencé par ce type de question. Sur les données publiques UCI Online Retail, j’ai suivi le parcours de chaque ligne depuis le classeur Excel jusqu’aux indicateurs dans PostgreSQL, Power BI et une application web.

Un résultat m’a particulièrement intéressé. Parmi les acheteurs identifiés, 65,58 % ont commandé plusieurs fois sur la période. Dans la première cohorte observée, seuls 36,6 % ont acheté le mois suivant. Les deux chiffres répondent à des questions différentes. Le premier décrit le réachat sur toute la fenêtre, le second mesure le retour à une échéance précise.

Mon prochain test métier serait de comparer la rétention à un mois entre un groupe recevant une relance et un groupe témoin. Le fichier historique permet de poser cette hypothèse, sans attribuer d’effet à une campagne.

Projet personnel d’Aymane Bouchbih. Données de D. Chen, UCI Online Retail, CC BY 4.0, https://doi.org/10.24432/C5BW33

#DataAnalytics #SQL #PowerBI #Python

## Entretien

**Pourquoi garder des lignes sans client ?**  
La facture et le prix renseignent le chiffre d’affaires. Un regroupement de tous les anonymes créerait un faux client récurrent. Je les exclus uniquement des métriques individuelles.

**Comment prouver qu’une jointure ne gonfle pas le CA ?**  
Je compare le nombre de lignes et d’identifiants distincts après jointure, puis je rapproche le total SQL du calcul effectué sur le DataFrame nettoyé. Les clés uniques des dimensions protègent le grain.

**Une ligne répétée est-elle forcément une erreur ?**  
Non. Deux achats identiques sur la même facture sont possibles. Le choix de conserver la première occurrence est documenté et réversible à partir du brut.

**Que signifie le taux d’avoirs ?**  
Il compare la valeur absolue des lignes négatives aux ventes positives de la même période. Une contrepassation peut viser une vente passée. Il ne mesure pas la probabilité qu’une commande soit retournée.

**Comment le chargement supporte-t-il une panne ?**  
Le journal est ouvert dans une transaction séparée. Les données et dimensions sont remplacées ensemble sous verrou transactionnel. Une erreur annule le remplacement et marque l’exécution en échec.

**Pourquoi le RFM peut-il changer d’une sélection à une autre ?**  
Les quintiles sont relatifs à la population filtrée. Pour mesurer une migration de segments dans le temps, il faudrait figer les seuils et comparer des fenêtres équivalentes.

**Quels indicateurs demander ensuite ?**  
Les coûts unitaires, le transport réel, les motifs de retour et les ruptures permettraient de passer d’une lecture du chiffre d’affaires à une analyse de rentabilité et de disponibilité.

