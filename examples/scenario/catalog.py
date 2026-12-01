"""Fixed catalog of reviewed, bundled synthetic scenarios."""
from dataclasses import dataclass


@dataclass(frozen=True)
class CatalogEntry:
    id: str
    title: str
    description: str
    contract_test: str
    combined_test: str
    contract_count: int = 5
    integration_count: int = 1


CATALOG = {
    item.id: item for item in (
        CatalogEntry("climate-recovery", "Climate recovery",
                     "Unavailable sensor, followed by recovery.",
                     "test_contract.py", "test_shared_climate_recovery"),
        CatalogEntry("climate-frozen", "Frozen sensor recovery",
                     "Frozen measurement, followed by a changed reading.",
                     "test_frozen_contract.py", "test_shared_climate_frozen"),
    )
}


def public_catalog():
    return [{"id": item.id, "title": item.title, "description": item.description,
             "tests": item.contract_count + item.integration_count}
            for item in CATALOG.values()]
