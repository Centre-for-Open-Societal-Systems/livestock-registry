"""Render odk_to_livestock_intake.j2 against real-shaped ODK submissions and check the
values the registry depends on. Needs only jinja2:

    python odk/test_transform.py

odk/sample_submissions.json holds five submissions of the livestock_registry
form as ODK Central's OData API returns them (repeat groups inlined), with
Central's __system bookkeeping removed. Every check below is a bug that was
found on the dev registry's ODK data on 2026-10-09 (raw disease choices,
offspring sex defaulting to FEMALE, lost vital-event notes, breeding location
collapsing to OTHER, lower-case farmer gender, records entering as CONFIRMED).
"""
import json
import os
import sys

import jinja2

HERE = os.path.dirname(os.path.abspath(__file__))
TEMPLATE = os.path.join(
    HERE, "..", "livestock-extension", "src", "openg2p_registry_livestock_extension",
    "templates", "odk_to_livestock_intake.j2",
)
SAMPLE = os.path.join(HERE, "sample_submissions.json")

SECTIONS = (
    "ls_survey_personnel", "livestock_farmer_lookup", "ls_livestock_location", "ls_animal_details",
    "ls_health_event_details", "ls_vaccination_details",
    "ls_vital_event_details", "ls_breeding_details",
)
# The country pack's LIVESTOCK_SPECIES and LIVESTOCK_BREED codes (openg2p-data ETH-OAN),
# the breeds by their species attribute.
SPECIES = {"CATTLE", "GOATS", "SHEEP", "POULTRY", "CAMELS", "DONKEY", "HORSE", "MULE", "PIG", "BEEHIVE",
           "EQUINES", "OTHER"}
# The country pack's LIVESTOCK_DISEASE codes (openg2p-data ETH-OAN after the Gen1 review: one
# value per disease, the Gen1 code where Gen1 has the disease).
DISEASES = {"LIVESTOCK_DISEASE_BLOAT", "LIVESTOCK_DISEASE_COCCIDIOSIS", "LIVESTOCK_DISEASE_DIARRHOEA",
            "LIVESTOCK_DISEASE_ENTEROTOXAEMIA_DISEASE", "LIVESTOCK_DISEASE_FOWL_POX_DISEASE",
            "LIVESTOCK_DISEASE_FOWL_TYPHOID_DISEASE", "LIVESTOCK_DISEASE_GUMBORO_DISEASE",
            "LIVESTOCK_DISEASE_NEWCASTLE_DISEASE", "LIVESTOCK_DISEASE_OTHER_DISEASE",
            "LIVESTOCK_DISEASE_PASTEURELLOSIS", "LIVESTOCK_DISEASE_RABIES",
            "LIVESTOCK_DISEASE_RETAINED_PLACENTA", "african_horse_sickness", "anthrax", "blackleg",
            "bovine_pasteurellosis", "bovine_tuberculosis", "brucellosis", "camel_mange", "camel_pox",
            "cbpp", "ccpp", "colic", "ectoparasitosis", "endoparasitosis", "epizootic_lymphangitis",
            "fasciolosis", "fmd", "foot_rot", "glanders", "heart_water", "lsd", "mastitis", "orf",
            "ovine_pasteurellosis", "ppr", "sgp", "strangles", "trypanosomiasis"}
BREEDS_BY_SPECIES = {
    "CATTLE": {"BREED_CATTLE_BORAN", "BREED_CATTLE_FOGERA", "BREED_CATTLE_HORRO", "BREED_CATTLE_SHEKO", "BREED_CATTLE_BEGAIT", "BREED_CATTLE_ARSI", "BREED_CATTLE_BARKA", "BREED_CATTLE_LOCAL_ZEBU", "BREED_CATTLE_HOLSTEIN_FRIESIAN_CROSS", "BREED_CATTLE_JERSEY_CROSS"},
    "SHEEP": {"BREED_SHEEP_MENZ", "BREED_SHEEP_AFAR", "BREED_SHEEP_BLACKHEAD_SOMALI", "BREED_SHEEP_HORRO", "BREED_SHEEP_BONGA", "BREED_SHEEP_WASHERA", "BREED_SHEEP_DORPER_CROSS", "BREED_SHEEP_LOCAL"},
    "GOATS": {"BREED_GOAT_AFAR", "BREED_GOAT_ABERGELE", "BREED_GOAT_BEGAIT", "BREED_GOAT_CENTRAL_HIGHLAND", "BREED_GOAT_LONG_EARED_SOMALI", "BREED_GOAT_WOITO_GUJI", "BREED_GOAT_BOER_CROSS", "BREED_GOAT_LOCAL"},
    "CAMELS": {"BREED_CAMEL_SOMALI", "BREED_CAMEL_AFAR", "BREED_CAMEL_LOCAL"},
    "DONKEY": {"BREED_DONKEY_ABYSSINIAN", "BREED_DONKEY_SINNAR", "BREED_DONKEY_LOCAL"},
    "HORSE": {"BREED_HORSE_ABYSSINIAN", "BREED_HORSE_OROMO", "BREED_HORSE_LOCAL"},
    "MULE": {"BREED_MULE_LOCAL"},
    "POULTRY": {"BREED_POULTRY_BOVANS_BROWN", "BREED_POULTRY_ISA_BROWN", "BREED_POULTRY_SASSO", "BREED_POULTRY_KOEKOEK", "BREED_POULTRY_WHITE_LEGHORN_CROSS", "BREED_POULTRY_LOCAL_CHICKEN"},
    "PIG": {"BREED_PIG_LARGE_WHITE", "BREED_PIG_LANDRACE", "BREED_PIG_LOCAL"},
    "BEEHIVE": {"BREED_BEEHIVE_APIS_MELLIFERA_SCUTELLATA"},
}
BREEDS = {"BREED_IMPROVED", "BREED_LOCAL", "BREED_HYBRID"} | set().union(*BREEDS_BY_SPECIES.values())
LOCATIONS = {"HOME", "VETERINARY", "MARKET", "FIELD", "QUARANTINE_CENTER", "OTHER"}


def render(template, submission):
    return json.loads(template.render(expanded=submission))


def check(cond, message, failures):
    if not cond:
        failures.append(message)


def main():
    template = jinja2.Template(open(TEMPLATE, encoding="utf-8").read())
    subs = json.load(open(SAMPLE, encoding="utf-8"))["value"]
    failures = []
    for sub in subs:
        out = render(template, sub)
        name = out["livestock_farmer_lookup"][0]["farmer_id"]
        for s in SECTIONS:
            check(s in out and isinstance(out[s], list), f"{name}: section {s} missing", failures)
        record = out["livestock_farmer_lookup"][0]
        check(record["state"] == "DRAFT", f"{name}: livestock record state {record['state']!r}, expected DRAFT (the approval ladder starts there)", failures)
        loc = out["ls_livestock_location"][0]
        chain = [h["level_value_id"] for h in loc["geo_code_hierarchy_json"]["hierarchy"]]
        want_chain = [sub["location"][k] for k in ("region_code", "zone_code", "woreda_code", "kebele_code")]
        check(chain == want_chain, f"{name}: location hierarchy {chain} != {want_chain}", failures)
        for a in out["ls_animal_details"]:
            check("state" not in a, f"{name}: animal row carries a state ({a.get('state')!r})", failures)
            check(a["species"] in SPECIES, f"{name}: species {a['species']!r} not a LIVESTOCK_SPECIES code of the pack", failures)
            check(a["breed"] in BREEDS, f"{name}: breed {a['breed']!r} not a LIVESTOCK_BREED code of the pack", failures)
            check(a["gender"] in ("SEX_MALE", "SEX_FEMALE", "SEX_MIXED"), f"{name}: animal gender {a['gender']!r}", failures)
        for h in out["ls_health_event_details"]:
            d = h["disease_type"]
            check(d is None or (isinstance(d, list) and all(c in DISEASES for c in d)), f"{name}: health disease {d!r} not a list of registry codes", failures)
            check(h["event_type"] == "DISEASE" or d is None, f"{name}: {h['event_type']} health event carries disease {d!r}", failures)
            check(h["location"] in LOCATIONS, f"{name}: health location {h['location']!r}", failures)
        for v in out["ls_vaccination_details"]:
            check(v["vaccine_type"].startswith("VACCINE_TYPE_"), f"{name}: vaccine {v['vaccine_type']!r} not a registry code", failures)
        for e in out["ls_vital_event_details"]:
            d = e["disease_type"]
            check(d is None or (isinstance(d, list) and all(c in DISEASES for c in d)), f"{name}: vital disease {d!r} not a list of registry codes", failures)
            if e["event_type"] == "BIRTH":
                check(e["offspring_gender"] in ("SEX_MALE", "SEX_FEMALE", "SEX_MIXED"), f"{name}: birth offspring_gender {e['offspring_gender']!r}", failures)
            else:
                check(e["offspring_gender"] is None, f"{name}: {e['event_type']} event has offspring_gender {e['offspring_gender']!r}", failures)
            check(e["location"] in LOCATIONS, f"{name}: vital location {e['location']!r}", failures)
        for b in out["ls_breeding_details"]:
            check(b["event_type"] in ("AI", "NATURAL"), f"{name}: breeding type {b['event_type']!r}", failures)
            check(b["location"] in LOCATIONS, f"{name}: breeding location {b['location']!r}", failures)

    # Targeted cases on top of the real data: every form choice must map.
    base = json.loads(json.dumps(subs[0]))
    animal = base["livestock"][0]
    animal["vital_events"] = [{"vital_event_type": "disease", "date": "2026-10-01",
                               "disease_details": {"disease_type": d}} for d in (
        "contagious_bovine_pleuropneumonia", "foot_and_mouth_disease", "gumboro", "bovine_tuberculosis",
        "sheep_and_goat_pox", "lumpy_skin_disease", "peste_des_petits_ruminants", "african_horse_sickness")]
    animal["vital_events"].append({"vital_event_type": "birth", "date": "2026-10-01", "vital_event_details": "twins",
                                   "birth_details": {"offspring_count": 2, "sex_of_offspring": "male"}})
    animal["breeding_events"] = [{"breeding_event_type": "natural_breeding", "breeding_date": "2026-09-01", "location": "field"}]
    animal["vaccinations"] = [{"vaccine": v, "vaccination_date": "2026-09-01"} for v in (
        "contagious_bovine_pleuropneumonia", "foot_and_mouth_disease", "lumpy_skin_disease",
        "contagious_caprine_pleuropneumonia", "peste_des_petits_ruminants", "african_horse_sickness", "sheep_and_goat_pox")]
    animal["species_id"] = "cattle"
    out = render(template, base)
    got = [e["disease_type"] for e in out["ls_vital_event_details"] if e["event_type"] == "DISEASE"]
    want = [["cbpp"], ["fmd"], ["LIVESTOCK_DISEASE_GUMBORO_DISEASE"], ["bovine_tuberculosis"], ["sgp"], ["lsd"], ["ppr"],
            ["african_horse_sickness"]]
    check(got == want, f"disease mapping: {got} != {want}", failures)
    birth = [e for e in out["ls_vital_event_details"] if e["event_type"] == "BIRTH"][0]
    check(birth["offspring_gender"] == "SEX_MALE", f"sex_of_offspring male -> {birth['offspring_gender']!r}", failures)
    check(birth["notes"] == "twins", f"vital_event_details -> notes {birth['notes']!r}", failures)
    check(out["ls_breeding_details"][0]["location"] == "FIELD", f"breeding location field -> {out['ls_breeding_details'][0]['location']!r}", failures)
    got_v = [v["vaccine_type"] for v in out["ls_vaccination_details"]]
    want_v = ["VACCINE_TYPE_CBPP", "VACCINE_TYPE_FMD_CATTLE", "VACCINE_TYPE_LSD", "VACCINE_TYPE_CCPP",
              "VACCINE_TYPE_PPR_GOAT", "VACCINE_TYPE_AHS", "VACCINE_TYPE_SGP_GOAT"]
    check(got_v == want_v, f"vaccine mapping: {got_v} != {want_v}", failures)
    # An unknown disease is passed through untouched, so the registry rejects it with its own message.
    animal["vital_events"] = [{"vital_event_type": "disease", "date": "2026-10-01", "disease_details": {"disease_type": "not_a_disease"}}]
    out = render(template, base)
    check(out["ls_vital_event_details"][0]["disease_type"] == ["not_a_disease"], "unknown disease was relabelled", failures)
    # Several diseases ticked on one event (select_multiple, space separated): each mapped, repeats dropped, order kept.
    animal["vital_events"] = [{"vital_event_type": "disease", "date": "2026-10-01",
                               "disease_details": {"disease_type": "foot_and_mouth_disease anthrax fmd"}}]
    animal["health_events"] = [{"health_event_type": "disease", "date_onset": "2026-10-01",
                                "disease_type": "lumpy_skin_disease peste_des_petits_ruminants"}]
    out = render(template, base)
    check(out["ls_vital_event_details"][0]["disease_type"] == ["fmd", "anthrax"], f"several vital diseases -> {out['ls_vital_event_details'][0]['disease_type']!r}", failures)
    got_h = [h["disease_type"] for h in out["ls_health_event_details"] if h["event_type"] == "DISEASE"]
    check(got_h == [["lsd", "ppr"]], f"several health diseases -> {got_h!r}", failures)

    check_breed_map(template, base, failures)
    check_without_fayda(template, base, failures)

    if failures:
        print("FAIL")
        for f in failures:
            print(" -", f)
        sys.exit(1)
    print(f"OK: {len(subs)} sample submissions + targeted cases")


def check_without_fayda(template, base, failures):
    """Form v11: the Fayda Alias Number is optional. A farmer without one (the question left
    blank, so ODK omits it or sends null) is sent with the Farmer ID alone."""
    for blank in ("omitted", None, ""):
        farmer = dict(base["farmer"])
        if blank == "omitted":
            farmer.pop("fayda_fan_id", None)
        else:
            farmer["fayda_fan_id"] = blank
        out = render(template, {**base, "farmer": farmer})
        for section in ("livestock_farmer_lookup", "ls_livestock_location"):
            row = out[section][0]
            check(row["farmer_id"] == farmer["farmer_id"], f"no Fayda Alias Number ({blank!r}): {section} farmer_id {row['farmer_id']!r}", failures)
            check(row["fayda_fan_id"] is None and row["fayda_fin"] is None,
                  f"no Fayda Alias Number ({blank!r}): {section} has FAN {row['fayda_fan_id']!r} / FIN {row['fayda_fin']!r}", failures)


def check_breed_map(template, base, failures):
    """Every species and breed choice of the form must land on a pack code: the
    species on LIVESTOCK_SPECIES, the breed on the LIVESTOCK_BREED breed of that
    species (cattle "boran" -> BREED_CATTLE_BORAN)."""
    form = os.path.join(os.path.dirname(__file__), "breed_choices.csv")
    rows = [line.strip().split(",") for line in open(form, encoding="utf-8") if line.strip() and not line.startswith("species")]
    sub = json.loads(json.dumps(base))
    animal = sub["livestock"][0]
    for key in ("vital_events", "breeding_events", "vaccinations", "health_events"):
        animal[key] = []
    for species, name in rows:
        animal["species_id"], animal["breed"] = species, name
        out = render(template, sub)["ls_animal_details"][0]
        check(out["species"] in SPECIES, f"species choice {species} -> {out['species']!r}", failures)
        check(out["breed"] in BREEDS_BY_SPECIES.get(out["species"], set()),
              f"breed choice {species}/{name} -> {out['breed']!r}, not a breed of {out['species']!r}", failures)


if __name__ == "__main__":
    main()
