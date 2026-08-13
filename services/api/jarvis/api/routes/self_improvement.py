"""J.A.R.V.I.S. Self-Improvement API Routes."""

import logging
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel

from jarvis.services.self_improvement import SelfImprovementService

router = APIRouter()
service = SelfImprovementService()
logger = logging.getLogger("jarvis.api.routes.self_improvement")


class SuggestRequest(BaseModel):
    file_path: str


class ApplyRequest(BaseModel):
    file_path: str
    instruction: str
    dry_run: bool = True


class CommitRequest(BaseModel):
    file_path: str
    refactored_code: str


@router.get("/self-improve/candidates")
async def list_candidates():
    try:
        candidates = service.get_candidate_files()
        return {"ok": True, "candidates": candidates}
    except Exception as e:
        logger.exception("Failed to scan candidate files")
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/self-improve/suggest")
async def suggest_refactor(body: SuggestRequest):
    try:
        res = await service.generate_suggestions(body.file_path)
        return {"ok": True, **res}
    except FileNotFoundError as e:
        raise HTTPException(status_code=404, detail=str(e))
    except Exception as e:
        logger.exception("Failed to generate code suggestions")
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/self-improve/apply")
async def apply_refactor(body: ApplyRequest):
    try:
        res = await service.apply_refactor(body.file_path, body.instruction, body.dry_run)
        return res
    except FileNotFoundError as e:
        raise HTTPException(status_code=404, detail=str(e))
    except PermissionError as e:
        raise HTTPException(status_code=403, detail=str(e))
    except Exception as e:
        logger.exception("Failed to apply refactoring")
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/self-improve/commit")
async def commit_refactor(body: CommitRequest):
    try:
        res = await service.commit_refactor(body.file_path, body.refactored_code)
        return res
    except FileNotFoundError as e:
        raise HTTPException(status_code=404, detail=str(e))
    except PermissionError as e:
        raise HTTPException(status_code=403, detail=str(e))
    except Exception as e:
        logger.exception("Failed to commit refactoring")
        raise HTTPException(status_code=500, detail=str(e))
