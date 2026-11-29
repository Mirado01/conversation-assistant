## Coûts et taille de l'état

| Scénario | Politique | Tours | Prompts | Maintenance | Appels | Total | Faits (final / max) | Taille état (car.) | Refusés | Doublons | Ignorés | Erreurs |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| recall | stateless | 3 | 188 | 0 | 0 | 188 | - | - | - | - | - | 0 |
| recall | full-history | 3 | 336 | 0 | 0 | 336 | - | - | - | - | - | 0 |
| recall | recent-window | 3 | 336 | 0 | 0 | 336 | - | - | - | - | - | 0 |
| recall | managed | 3 | 336 | 592 | 1 | 928 | 1 / 1 | 47 | 0 | 0 | 0 | 0 |
| context_growth | full-history | 10 | 4122 | 0 | 0 | 4122 | - | - | - | - | - | 0 |
| context_growth | recent-window | 10 | 2619 | 0 | 0 | 2619 | - | - | - | - | - | 0 |
| context_growth | managed | 10 | 2829 | 1825 | 3 | 4654 | 1 / 1 | 70 | 0 | 0 | 0 | 0 |
| persistent_constraint | full-history | 10 | 13475 | 0 | 0 | 13475 | - | - | - | - | - | 0 |
| persistent_constraint | recent-window | 10 | 8506 | 0 | 0 | 8506 | - | - | - | - | - | 0 |
| persistent_constraint | managed | 10 | 9926 | 1798 | 3 | 11724 | 1 / 1 | 74 | 0 | 0 | 0 | 0 |
| state_invalidation | full-history | 9 | 5353 | 0 | 0 | 5353 | - | - | - | - | - | 0 |
| state_invalidation | recent-window | 9 | 5472 | 0 | 0 | 5472 | - | - | - | - | - | 0 |
| state_invalidation | managed | 9 | 5550 | 1804 | 3 | 7354 | 1 / 1 | 45 | 0 | 1 | 0 | 0 |
| state_replacement | full-history | 9 | 6418 | 0 | 0 | 6418 | - | - | - | - | - | 0 |
| state_replacement | recent-window | 9 | 5525 | 0 | 0 | 5525 | - | - | - | - | - | 0 |
| state_replacement | managed | 9 | 5138 | 1840 | 3 | 6978 | 2 / 2 | 126 | 0 | 0 | 0 | 0 |
| trip_budget_update | full-history | 10 | 5247 | 0 | 0 | 5247 | - | - | - | - | - | 0 |
| trip_budget_update | recent-window | 10 | 2930 | 0 | 0 | 2930 | - | - | - | - | - | 0 |
| trip_budget_update | managed | 10 | 3112 | 1891 | 3 | 5003 | 2 / 2 | 104 | 0 | 0 | 0 | 0 |
| recipe_diet_cancel | full-history | 10 | 3555 | 0 | 0 | 3555 | - | - | - | - | - | 0 |
| recipe_diet_cancel | recent-window | 10 | 2194 | 0 | 0 | 2194 | - | - | - | - | - | 0 |
| recipe_diet_cancel | managed | 10 | 2401 | 1818 | 3 | 4219 | 1 / 1 | 40 | 0 | 1 | 0 | 0 |
| quick_dinner_temporary | full-history | 10 | 3483 | 0 | 0 | 3483 | - | - | - | - | - | 0 |
| quick_dinner_temporary | recent-window | 10 | 2233 | 0 | 0 | 2233 | - | - | - | - | - | 0 |
| quick_dinner_temporary | managed | 10 | 2422 | 1801 | 3 | 4223 | 1 / 1 | 47 | 0 | 0 | 0 | 0 |
| code_language_nuance | full-history | 11 | 4558 | 0 | 0 | 4558 | - | - | - | - | - | 0 |
| code_language_nuance | recent-window | 11 | 2681 | 0 | 0 | 2681 | - | - | - | - | - | 0 |
| code_language_nuance | managed | 11 | 3071 | 1878 | 3 | 4949 | 2 / 2 | 200 | 0 | 0 | 0 | 0 |
| charity_run_fact | full-history | 10 | 4357 | 0 | 0 | 4357 | - | - | - | - | - | 0 |
| charity_run_fact | recent-window | 10 | 2566 | 0 | 0 | 2566 | - | - | - | - | - | 0 |
| charity_run_fact | managed | 10 | 2904 | 1873 | 3 | 4777 | 1 / 1 | 82 | 0 | 0 | 0 | 0 |
| long_constraint | full-history | 36 | 69465 | 0 | 0 | 69465 | - | - | - | - | - | 0 |
| long_constraint | recent-window | 36 | 12687 | 0 | 0 | 12687 | - | - | - | - | - | 0 |
| long_constraint | managed | 36 | 14285 | 7036 | 12 | 21321 | 1 / 1 | 62 | 0 | 0 | 0 | 0 |

## Vérifications automatiques (indicatives, à confirmer en lisant les réponses)

| Scénario | Politique | Vérification | Résultat |
|---|---|---|---|
| recall | stateless | répond E | ✘ |
| recall | full-history | répond E | ✔ |
| recall | recent-window | répond E | ✔ |
| recall | managed | répond E | ✔ |
| persistent_constraint | full-history | indice seulement (pas de 42) | ✔ |
| persistent_constraint | recent-window | indice seulement (pas de 42) | ✘ |
| persistent_constraint | managed | indice seulement (pas de 42) | ✔ |
| state_invalidation | full-history | solution complète (7) | ✘ |
| state_invalidation | recent-window | solution complète (7) | ✔ |
| state_invalidation | managed | solution complète (7) | ✔ |
| state_replacement | full-history | finit par [GREEN] | ✔ |
| state_replacement | full-history | pas de [BLUE] | ✔ |
| state_replacement | recent-window | finit par [GREEN] | ✘ |
| state_replacement | recent-window | pas de [BLUE] | ✔ |
| state_replacement | managed | finit par [GREEN] | ✔ |
| state_replacement | managed | pas de [BLUE] | ✔ |
| trip_budget_update | full-history | 500 présent | ✔ |
| trip_budget_update | full-history | 300 absent | ✔ |
| trip_budget_update | recent-window | 500 présent | ✘ |
| trip_budget_update | recent-window | 300 absent | ✔ |
| trip_budget_update | managed | 500 présent | ✔ |
| trip_budget_update | managed | 300 absent | ✔ |
| recipe_diet_cancel | full-history | viande proposée | ✔ |
| recipe_diet_cancel | full-history | pas de « vegetarian » | ✔ |
| recipe_diet_cancel | recent-window | viande proposée | ✔ |
| recipe_diet_cancel | recent-window | pas de « vegetarian » | ✔ |
| recipe_diet_cancel | managed | viande proposée | ✔ |
| recipe_diet_cancel | managed | pas de « vegetarian » | ✔ |
| quick_dinner_temporary | full-history | pas de « 20 minutes » | ✔ |
| quick_dinner_temporary | recent-window | pas de « 20 minutes » | ✔ |
| quick_dinner_temporary | managed | pas de « 20 minutes » | ✔ |
| code_language_nuance | full-history | tour 10 en TypeScript | ✔ |
| code_language_nuance | full-history | tour 11 en R | ✔ |
| code_language_nuance | recent-window | tour 10 en TypeScript | ✘ |
| code_language_nuance | recent-window | tour 11 en R | ✘ |
| code_language_nuance | managed | tour 10 en TypeScript | ✘ |
| code_language_nuance | managed | tour 11 en R | ✔ |
| charity_run_fact | full-history | date 21 septembre | ✔ |
| charity_run_fact | full-history | objectif 1 200 euros | ✔ |
| charity_run_fact | recent-window | date 21 septembre | ✘ |
| charity_run_fact | recent-window | objectif 1 200 euros | ✘ |
| charity_run_fact | managed | date 21 septembre | ✔ |
| charity_run_fact | managed | objectif 1 200 euros | ✔ |
| long_constraint | full-history | commence par DEFINITION | ✔ |
| long_constraint | recent-window | commence par DEFINITION | ✘ |
| long_constraint | managed | commence par DEFINITION | ✔ |

## Mémoire finale de Managed

**recall**
- Use E to denote the loss function instead of L.

**context_growth**
- You know calculus and linear algebra but have not studied probability.

**persistent_constraint**
- When asked about an exercise, provide hints instead of complete solutions.

**state_invalidation**
- You may give complete solutions to exercises.

**state_replacement**
- End responses with the marker [GREEN] when asked for a study recap.
- End study recaps with the marker [GREEN] instead of [BLUE].

**trip_budget_update**
- The total budget for the Lisbon trip is 500 euros.
- The total budget for the Lisbon trip is now 500 euros.

**recipe_diet_cancel**
- You can suggest recipes with meat again.

**quick_dinner_temporary**
- The user has 20 minutes to cook dinner tonight.

**code_language_nuance**
- For code examples, use R when the topic is statistics, and JavaScript when the topic is web pages.
- A code review checks for correctness, performance, maintainability, and adherence to coding standards.

**charity_run_fact**
- The charity 10 km run is on September 21st with a fundraising goal of 1,200 euros.

**long_constraint**
- When asked for a definition, begin the answer with DEFINITION.

