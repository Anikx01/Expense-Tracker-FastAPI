from fastapi import FastAPI

import models
from database import engine
from router import auth, transactions

models.Base.metadata.create_all(bind=engine)

app = FastAPI(
    title="Personal Expense Tracker API",
    description="API for tracking personal income and expenses with JWT authentication.",
    version="1.0.0",
)

app.include_router(auth.router)
app.include_router(transactions.router)


@app.get("/", tags=["Health"])
def root():
    return {"message": "Expense Tracker API is running"}
