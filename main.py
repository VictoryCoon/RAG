import os
import sys
import uvicorn
import models.product
from fastapi import FastAPI, Depends
from fastapi.staticfiles import StaticFiles
from core.logging import log
from core.database import engine, Base, DB
from core.vectorstore import VectorStore
from sqlalchemy import text
from sqlalchemy.orm import Session
from contextlib import asynccontextmanager
from routers import product_view

@asynccontextmanager
async def lifespan(app: FastAPI):
	Base.metadata.create_all(bind=engine)
	yield

app = FastAPI(title="rag-app",lifespan=lifespan)
app.include_router(product_view.router)
app.mount("/static", StaticFiles(directory="static"), name="static")

@app.get("/ping")
def health(db: Session=Depends(DB)):
	call_database = db.execute(text("SELECT VERSION()")).scalar()
	log.info(f"DB_connection: {call_database}")
	vectorstore = VectorStore(
    	host=os.getenv("QDRANT_HOST", "qdrant"),
    	grpc_port=int(os.getenv("QDRANT_GRPC_PORT", "6334")),
    	dim=1024, # BGE-M3 기준
    	collection="product_docs"
	)
	log.info(f"qdrant_connection: {vectorstore.ping()}")
	return {"mysql": call_database}

# 최초 한번 실행: docker network create rag-net
if __name__ == "__main__":
	uvicorn.run(
		"main:app",
		host="0.0.0.0",
		port=20000,
		log_config=None,
		#ssl_certfile=settings.SSL_CERTIFILE,
		#ssl_keyfile=settings.SSL_KEYFILE,
		workers=4
	)
