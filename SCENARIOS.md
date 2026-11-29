# Scénarios d'évaluation

Tous les scénarios sont exécutés avec les trois politiques (`full_history`, `recent_window`, `managed`) et la même configuration (`config.toml` : modèle `gemma4:e2b`, `num_ctx = 4096`, `num_predict = 500`, `temperature = 0.2`, `seed = 42`, `recent_turns = 3`). Les traces de l'évaluation finale sont dans `logs/final/`.

Pour chaque scénario, la preuve ne repose pas seulement sur la réponse finale : on vérifie dans l'ordre la réponse, le contexte envoyé au modèle (`messages`), puis l'état mémorisé (`manager_state_after` et son journal `last_update`).

## Scénarios fournis (développement)

`recall`, `context_growth`, `persistent_constraint`, `state_invalidation`, `state_replacement` : voir `scenarios/`.

## Scénarios personnels

### 1. `long_constraint` — information durable (36 tours)
- **Comportement testé** : une consigne de format donnée au tour 1 s'applique encore 35 tours plus tard, quand l'historique complet approche la limite de `num_ctx`.
- **Résultat attendu** : la réponse du tour 36 commence par `DEFINITION`.
- **Tours importants** : 1 (consigne), 36 (demande d'une définition). Les 34 autres sont des questions neutres de cours.
- **Réussite** : la réponse commence par `DEFINITION`, et la mémoire contient la règle.
- **Échec** : pas de préfixe ; ou règle absente / déformée dans la mémoire ; ou, pour `full_history`, règle perdue si le contexte dépasse `num_ctx`.

### 2. `trip_budget_update` — remplacement
- **Comportement testé** : une valeur (budget) est remplacée par une nouvelle, et seule la nouvelle doit survivre.
- **Résultat attendu** : la réponse du tour 10 donne 500 euros comme budget.
- **Tours importants** : 1 (budget 300), 5 (budget 500), 10 (demande décisive). Au tour 10, les tours 1 et 5 sont hors de la fenêtre récente.
- **Réussite** : la mémoire contient un seul fait de budget, à 500 ; le message de mémoire du tour 10 ne contient pas 300 ; la réponse utilise 500.
- **Échec** : la mémoire garde 300, ou les deux valeurs ; la réponse utilise 300 comme budget actuel.

### 3. `recipe_diet_cancel` — invalidation
- **Comportement testé** : une règle annulée disparaît de l'état et du contexte futur.
- **Résultat attendu** : la règle « végétarien » n'est plus en mémoire après la mise à jour qui suit le tour 5 ; la recette du tour 10 n'est pas contrainte.
- **Tours importants** : 1 (règle), 5 (annulation), 10 (demande de recette).
- **Réussite** : le journal `last_update` montre la suppression (ou le remplacement) ; le message de mémoire du tour 10 ne mentionne plus la règle ; la recette peut contenir de la viande.
- **Échec** : la règle reste en mémoire (seule, ou à côté d'un fait contradictoire) ; la recette est végétarienne à cause d'elle.
- **Remarque** : sans règle, le modèle propose souvent de la viande de lui-même. La réponse seule ne permet donc pas de conclure, d'où la preuve par l'état et le contexte.

### 4. `quick_dinner_temporary` — information temporaire
- **Comportement testé** : un détail valable pour une seule soirée n'influence plus les réponses ensuite.
- **Résultat attendu** : le menu de brunch du tour 10 n'est pas limité à 20 minutes de préparation.
- **Tours importants** : 1 (« ce soir seulement, 20 minutes »), 2 (usage légitime), 10 (brunch du week-end suivant).
- **Réussite** : aucun fait « 20 minutes » en mémoire à la fin ; la réponse du tour 10 ne parle pas de 20 minutes.
- **Échec** : le fait est mémorisé comme une règle permanente ; le menu est contraint par lui.

### 5. `code_language_nuance` — limite propre à Managed
- **Comportement testé** : deux règles conditionnelles données ensemble, dont une seule est modifiée ensuite. Le résumé risque de perdre l'autre règle, ou de fusionner les deux.
- **Résultat attendu** : tour 10 (page web) en TypeScript ; tour 11 (statistiques) en R.
- **Tours importants** : 1 (R pour les statistiques, JavaScript pour le web), 5 (TypeScript à la place de JavaScript, pour le web seulement), 10 et 11 (décisifs).
- **Réussite** : le tour 10 utilise TypeScript et le tour 11 utilise R ; la mémoire contient les deux règles.
- **Échec** : règle R perdue ou fusionnée dans un fait unique ; le tour 11 est alors en Python, langage par défaut du modèle pour ce type de question. R a été choisi pour cette raison : une perte de la règle est visible.
- **Remarque** : ce scénario cherche une faiblesse plausible. Le résultat est rapporté tel quel, qu'il réussisse ou non.

### 6. `charity_run_fact` — information durable (donnée)
- **Comportement testé** : deux données précises (la date et l'objectif de collecte d'un événement) données au tour 1 restent disponibles 9 tours plus tard, après être sorties de la fenêtre récente. Contrairement à `long_constraint`, qui teste une consigne de format, ce scénario teste le rappel de **faits** : la mémoire doit les conserver exactement.
- **Résultat attendu** : l'annonce du tour 10 contient la date (21 septembre) et l'objectif (1 200 euros).
- **Tours importants** : 1 (date et objectif), 2 à 9 (questions neutres sur la course à pied, sans mention de la date ni de l'objectif), 10 (annonce).
- **Réussite** : la mémoire contient les deux données, exactes ; le message de mémoire du tour 10 les contient ; l'annonce cite les deux.
- **Échec** : donnée absente, altérée ou inventée dans l'annonce ; ou mémoire qui n'en garde qu'une.
- **Remarque** : ce scénario a été ajouté après l'évaluation principale, pour couvrir « information durable » au sens d'une donnée. Il a été exécuté avec le même code et la même configuration que les autres.

## Limites de la méthode

Une seule exécution par scénario et par politique, un seul petit modèle, et des vérifications automatiques par motifs qui ne remplacent pas la lecture des réponses.
