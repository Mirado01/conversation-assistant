# Assistant conversationnel : gestion du contexte (M2 SDIA, ESIEE Paris)

Ce document décrit notre travail sur le dépôt fourni par le cours (`README.md`, `README_FR.md`, `CONFIGURATION*.md` et `CONTEXT_API*.md` sont d'origine et n'ont pas été modifiés).

## 1. Ce qui a été ajouté

| Élément | Fichier |
|---|---|
| Politique Full History | `assistant/context/full_history.py` |
| Politique Recent Window (3 derniers tours complets) | `assistant/context/recent_window.py` |
| Politique Managed (mémoire de faits bornée et inspectable) | `assistant/context/managed.py` |
| Tests unitaires des trois politiques (sans Ollama) | `tests/test_context_policies.py` |
| Scénarios personnels (6) | `scenarios/long_constraint.yaml`, `trip_budget_update.yaml`, `recipe_diet_cancel.yaml`, `quick_dinner_temporary.yaml`, `code_language_nuance.yaml`, `charity_run_fact.yaml` |
| Documentation des scénarios | `SCENARIOS.md` |
| Lancement de l'évaluation finale | `scripts/run_all.sh` |
| Analyse des traces, tableaux, chaîne de preuve | `scripts/analyze.py` |
| Traces de l'évaluation finale | `logs/final/` (dont `RUN_INFO.txt`) |
| Tableaux de résultats | `results_final.md` (final), `results.md` (développement) |
| Analyse d'un échec de Managed | `ANALYSE_ECHEC.md` |

Deux tests d'origine (`tests/test_student_contracts.py`) ont été activés en retirant leur `skip`, sans modifier leurs assertions.

## 2. Installation

- Python 3.12, [`uv`](https://docs.astral.sh/uv/) et [Ollama](https://ollama.com/) démarré.
- Dépendances : `uv sync`.
- Modèle : `ollama pull gemma4:e2b`.

**Changement de modèle.** Le dépôt prévoyait `gemma4:e4b`. Son téléchargement échouait (`Error: EOF`) et notre environnement WSL ne dispose que de 7,6 Go de RAM, alors que ce modèle demande nettement plus. `config.toml` utilise donc `gemma4:e2b` (seule ligne modifiée). Toutes les politiques ont été évaluées avec ce même modèle et la même configuration (`num_ctx = 4096`, `num_predict = 500`, `temperature = 0.2`, `seed = 42`, `recent_turns = 3`).

## 3. Reproduire

```bash
uv run pytest                                   # 118 tests, sans Ollama
bash scripts/run_all.sh                         # évaluation finale : 11 scénarios x 3 politiques
uv run python scripts/analyze.py                # écrit results_final.md
uv run python scripts/analyze.py show code_language_nuance managed 10
                                                # réponse, contexte envoyé, état avant / après, pour un tour
uv run python -m assistant --policy managed     # interface interactive (aussi : full_history, recent_window, stateless)
```

- Dans l'interface : `Ctrl+I` affiche l'inspecteur (contexte envoyé au modèle et état de la politique), `Ctrl+R` démarre une nouvelle conversation, `Ctrl+Q` quitte.
- `run_all.sh` saute les traces déjà présentes dans `logs/final/` : pour refaire l'évaluation de zéro, déplacer ce dossier d'abord. L'exécution est longue.
- `logs/final/RUN_INFO.txt` enregistre la date, le commit, la configuration et le modèle de l'évaluation.
- Les traces JSON contiennent, pour chaque tour : les messages exactement envoyés au modèle, les ids des messages sources, l'usage de tokens, l'état de la politique avant et après, et le coût de la maintenance. `visualizer/index.html` permet de les parcourir dans un navigateur.
- Une exécution n'est pas parfaitement déterministe, même avec une graine fixe : certains totaux de tokens varient de quelques pourcents d'une exécution à l'autre pour la même configuration. La cause n'a pas été établie.

## 4. Les trois politiques

- **Full History** : tous les messages, dans l'ordre.
- **Recent Window** : message système, `recent_turns` derniers tours complets (message utilisateur + réponse), message utilisateur actuel.
- **Managed** : message système, **message de mémoire** (un message `system` avec `id=None`, qui liste les faits), mêmes tours récents que Recent Window, message actuel.

## 5. Conception de Managed

- **Ce qui est conservé** : uniquement des consignes durables, des conventions de notation, des faits durables sur l'utilisateur. Les questions, explications et demandes ponctuelles ne doivent pas être mémorisées.
- **État** : liste de faits `{id, text}`, bornée à **8 faits** de **200 caractères** au plus. Si la mémoire est pleine, un nouveau fait est refusé et compté.
- **Mise à jour** : un appel au modèle, avec sortie JSON contrainte par un schéma (`add`, `replace` par id, `delete` par id), **une fois tous les `recent_turns` tours**, sur les messages utilisateur non encore traités. Un message est donc toujours encore dans la fenêtre récente quand la mémoire le prend en charge. Si l'appel échoue, les mêmes messages sont repris au tour suivant.
- **Contrôles du code** : doublons exacts ignorés, opérations invalides ignorées et comptées, sortie tronquée ou JSON invalide signalés sans modifier la mémoire.
- **Explicabilité** : `state()` expose les faits, les limites, la taille en caractères, les compteurs (ignorées, refusées, doublons) et un journal `last_update` (ajouts, remplacements avec ancien et nouveau texte, suppressions, refus, ids des messages traités).

Historique des versions (traces de développement dans `logs/`, fichiers `*-managed-v*.json`, conservées pour les scénarios où elles ont servi à comparer) :

| Version | Changement | Effet observé |
|---|---|---|
| v1 | Schéma `add` / `replace` / `delete`, premier prompt, maintenance à chaque tour | La mémoire se remplit de contenu de cours (13 faits sur `state_replacement`) |
| v2 | Le prompt exclut le contenu de cours | 1 fait sur `state_replacement`, mais 10 faits sur `context_growth` |
| v3 | Prompt avec exemples | Mémoire propre (1 fait sur `context_growth`), mais maintenance plus coûteuse (environ 540 tokens par appel) |
| v4 | Maintenance tous les `recent_turns` tours, sur les messages non traités | Coût total nettement réduit, réponses finales toujours correctes sur les scénarios de développement |
| v5 | État borné, journal `last_update`, dédoublonnage, taille de l'état | **Version de l'évaluation finale** |

## 6. Évaluation

11 scénarios (5 fournis, 6 personnels décrits dans `SCENARIOS.md`), chacun exécuté avec les trois politiques à configuration identique (plus `stateless` pour `recall`). Détail des coûts et de la taille de l'état : `results_final.md`.

Résultats principaux, d'après les vérifications automatiques (indicatives, à confirmer par la lecture des réponses) :

- **Managed** réussit 9 des 10 scénarios vérifiés. Il échoue au tour 10 de `code_language_nuance` : voir `ANALYSE_ECHEC.md`. Sur `charity_run_fact`, il restitue la date et l'objectif avec un seul fait en mémoire (82 caractères), pour un coût total supérieur de 10 % à celui de Full History.
- **Recent Window** échoue sur 6 scénarios (`persistent_constraint`, `state_replacement`, `trip_budget_update`, `code_language_nuance`, `charity_run_fact`, `long_constraint`) : l'information sort de la fenêtre. Sur `charity_run_fact`, il invente un événement, une date et un montant au lieu de signaler qu'il ne connaît pas ces données. Il réussit sur `state_invalidation` et `recipe_diet_cancel` par oubli, pas parce qu'il a invalidé quoi que ce soit.
- **Full History** échoue sur `state_invalidation` : réponse sans le résultat, malgré l'annulation présente dans son contexte.
- **Coût** : Managed est moins cher que Full History sur 3 scénarios sur 11 (`long_constraint` : 21 321 tokens contre 69 465, soit environ −69 % ; `persistent_constraint` environ −13 % ; `trip_budget_update` environ −5 %) et plus cher sur les 8 autres. La maintenance coûte environ 600 tokens par appel. Le prompt de Full History croît d'environ 100 tokens par tour, celui de Managed reste à peu près plat.

## 7. Limites

- Une seule exécution par scénario et par politique, un seul petit modèle (`gemma4:e2b`).
- Les vérifications automatiques sont des motifs simples ; certaines réussites sont dues à l'oubli, pas à la mémoire.
- La borne de 8 faits n'est jamais atteinte dans les scénarios : elle n'est vérifiée que par les tests unitaires.
- Le temps de calcul n'est pas mesuré, seulement les tokens et le nombre d'appels.
- Le dédoublonnage ne détecte que les textes identiques : deux faits proches mais formulés différemment subsistent (`trip_budget_update`).
- Les pistes d'amélioration décrites dans `ANALYSE_ECHEC.md` ne sont pas implémentées.
