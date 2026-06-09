#!/usr/bin/env python3
"""
FinAgent - AI Festival 2025
Production-Ready Financial AI Agent
"""
import time
import asyncio
from contextlib import asynccontextmanager

from fastapi import FastAPI, HTTPException, Request, Query
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
import structlog

from app.core.agent import FinAgent
from app.core.monitoring import setup_monitoring, log_performance
from app.core.config import settings

# Configure structured logging
logger = structlog.get_logger()

# Global agent instance
agent = None

@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application lifespan management"""
    global agent
    
    # Startup
    logger.info("🚀 Starting FinAgent...")
    agent = FinAgent()
    await agent.initialize()
    setup_monitoring()
    logger.info("✅ FinAgent initialized successfully")
    
    yield
    
    # Shutdown
    logger.info("🛑 Shutting down FinAgent...")
    if agent:
        await agent.cleanup()

# FastAPI app with lifespan management
app = FastAPI(
    title="FinAgent - AI Festival 2025",
    description="Real-time Financial AI Agent for Stock Analysis",
    version="1.0.0",
    lifespan=lifespan
)

# CORS middleware for web access
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["GET", "POST"],
    allow_headers=["*"],
)

@app.middleware("http")
async def performance_middleware(request: Request, call_next):
    """Performance monitoring middleware"""
    start_time = time.time()
    
    response = await call_next(request)
    
    process_time = time.time() - start_time
    response.headers["X-Process-Time"] = str(process_time)
    
    # Log performance metrics
    log_performance(
        endpoint=str(request.url.path),
        method=request.method,
        response_time=process_time,
        status_code=response.status_code
    )
    
    return response

@app.get("/")
async def root():
    """Health check endpoint"""
    return {
        "service": "FinAgent",
        "status": "running",
        "version": "1.0.0",
        "timestamp": time.time()
    }

@app.get("/health")
async def health_check():
    """Detailed health check"""
    global agent
    
    if not agent:
        raise HTTPException(status_code=503, detail="Agent not initialized")
    
    health_status = await agent.health_check()
    return health_status

@app.get("/agent")
async def agent_endpoint(
    question: str = Query(..., description="Stock market question to analyze")
):
    """
    Main agent endpoint for AI Festival evaluation
    
    Required format: GET /agent?question=<your_question>
    Returns: {"answer": "response_text"}
    """
    global agent
    
    if not agent:
        raise HTTPException(status_code=503, detail="Agent not ready")
    
    if not question or not question.strip():
        raise HTTPException(status_code=400, detail="Question parameter is required")
    
    try:
        start_time = time.time()
        
        # Process question through FinAgent
        logger.info("Processing question", question=question)
        answer = await agent.process_question(question.strip())
        
        response_time = time.time() - start_time
        
        logger.info(
            "Question processed successfully",
            question=question,
            response_time=response_time,
            answer_length=len(answer)
        )
        
        # Return in required format
        return {"answer": answer}
        
    except Exception as e:
        logger.error("Error processing question", question=question, error=str(e))
        
        # Return graceful error response
        return {
            "answer": f"죄송합니다. 질문을 처리하는 중 오류가 발생했습니다: {str(e)}"
        }

@app.exception_handler(Exception)
async def global_exception_handler(request: Request, exc: Exception):
    """Global exception handler for graceful error responses"""
    logger.error("Unhandled exception", path=request.url.path, error=str(exc))
    
    return JSONResponse(
        status_code=500,
        content={
            "answer": "서비스에 일시적인 문제가 발생했습니다. 잠시 후 다시 시도해주세요."
        }
    )

if __name__ == "__main__":
    import uvicorn
    
    # Production server configuration
    uvicorn.run(
        "main:app",
        host="0.0.0.0",
        port=8000,
        workers=1,  # Single worker for state consistency
        log_level="info",
        access_log=True
    )