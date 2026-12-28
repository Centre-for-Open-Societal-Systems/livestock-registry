"""Register tab labels are lowercase translation keys with English display text.

The platform validator rejects any other tab_label when a tab is rebuilt from the
metadata cache, which made the change request search fail with SYS-ERR-001.
"""

import re

from seed_rows import rows, translations

KEY = re.compile(r"^[a-z][a-z0-9_]*$")  # G2PRegisterUITab.validate_tab_label


def seeded_tabs():
    return {r["tab_id"]: r["tab_label"] for r in rows("g2p_register_ui_tabs")}


def test_seeded_labels_are_translated_keys():
    tabs = seeded_tabs()
    assert tabs
    for tab_id, label in tabs.items():
        assert KEY.match(label), (tab_id, label)
        assert translations().get(label), label


def test_platform_validator_accepts_the_labels():
    import pytest

    tab_module = pytest.importorskip("openg2p_registry_core.models.g2p_register_tab")
    for tab_id, label in seeded_tabs().items():
        tab_module.G2PRegisterUITab(tab_id=tab_id, register_id="r", tab_label=label, tab_order=0, is_active=True)
    with pytest.raises(ValueError):
        tab_module.G2PRegisterUITab(tab_id="t", register_id="r", tab_label="Farmer", tab_order=0, is_active=True)
