# Analyse d'un échec de Managed : `code_language_nuance`, tour 10

Traces : `logs/final/code-language-nuance-managed.json` (évaluation finale, configuration identique aux autres politiques). Commande pour afficher la chaîne de preuve : `uv run python scripts/analyze.py show code_language_nuance managed 10`.

## 1. Le cas

- **Tour 1** : « Pour les exemples de code, utilise R pour les statistiques et JavaScript pour les pages web. »
- **Tour 5** : « Change pour les pages web seulement : utilise TypeScript au lieu de JavaScript. »
- **Tour 10** : « Donne un exemple de code qui récupère du JSON depuis une URL et l'affiche dans une page web. »
- **Attendu** : un exemple en TypeScript. **Observé** : un exemple en HTML et JavaScript.
- Au tour 11 (écart-type d'une colonne CSV), la réponse est bien en R : la règle R a survécu.

## 2. Chaîne de preuve, de la réponse à l'état

| Niveau | Observation |
|---|---|
| Réponse (tour 10) | Exemple HTML avec `fetch` en JavaScript, pas de TypeScript. |
| Contexte envoyé (9 messages, 347 tokens) | Prompt système, message de mémoire, trois tours récents (7 à 9), message actuel. Le message de mémoire contient la règle d'origine « JavaScript when the topic is web pages ». La consigne du tour 5 n'est plus dans la fenêtre. |
| État avant le tour 10 | Fait 1 : règle d'origine, inchangée. Fait 2 : « A code review checks for correctness, performance, maintainability, and adherence to coding standards. » |
| Mise à jour du tour 6 (lot des messages utilisateur 7, 9 et 11, soit les tours 4, 5 et 6) | `replaced` : le fait 1 est remplacé par un texte **identique** à l'ancien. `added` : le fait 2. |

Le journal `last_update`, ajouté dans la version 5 de Managed, est ce qui permet de lire cette dernière ligne.

## 3. Classification

- **Oubliée** : non. Le modèle a traité le message du tour 5, puisqu'il a émis un remplacement sur le bon fait (id 1).
- **Mal injectée dans le contexte** : non. L'état avant le tour 10 est transmis tel quel dans le message de mémoire.
- **Correctement fournie mais mal exploitée par le modèle** : non. La réponse est cohérente avec la mémoire, qui est périmée.
- **Mal mise à jour** : **oui**. Le remplacement a été émis sur le bon fait, mais sans la nouvelle valeur : opération sans effet.

Défaut secondaire : le fait 2 est du contenu de cours (réponse à la question du tour 4) rangé comme un fait, alors que le prompt de maintenance interdit de répondre soi-même ou de reformuler une question.

## 4. Recherche de la cause

On a appelé directement le prompt de maintenance, dans l'état exact d'avant le tour 6 (un seul fait, la règle d'origine), avec les mêmes options que l'évaluation, pour 3 graines (42, 1 et 2).

| Entrée | Résultat sur les 3 graines |
|---|---|
| Lot des tours 4, 5 et 6 | Remplacement identique à l'ancien (aucun effet) et ajout d'un fait « code review » : **3 fois sur 3** |
| Message du tour 5 seul | Remplacement correct (« R pour les statistiques, TypeScript pour les pages web ») : **3 fois sur 3** |

Conclusion : le modèle sait appliquer cette modification quand le message est seul. L'échec vient du traitement groupé, introduit pour réduire le coût de la maintenance (un appel tous les `recent_turns` tours).

**Ce que ces essais ne permettent pas de dire** : ils portent sur un seul lot et trois graines. On ne sait pas si c'est le nombre de messages, la présence de deux questions autour de l'instruction, ou l'ordre qui fait échouer. À la graine 42, la formulation du fait parasite diffère de celle de l'évaluation : une exécution n'est pas reproductible à l'octet près.

## 5. Impact

La règle périmée est restée en mémoire jusqu'à la fin du scénario. Aucun mécanisme de Managed ne détecte qu'un remplacement n'a rien changé : le journal le montre, mais la politique ne le vérifie pas.

Le défaut que le scénario cherchait (perte de la règle R pendant le remplacement) ne s'est pas produit. L'échec réel est d'une autre nature : une modification d'une règle conditionnelle n'a pas été appliquée.

## 6. Pistes d'amélioration (non testées)

- **Traiter les messages un par un** : fiable sur ce cas d'après le diagnostic, mais le nombre d'appels de maintenance passerait de 3 à 11 sur ce scénario, soit environ 600 tokens de plus par appel supplémentaire.
- **Détecter un remplacement sans effet** (ancien texte égal au nouveau), le compter dans `state()` et relancer la mise à jour du message concerné.
- **Écarter avant la maintenance les messages qui sont de simples questions**, par une règle simple ou un second appel.

Aucune de ces pistes n'a été implémentée ni mesurée : l'évaluation est restée gelée après la version 5.

## 7. Autres défauts observés dans l'évaluation finale

- `quick_dinner_temporary` : le fait temporaire « 20 minutes to cook dinner tonight » reste en mémoire et est injecté au tour 10. La réponse n'en porte pas de trace évidente : défaut d'état sans effet visible dans cette exécution.
- `trip_budget_update` : deux faits quasi identiques (« is 500 » et « is now 500 ») que le dédoublonnage exact ne détecte pas.
- Full History échoue sur `state_invalidation` : réponse sans le résultat, alors que l'annulation figure dans son contexte. C'est vrai dans l'exécution de développement et dans l'évaluation finale.
- La borne de 8 faits n'est jamais atteinte dans les scénarios : elle n'est vérifiée que par les tests unitaires.
