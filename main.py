import os
import requests
from fastapi import FastAPI, HTTPException, Depends
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from pydantic import BaseModel, Field
from typing import List
from langchain_google_genai import GoogleGenerativeAIEmbeddings, ChatGoogleGenerativeAI
from langchain_community.vectorstores import FAISS
from langchain_community.document_loaders import UnstructuredFileLoader
from langchain_text_splitters import RecursiveCharacterTextSplitter
from langchain_core.prompts import ChatPromptTemplate
from langchain_core.runnables import RunnablePassthrough
from langchain_core.output_parsers import StrOutputParser
from dotenv import load_dotenv

load_dotenv()

if os.getenv("GOOGLE_API_KEY") is None:
    raise ValueError("GOOGLE_API_KEY not found in .env file. Please create it.")

EXPECTED_TOKEN = "a3ea6de92d7b919abfb105254eacf1ae1f661734c0f5efacf1287672fa727d0f"
auth_scheme = HTTPBearer()
app = FastAPI(title="SARATHI-AI")

def verify_token(credentials: HTTPAuthorizationCredentials = Depends(auth_scheme)):
    if credentials.scheme != "Bearer" or credentials.credentials != EXPECTED_TOKEN:
        raise HTTPException(
            status_code=401,
            detail="Invalid or missing authentication token",
            headers={"WWW-Authenticate": "Bearer"},
        )
    return credentials

class SubmissionRequest(BaseModel):
    documents: str = Field(..., description="URL of the PDF document to process.")
    questions: List[str] = Field(..., description="List of questions to answer based on the document.")

class SubmissionResponse(BaseModel):
    answers: List[str]

def process_document_and_answer(doc_url: str, questions: List[str]) -> List[str]:
    try:
        response = requests.get(doc_url)
        response.raise_for_status()
        temp_doc_path = "temp_policy_document"
        with open(temp_doc_path, "wb") as f:
            f.write(response.content)
    except requests.RequestException as e:
        raise HTTPException(status_code=400, detail=f"Failed to download document: {e}")

    loader = UnstructuredFileLoader(temp_doc_path)
    docs = loader.load()
    text_splitter = RecursiveCharacterTextSplitter(chunk_size=1000, chunk_overlap=200)
    splits = text_splitter.split_documents(docs)
    
    embeddings = GoogleGenerativeAIEmbeddings(model="models/embedding-001")
    vectorstore = FAISS.from_documents(documents=splits, embedding=embeddings)
    retriever = vectorstore.as_retriever()

    prompt = ChatPromptTemplate.from_template("""
    You are an expert at reading and understanding insurance policy documents.
    Answer the following question based only on the provided context.
    If the answer is not in the context, state that clearly.
    Provide a direct and concise answer.

    Context:
    {context}

    Question:
    {question}

    Answer:
    """)
    
    llm = ChatGoogleGenerativeAI(model="gemini-1.5-pro-latest", temperature=0)

    rag_chain = (
        {"context": retriever, "question": RunnablePassthrough()}
        | prompt
        | llm
        | StrOutputParser()
    )

    answers = []
    for question in questions:
        answer = rag_chain.invoke(question)
        answers.append(answer)
        
    os.remove(temp_doc_path)
    
    return answers

@app.post("/api/v1/hackrx/run", response_model=SubmissionResponse)
async def run_submission(request_body: SubmissionRequest, token: str = Depends(verify_token)):
    try:
        answers = process_document_and_answer(request_body.documents, request_body.questions)
        return {"answers": answers}
    except HTTPException as e:
        raise e
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"An internal error occurred: {str(e)}")
