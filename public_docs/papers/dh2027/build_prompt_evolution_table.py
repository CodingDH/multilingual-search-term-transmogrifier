"""Build the DH2027 production and experimental prompt genealogy table."""
from pathlib import Path

import pandas as pd
from great_tables import GT, md


def main():
    """Check revised excerpts against the registry and export Table 1 as HTML."""
    paper = Path(__file__).resolve().parent
    registry_path = paper.parents[2] / "datasets/metadata_files/prompt_registry.csv"
    registry = pd.read_csv(registry_path).fillna("").set_index("prompt_id")
    rows = [
        ("Minimal", "p_min_01", "Revised minimal", "p_min_02", "—",
         "Make the rationale request explicit and specify JSON-only output.",
         "Provide your translation and rationale."),
        ("Fluent speaker", "p_fsp_01", "Fluent scholar", "p_fsc_01",
         "Fluent speaker only; scholar only",
         "Distinguish target-language fluency from disciplinary expertise.",
         "You are a {term_source} scholar and a fluent {language_name} speaker."),
        ("GitHub searcher", "p_ghs_01", "Revised GitHub searcher", "p_ghs_02", "—",
         "Frame the translation as a query for multilingual discovery.",
         "for use as a search query to identify relevant activity"),
        ("Judge", "p_jdg_01", "Revised judge", "p_jdg_02",
         "Labels only; initial source descriptions (fixed-evidence pilot)",
         "Describe where candidates came from without treating agreement as proof of usage or retrieval.",
         "Do not infer established usage or successful retrieval from source agreement alone."),
    ]
    records = []
    for historical, old_id, revised, new_id, experimental, motivation, excerpt in rows:
        current = registry.loc[new_id]
        if old_id not in registry.index or not any(
            excerpt in current[field] for field in ("system_prompt_template", "user_prompt_template")
        ):
            raise ValueError(f"Prompt genealogy does not match the registry: {old_id}, {new_id}")
        records.append({
            "historical": f"**{historical}**<br>`{old_id}`",
            "revised": f"**{revised}**<br>`{new_id}`<br>“{excerpt}”",
            "experimental": experimental,
            "motivation": motivation,
        })

    table = (
        GT(pd.DataFrame(records))
        .tab_header(title="Table 1. Evolution of the Coding DH prompts")
        .cols_label(
            historical="Historical prompt",
            revised="Revised production prompt and excerpt",
            experimental="Additional experimental conditions",
            motivation="Motivation",
        )
        .fmt_markdown(columns=["historical", "revised"])
        .tab_source_note(md(
            "Excerpts come from the revised production templates; braces indicate placeholders. "
            "The historical fluent-speaker prompt already invoked a scholar role; the speaker-only "
            "condition is a separate experiment. The revised judge framing was also tested in the pilot. "
            "See the [full production prompt registry](../../../../datasets/metadata_files/prompt_registry.csv)."
        ))
        .tab_options(table_width="100%", table_font_size="15px", data_row_padding="9px")
    )
    (paper / "figures/table01_prompt_evolution.html").write_text(table.as_raw_html(), encoding="utf-8")


if __name__ == "__main__":
    main()
