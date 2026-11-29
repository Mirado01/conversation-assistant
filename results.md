| Scénario | Stratégie | Tours | Prompts | Maintenance | Appels | Total | Faits finaux |
|---|---|---|---|---|---|---|---|
| recall | stateless | 3 | 188 | 0 | 0 | 188 | - |
| recall | recent-window | 3 | 336 | 0 | 0 | 336 | - |
| recall | full-history | 3 | 336 | 0 | 0 | 336 | - |
| recall | managed-v2 | 3 | 389 | 942 | 3 | 1331 | 1 |
| recall | managed-v3 | 3 | 391 | 1589 | 3 | 1980 | 1 |
| recall | managed-v4 | 3 | 336 | 563 | 1 | 899 | 1 |
| state-replacement | recent-window | 9 | 5525 | 0 | 0 | 5525 | - |
| state-replacement | full-history | 9 | 6418 | 0 | 0 | 6418 | - |
| state-replacement | managed-v2 | 9 | 5128 | 2947 | 9 | 8075 | 1 |
| state-replacement | managed-v3 | 9 | 5727 | 4927 | 9 | 10654 | 2 |
| state-replacement | managed-v4 | 9 | 4790 | 1763 | 3 | 6553 | 2 |
| state-invalidation | stateless | 9 | 558 | 0 | 0 | 558 | - |
| state-invalidation | recent-window | 9 | 5979 | 0 | 0 | 5979 | - |
| state-invalidation | full-history | 9 | 5353 | 0 | 0 | 5353 | - |
| state-invalidation | managed-v2 | 9 | 5985 | 3144 | 9 | 9129 | 6 |
| state-invalidation | managed-v3 | 9 | 6019 | 4856 | 9 | 10875 | 2 |
| state-invalidation | managed-v4 | 9 | 6060 | 1732 | 3 | 7792 | 2 |
| persistent-constraint | stateless | 10 | 663 | 0 | 0 | 663 | - |
| persistent-constraint | recent-window | 10 | 8295 | 0 | 0 | 8295 | - |
| persistent-constraint | full-history | 10 | 13475 | 0 | 0 | 13475 | - |
| persistent-constraint | managed-v2 | 10 | 9918 | 3835 | 10 | 13753 | 3 |
| persistent-constraint | managed-v3 | 10 | 10198 | 5505 | 10 | 15703 | 2 |
| persistent-constraint | managed-v4 | 10 | 9644 | 1750 | 3 | 11394 | 2 |
| context-growth | stateless | 10 | 676 | 0 | 0 | 676 | - |
| context-growth | recent-window | 10 | 2490 | 0 | 0 | 2490 | - |
| context-growth | full-history | 10 | 4122 | 0 | 0 | 4122 | - |
| context-growth | managed-v2 | 10 | 3475 | 4176 | 10 | 7651 | 10 |
| context-growth | managed-v3 | 10 | 2934 | 5366 | 10 | 8300 | 1 |
| context-growth | managed-v4 | 10 | 2860 | 1750 | 3 | 4610 | 1 |
| long-constraint | recent-window | 36 | 12687 | 0 | 0 | 12687 | - |
| long-constraint | full-history | 36 | 69465 | 0 | 0 | 69465 | - |
| long-constraint | managed-v4 | 36 | 14608 | 6784 | 12 | 21392 | 1 |

long-constraint : le coût cumulé de Managed v4 devient durablement inférieur à celui de Full History à partir du tour 10 (cumul final : Managed 21392, Full History 69465).
