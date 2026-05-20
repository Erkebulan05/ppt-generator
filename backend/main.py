from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from db.database import Base, engine
from api import auth, presentation, project

# Create all DB tables on startup
Base.metadata.create_all(bind=engine)

app = FastAPI(
    title="PPT Generator API",
    description="Generate AI-powered presentations",
    version="1.0.0"
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],   
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth.router)
app.include_router(presentation.router)
app.include_router(project.router)


@app.get("/")
def root():
    return {"status": "ok", "message": "PPT Generator API is running"}