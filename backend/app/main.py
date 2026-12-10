from fastapi import FastAPI

app = FastAPI(
    title="Internship Aggregator API",
    description="Discover and track internship opportunities from permitted sources.",
    version="0.1.0",
)


@app.get("/", tags=["system"])
def root() -> dict[str, str]:
    return {
        "name": "Internship Aggregator API",
        "status": "running",
        "docs": "/docs",
    }


@app.get("/health", tags=["system"])
def health() -> dict[str, str]:
    return {"status": "ok"}
