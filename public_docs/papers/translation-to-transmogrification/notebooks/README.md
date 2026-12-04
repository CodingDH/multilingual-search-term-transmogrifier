# DHQ historical analysis notebooks

These are the nine main notebooks from the last committed pre-revision checkout, pinned to `bf12ba45f15b35c2b92f32df7b96c5085a2cf650`. That revision retains the original per-prompt Digital Humanities files and its matching analysis scripts and public derived inputs. It is the historical baseline available in this repository, not a claim that every published number has been independently reproduced. The living notebooks at the repository root remain unchanged.

From the repository root, create the detached sibling checkout once:

```bash
git worktree add --detach "../$(basename "$(pwd)")-dhq-snapshot" bf12ba45f15b35c2b92f32df7b96c5085a2cf650
```

Open these copies from the main checkout with a fresh kernel. They resolve public inputs and Python modules from the pinned sibling checkout and reject changes under its scripts or datasets directories. Figures produced on rerun go to the sibling checkout rather than replacing publication assets in the main checkout.

Notebook 09 also requires a separately preserved **private DHQ search export**. Set `DHQ_SEARCH_EXPORT_DIR` before launching Jupyter to the directory holding the DHQ copies of `repositories.csv`, `issues.csv`, `users.csv`, and `term_reviews.csv`. The notebook checks these filenames, not the export's identity: use the archived DHQ export, not the latest one. The export is not included or pinned by Git. If it was not retained, an exact rerun of Notebook 09 cannot be claimed.

- [01 language exploration](01_language_exploration.ipynb)
- [02 translation overview](02_translation_overview.ipynb)
- [03 baseline services](03_baseline_services.ipynb)
- [04 prompt services](04_prompt_services.ipynb)
- [05 translation projection](05_translation_projection.ipynb)
- [06 rationale classification](06_rationale_classification.ipynb)
- [07 definitional patterns](07_definitional_patterns.ipynb)
- [08 disagreement patterns](08_disagreement_patterns.ipynb)
- [09 search results](09_search_results.ipynb)
