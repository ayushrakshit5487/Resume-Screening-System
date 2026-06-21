"""FastAPI application entry point for the Resume Screening System.

Sets up routing, dependency injection, middleware, and unified error handling.
"""

import logging
import sys
from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse
from fastapi.exceptions import RequestValidationError

from src.exceptions import (
    FileSizeError,
    UnsupportedFormatError,
    CorruptFileError,
    NotFoundError,
    ResumeScreeningError,
)
from src.api.routes import resumes, jobs, recommendations, models, batch

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
    handlers=[logging.StreamHandler(sys.stdout)],
)
logger = logging.getLogger(__name__)

# Initialize FastAPI App
app = FastAPI(
    title="AI-Powered Resume Screening System API",
    description="Automated candidate-to-role matching using Natural Language Processing (NLP)",
    version="1.0.0",
)

# Exception Handlers

@app.exception_handler(FileSizeError)
async def file_size_error_handler(request: Request, exc: FileSizeError):
    """Handle file size boundary violations."""
    logger.error(f"FileSizeError: {str(exc)}")
    return JSONResponse(
        status_code=400,
        content={"error": "FILE_TOO_LARGE", "detail": str(exc)},
    )


@app.exception_handler(UnsupportedFormatError)
async def unsupported_format_error_handler(request: Request, exc: UnsupportedFormatError):
    """Handle unsupported file extensions."""
    logger.error(f"UnsupportedFormatError: {str(exc)}")
    return JSONResponse(
        status_code=400,
        content={"error": "UNSUPPORTED_FORMAT", "detail": str(exc)},
    )


@app.exception_handler(CorruptFileError)
async def corrupt_file_error_handler(request: Request, exc: CorruptFileError):
    """Handle corrupt or password-protected files."""
    logger.error(f"CorruptFileError: {str(exc)}")
    return JSONResponse(
        status_code=400,
        content={"error": "CORRUPT_FILE", "detail": str(exc)},
    )


@app.exception_handler(NotFoundError)
async def not_found_error_handler(request: Request, exc: NotFoundError):
    """Handle non-existent resources (e.g. ID missing)."""
    logger.error(f"NotFoundError: {str(exc)}")
    return JSONResponse(
        status_code=404,
        content={"error": "NOT_FOUND", "detail": str(exc)},
    )


@app.exception_handler(RequestValidationError)
async def validation_error_handler(request: Request, exc: RequestValidationError):
    """Handle Pydantic validation failures (JSON malformed or missing fields)."""
    logger.error(f"ValidationError: {str(exc)}")
    errors = {}
    for error in exc.errors():
        field = ".".join(map(str, error["loc"][1:])) if len(error["loc"]) > 1 else "body"
        errors[field] = error["msg"]
    return JSONResponse(
        status_code=400,
        content={"error": "VALIDATION_ERROR", "fields": errors},
    )


@app.exception_handler(Exception)
async def unhandled_exception_handler(request: Request, exc: Exception):
    """Handle unhandled internal errors, ensuring traceback is logged but not leaked."""
    logger.exception("Internal Server Error occurred during request handling.")
    return JSONResponse(
        status_code=500,
        content={"error": "INTERNAL_ERROR", "detail": "An unexpected error occurred. Please contact the administrator."},
    )


# Include Routers
app.include_router(resumes.router, tags=["Resumes"])
app.include_router(jobs.router, tags=["Job Roles"])
app.include_router(recommendations.router, tags=["Recommendations"])
app.include_router(models.router, tags=["Model Training & Evaluation"])
app.include_router(batch.router, tags=["Batch Processing"])


@app.get("/")
async def root():
    """Simple API root confirmation health check."""
    return {"message": "AI-Powered Resume Screening System API is running."}
