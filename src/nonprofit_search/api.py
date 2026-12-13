from fastapi import FastAPI
from fastapi.responses import JSONResponse

from .infrai_gateway import InfraiError, InfraiGateway
from .models import IndexRequest, IndexResult, SearchRequest, SearchResult
from .search_service import NonprofitSearch


app = FastAPI(title="Nonprofit content search")


def service() -> NonprofitSearch:
    return NonprofitSearch(InfraiGateway())


@app.exception_handler(InfraiError)
async def infrai_error_handler(_request, exc: InfraiError):
    status = exc.status_code if 400 <= exc.status_code < 500 else 502
    return JSONResponse(
        status_code=status,
        content={"detail": {"code": exc.code, "message": str(exc)}},
    )


@app.post("/content/index", response_model=IndexResult)
def index_content(request: IndexRequest) -> IndexResult:
    return service().index(request.records)


@app.post("/content/search", response_model=SearchResult)
def search_content(request: SearchRequest) -> SearchResult:
    return service().search(request)
