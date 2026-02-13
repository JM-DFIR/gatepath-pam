from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from contextlib import asynccontextmanager

# --- 1. IMPORT ROUTERS ---
from app.api import auth, admin, systems, requests 
from app.core.config import settings
from app.core.database import engine
from app.models.database import Base

@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application Lifecycle Manager"""
    print("\n🚀 INITIALIZING GATEPATH GOVERNANCE ENGINE...")
    
    # 1. Database Check
    try:
        Base.metadata.create_all(bind=engine)
        print("✅ Database Connection: ESTABLISHED")
        print("✅ Schema Synchronization: COMPLETE")
    except Exception as e:
        print(f"❌ Database Connection Failed: {e}")
    
    # 2. Endpoint Audit
    print("\n📡 REGISTERED ROUTES:")
    for route in app.routes:
        if hasattr(route, "path"):
            print(f"   - {route.path}")
            
    print("\n✅ SYSTEM OPERATIONAL. LISTENING FOR REQUESTS...\n")
    yield
    print("🛑 Shutting down GatePath...")

app = FastAPI(
    title="GatePath PASGP",
    description="Zero-Trust Privileged Access Management System",
    version="1.0.0",
    lifespan=lifespan
)

# --- 2. SECURITY CONFIGURATION ---
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"], # Dev only. Restrict in Prod.
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.get("/health")
async def health_check():
    return {"status": "healthy", "service": "GatePath API"}

# --- 3. REGISTER ROUTERS ---
app.include_router(auth.router, prefix="/auth", tags=["Authentication"])
app.include_router(admin.router, prefix="/api/admin", tags=["Governance Console"])
app.include_router(systems.router, prefix="/api/systems", tags=["System Catalog"])
app.include_router(requests.router, prefix="/api/requests", tags=["Access Requests"])

@app.get("/")
async def root():
    return {
        "application": "GatePath PASGP",
        "version": "1.0.0",
        "status": "operational"
    }