"""Functional-ID affixes per register.

The platform allocates the numeric part; this only decides what it is wrapped in,
and only for registers whose definition has functional_id_generation_required.
In the seed that is Livestock alone (`LS-`).

Farmer does not generate IDs. Its functional ID is the Farmer Registry's
`farmer_id` (`FR-` followed by ten digits, or twelve for IDs issued earlier),
copied in when the Farmer record is added; patch_farmer_register_external_identifier.sql
switches generation off, and adding a Farmer is refused if it is switched back on.
The `FR-` entry below is therefore not used. Animal and the event registers do not
generate IDs either; their entries are kept in case one is switched on.

The OAN ID on a livestock holding is a different identifier again (e.g.
FR-123456789012-ABEBE-001, from the Odoo module's `_generate_oan_id`). It is
carried as `oan_id`, is not allocated here, and nothing in this registry fills it.
"""

from openg2p_fastapi_common.service import BaseService
from openg2p_registry_core.interfaces import G2PIdGeneratorInterface, IdAffix
from openg2p_registry_core.models.g2p_register import G2PRegister


class G2PIdGeneratorService(BaseService, G2PIdGeneratorInterface):

    def generate_prefix_suffix(
        self, g2p_register: G2PRegister, register_mnemonic: str
    ) -> IdAffix:
        mnemonic = (register_mnemonic or "").lower()

        if mnemonic == "farmer":
            return IdAffix(prefix="FR-", suffix="")
        if mnemonic == "livestock":
            return IdAffix(prefix="LS-", suffix="")
        if mnemonic == "animal":
            return IdAffix(prefix="AN-", suffix="")
        if mnemonic == "healthevent":
            return IdAffix(prefix="HE-", suffix="")
        if mnemonic == "vaccination":
            return IdAffix(prefix="VC-", suffix="")
        if mnemonic == "vitalevent":
            return IdAffix(prefix="VE-", suffix="")
        if mnemonic == "breeding":
            return IdAffix(prefix="BR-", suffix="")
        if mnemonic == "retagging":
            return IdAffix(prefix="RT-", suffix="")
        if mnemonic == "vaccineschedule":
            return IdAffix(prefix="VS-", suffix="")
        if mnemonic == "auditlog":
            return IdAffix(prefix="AL-", suffix="")

        return IdAffix(prefix="DEFAULT-", suffix="")
