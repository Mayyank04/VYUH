"""Central API v1 router registration for all VYUH domain modules."""

from fastapi import APIRouter

from app.api.v1.analyst_campaigns import router as analyst_campaigns_router
from app.api.v1.analyst_evidence import router as analyst_evidence_router
from app.api.v1.analyst_incidents import router as analyst_incidents_router
from app.api.v1.analyst_intelligence import router as analyst_intelligence_router
from app.api.v1.analyst_response import router as analyst_response_router
from app.api.v1.analyst_risk import router as analyst_risk_router
from app.api.v1.analyst_threatgraph import router as analyst_threatgraph_router
from app.api.v1.auth import router as auth_router
from app.api.v1.evidence import router as evidence_router
from app.api.v1.incidents import router as incidents_router
from app.api.v1.scanner import router as scanner_router
from app.api.v1.users import router as users_router

api_v1_router = APIRouter(prefix="/api/v1")

api_v1_router.include_router(auth_router)
api_v1_router.include_router(users_router)
api_v1_router.include_router(scanner_router)
api_v1_router.include_router(incidents_router)
api_v1_router.include_router(analyst_incidents_router)
api_v1_router.include_router(evidence_router)
api_v1_router.include_router(analyst_evidence_router)
api_v1_router.include_router(analyst_threatgraph_router)
api_v1_router.include_router(analyst_campaigns_router)
api_v1_router.include_router(analyst_risk_router)
api_v1_router.include_router(analyst_intelligence_router)
api_v1_router.include_router(analyst_response_router)
