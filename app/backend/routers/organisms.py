import json
import os
from fastapi import APIRouter, HTTPException
from models import OrganismDetail, OrganismSummary
from config import DATA_DIR

router = APIRouter(prefix="/api")

_organisms_cache: list[dict] | None = None


def _load_organisms() -> list[dict]:
    global _organisms_cache
    if _organisms_cache is None:
        path = os.path.join(DATA_DIR, "organisms.json")
        with open(path, "r", encoding="utf-8") as f:
            _organisms_cache = json.load(f)
    return _organisms_cache


@router.get("/organisms", response_model=list[OrganismSummary])
def list_organisms():
    return [
        OrganismSummary(
            organism_id=o["organism_id"],
            name_cn=o["name_cn"],
            name_scientific=o["name_scientific"],
            color=o.get("color", "#6b7280"),
        )
        for o in _load_organisms()
    ]


@router.get("/organisms/{organism_id}", response_model=OrganismDetail)
def get_organism(organism_id: str):
    for o in _load_organisms():
        if o["organism_id"] == organism_id:
            return OrganismDetail(**o)
    raise HTTPException(status_code=404, detail=f"Organism '{organism_id}' not found")
