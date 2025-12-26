from fastapi import FastAPI
from infraforge.api.routes import router

app = FastAPI(
    title="InfraForge API",
    version="0.1.0",
    description="API REST para gerenciamento de VMs no Proxmox via InfraForge",
)

@app.get("/health")
def health():
    return {"status": "ok"}

app.include_router(router)
