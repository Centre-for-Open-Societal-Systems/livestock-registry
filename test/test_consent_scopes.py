"""Guard: a partner's consented search of the Livestock register can return its data.

Since platform 1.3 a consent names data scopes the registry publishes (<controller>.<section mnemonic>, made from
the register sections; Livestock ships no catalogue of its own) and the partner API filters the record to their
fields before the outgoing template renders it. It also returns a record only when the record is the consented
person's: by default the record's own IDs are compared, which for a holding never are the farmer's, so the chart
names the holding's farmer columns.
"""

import json
import re

import yaml
from jinja2 import Environment

from test_metadata_consistency import EXT, ROOT, REGISTER_METADATA, definitions, models

VALUES = ROOT / "helm/openg2p-livestock-registry/values.yaml"


def outgoing_template():
    """The file name of the Livestock register's outgoing template."""
    livestock = next(i for i, (mnemonic, _) in definitions().items() if mnemonic == "Livestock")
    bindings = (EXT / "meta_data/registry-outbound-messages-templates/outgoing_templates.sql").read_text()
    documents = dict(re.findall(r"\('([0-9a-f-]{36})','([^']+)','templates'",
                                (REGISTER_METADATA / "g2p_registry_documents.sql").read_text()))
    (document,) = re.findall(rf"\('[^']+','[0-9a-f-]+','{livestock}','([0-9a-f-]+)'", bindings)
    return documents[document]


def template_keys():
    template = (EXT / "templates" / outgoing_template()).read_text(encoding="utf-8")
    return set(json.loads(Environment().from_string(template).render()))


def test_the_outgoing_template_carries_the_livestock_sections():
    assert outgoing_template() == "openg2p_livestock_to_dci.json.j2"
    assert {"livestock_details", "animal_details", "breeding_details"} <= template_keys()


def test_the_consent_subject_is_looked_up_in_columns_of_the_holding():
    partner_api = yaml.safe_load(VALUES.read_text(encoding="utf-8"))["registry"]["partnerApi"]["envVars"]
    fields = json.loads(partner_api["REGISTRY_PARTNER_API_DCI_CONSENT_SUBJECT_FIELDS"])
    registers, _ = models()
    assert {"farmer_id", "fayda_fan_id"} <= set(fields["Livestock"]) <= registers["Livestock"]


def test_a_partner_can_search_a_holding_by_its_farmer():
    partner_api = yaml.safe_load(VALUES.read_text(encoding="utf-8"))["registry"]["partnerApi"]["envVars"]
    id_columns = json.loads(partner_api["REGISTRY_PARTNER_API_DCI_ID_TYPE_COLUMNS"])
    searchable = set(json.loads(partner_api["REGISTRY_PARTNER_API_DCI_ALLOWED_SEARCH_FIELDS"]))
    registers, _ = models()
    assert (id_columns["FARMER_ID"], id_columns["UIN"]) == ("farmer_id", "fayda_fan_id")
    assert {"farmer_id", "fayda_fan_id"} <= searchable & registers["Livestock"]
