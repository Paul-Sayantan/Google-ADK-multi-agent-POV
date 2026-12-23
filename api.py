from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

from run_agent import ask_agent

app = FastAPI()

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://127.0.0.1:5500"],
    allow_credentials= True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# tells FastAPI to expect json containing both the order_id and the question
class SupportRequest(BaseModel):  
    order_id:str
    question:str

@app.post("/support")
async def support(request: SupportRequest):
    response = await ask_agent(
        request.order_id,
        request.question
    )
    return {"response": response}
