"""LIVESTOCK_DISEASE follows the Gen1 codes of the ETH-OAN pack (openg2p-data PR #94): the ODK transform
writes the pack's codes, not the ones they replaced."""

import pathlib
import re

ROOT = pathlib.Path(__file__).resolve().parents[1] / "src" / "openg2p_registry_livestock_extension"

# Code the pack replaced, and the code it has now.
OLD_DISEASE_CODES = {'LIVESTOCK_DISEASE_AFRICAN_HORSE_SICKNESS': 'african_horse_sickness',
 'LIVESTOCK_DISEASE_ANTHRAX': 'anthrax',
 'LIVESTOCK_DISEASE_BLACKLEG': 'blackleg',
 'LIVESTOCK_DISEASE_BOVINE_TB': 'bovine_tuberculosis',
 'LIVESTOCK_DISEASE_BRUCELLOSIS': 'brucellosis',
 'LIVESTOCK_DISEASE_CAMEL_POX': 'camel_pox',
 'LIVESTOCK_DISEASE_CBPP': 'cbpp',
 'LIVESTOCK_DISEASE_CCPP': 'ccpp',
 'LIVESTOCK_DISEASE_EXTERNAL_PARASITES': 'ectoparasitosis',
 'LIVESTOCK_DISEASE_FMD': 'fmd',
 'LIVESTOCK_DISEASE_FOOT_ROT': 'foot_rot',
 'LIVESTOCK_DISEASE_INTERNAL_PARASITES': 'endoparasitosis',
 'LIVESTOCK_DISEASE_LSD': 'lsd',
 'LIVESTOCK_DISEASE_MASTITIS': 'mastitis',
 'LIVESTOCK_DISEASE_PPR': 'ppr',
 'LIVESTOCK_DISEASE_SHEEP_GOAT_POX': 'sgp',
 'LIVESTOCK_DISEASE_TRYPANOSOMIASIS': 'trypanosomiasis'}


def test_odk_writes_no_disease_code_the_pack_replaced():
    template = (ROOT / "templates" / "odk_to_livestock_intake.j2").read_text(encoding="utf-8")
    written = set(re.findall(r"'\w+': '(LIVESTOCK_DISEASE_\w+|[a-z_]+)'", template.split("{% set disease_map")[1].split("} %}")[0]))
    old = set(OLD_DISEASE_CODES)
    assert written and not written & old
    assert set(OLD_DISEASE_CODES.values()) <= written
