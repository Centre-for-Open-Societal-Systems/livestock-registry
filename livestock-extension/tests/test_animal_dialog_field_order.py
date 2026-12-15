"""The Livestock Details dialog asks Species and Breed before the Ear Tag."""

from seed_rows import sections, widgets


def test_species_and_breed_lead_the_animal_table():
    (table,) = [w for w in widgets(sections()["livestock_animal_details_section_01"])
                if w.get("widget-id") == "ls_animal_details_table"]
    assert [c["column-key"] for c in table["widget-data-columns"][:2]] == ["species", "breed"]
