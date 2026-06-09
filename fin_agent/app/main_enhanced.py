#!/usr/bin/env python3
"""
Enhanced FinAgent - AI Festival 2025
Production-Ready Financial AI Agent with Performance Optimizations
"""
import time
import asyncio
from contextlib import asynccontextmanager

from fastapi import FastAPI, HTTPException, Request, Query, BackgroundTasks
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse, StreamingResponse
import structlog

from app.core.enhanced_agent import EnhancedFinAgent
from app.core.monitoring import setup_monitoring, log_performance
from app.core.config import settings

# Configure structured logging
logger = structlog.get_logger()

# Global enhanced agent instance
enhanced_agent = None

@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application lifespan management with enhanced features"""
    global enhanced_agent
    
    # Startup
    logger.info("🚀 Starting Enhanced FinAgent with performance optimizations...")
    enhanced_agent = EnhancedFinAgent()
    await enhanced_agent.initialize()
    setup_monitoring()
    logger.info("✅ Enhanced FinAgent initialized successfully")
    
    yield
    
    # Shutdown
    logger.info("🛑 Shutting down Enhanced FinAgent...")
    if enhanced_agent:
        await enhanced_agent.cleanup()

# FastAPI app with enhanced features
app = FastAPI(
    title="Enhanced FinAgent - AI Festival 2025",
    description="High-Performance Financial AI Agent with Advanced Optimizations",
    version="2.0.0",
    lifespan=lifespan
)

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["GET", "POST"],
    allow_headers=["*"],
)

@app.middleware("http")
async def enhanced_performance_middleware(request: Request, call_next):
    """Enhanced performance monitoring middleware"""
    start_time = time.time()
    
    response = await call_next(request)
    
    process_time = time.time() - start_time
    response.headers["X-Process-Time"] = str(process_time)
    response.headers["X-Enhanced-Mode"] = str(getattr(enhanced_agent, 'enhanced_mode', False))
    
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
    """Enhanced root endpoint with performance info"""
    global enhanced_agent
    
    performance_summary = {}
    if enhanced_agent:
        performance_summary = enhanced_agent.get_agent_performance_summary()
    
    return {
        "service": "Enhanced FinAgent",
        "status": "running",
        "version": "2.0.0",
        "enhanced_mode": getattr(enhanced_agent, 'enhanced_mode', False),
        "timestamp": time.time(),
        "performance_summary": performance_summary
    }

@app.get("/health")
async def enhanced_health_check():
    """Enhanced health check with detailed performance metrics"""
    global enhanced_agent
    
    if not enhanced_agent:
        raise HTTPException(status_code=503, detail="Enhanced Agent not initialized")
    
    health_status = await enhanced_agent.health_check()
    return health_status

@app.get("/agent")
async def enhanced_agent_endpoint(
    question: str = Query(..., description="Stock market question to analyze"),
    mode: str = Query(None, description="Performance mode: ultra_fast, fast, balanced, accurate, comprehensive"),
    background_tasks: BackgroundTasks = BackgroundTasks()
):
    """
    Enhanced agent endpoint with performance optimization modes
    
    Performance Modes:
    - ultra_fast: 0.5초 목표 (캐시 + 템플릿)
    - fast: 1.0초 목표 (빠른 분석)  
    - balanced: 1.5초 목표 (균형) [기본값]
    - accurate: 2.0초 목표 (정확도 우선)
    - comprehensive: 3.0초 목표 (상세 분석)
    """
    global enhanced_agent
    
    if not enhanced_agent:
        raise HTTPException(status_code=503, detail="Enhanced Agent not ready")
    
    if not question or not question.strip():
        raise HTTPException(status_code=400, detail="Question parameter is required")
    
    try:
        start_time = time.time()
        
        # Enhanced processing with performance mode
        logger.info("Processing enhanced question", 
                   question=question, mode=mode)
        
        answer = await enhanced_agent.process_question(
            question.strip(), 
            performance_mode=mode
        )
        
        response_time = time.time() - start_time
        
        logger.info(
            "Enhanced question processed successfully",
            question=question,
            mode=mode,
            response_time=response_time,
            answer_length=len(answer)
        )
        
        # Background task: update performance statistics
        background_tasks.add_task(
            _update_performance_stats, 
            response_time, mode, len(answer)
        )
        
        # Return enhanced response format
        return {
            "answer": answer,
            "metadata": {
                "response_time": response_time,
                "performance_mode": mode or "auto",
                "enhanced_mode": enhanced_agent.enhanced_mode,
                "timestamp": time.time()
            }
        }
        
    except Exception as e:
        logger.error("Error processing enhanced question", 
                    question=question, mode=mode, error=str(e))
        
        # Return graceful error response
        return {
            "answer": f"죄송합니다. 질문을 처리하는 중 오류가 발생했습니다: {str(e)}",
            "metadata": {
                "error": True,
                "error_type": type(e).__name__,
                "enhanced_mode": getattr(enhanced_agent, 'enhanced_mode', False),
                "timestamp": time.time()
            }
        }

@app.get("/agent/stream")
async def stream_agent_endpoint(
    question: str = Query(..., description="Stock market question for streaming response")
):
    """
    Streaming response endpoint for real-time results
    """
    global enhanced_agent
    
    if not enhanced_agent:
        raise HTTPException(status_code=503, detail="Enhanced Agent not ready")
    
    async def generate_stream():
        try:
            # Note: 실제 스트리밍은 response_optimizer의 stream_response 사용
            # 여기서는 간단한 구현
            yield f"data: {{'status': 'processing', 'message': '분석 시작...'}}\n\n"
            
            answer = await enhanced_agent.process_question(question.strip(), "fast")
            
            yield f"data: {{'status': 'completed', 'answer': '{answer}'}}\n\n"
            yield "data: [DONE]\n\n"
            
        except Exception as e:
            yield f"data: {{'status': 'error', 'error': '{str(e)}'}}\n\n"
    
    return StreamingResponse(
        generate_stream(),
        media_type="text/plain",
        headers={"Cache-Control": "no-cache"}
    )

@app.get("/performance")
async def performance_metrics():
    """Performance metrics and statistics endpoint"""
    global enhanced_agent
    
    if not enhanced_agent:
        raise HTTPException(status_code=503, detail="Enhanced Agent not ready")
    
    performance_data = enhanced_agent.get_agent_performance_summary()
    
    return {
        "timestamp": time.time(),
        "performance_data": performance_data,
        "system_info": {
            "enhanced_mode": enhanced_agent.enhanced_mode,
            "total_requests": performance_data.get("agent_stats", {}).get("total_requests", 0),
            "avg_response_time": performance_data.get("agent_stats", {}).get("avg_response_time", 0),
            "performance_gains": performance_data.get("agent_stats", {}).get("performance_gains", 0)
        }
    }

@app.post("/performance/mode")
async def set_performance_mode(mode: str):
    """Set default performance mode"""
    valid_modes = ["ultra_fast", "fast", "balanced", "accurate", "comprehensive"]
    
    if mode not in valid_modes:
        raise HTTPException(
            status_code=400, 
            detail=f"Invalid mode. Must be one of: {valid_modes}"
        )
    
    # Note: 실제로는 enhanced_agent의 설정을 변경해야 함
    return {
        "message": f"Performance mode set to {mode}",
        "mode": mode,
        "timestamp": time.time()
    }

@app.get("/test/performance")
async def test_performance_modes():
    """Test all performance modes with sample question"""
    global enhanced_agent
    
    if not enhanced_agent:
        raise HTTPException(status_code=503, detail="Enhanced Agent not ready")
    
    test_question = "삼성전자 주가는?"
    modes = ["ultra_fast", "fast", "balanced", "accurate", "comprehensive"]
    
    results = {}
    
    for mode in modes:
        start_time = time.time()
        try:
            answer = await enhanced_agent.process_question(test_question, mode)
            response_time = time.time() - start_time
            
            results[mode] = {
                "success": True,
                "response_time": response_time,
                "answer_length": len(answer),
                "answer": answer[:100] + "..." if len(answer) > 100 else answer
            }
        except Exception as e:
            results[mode] = {
                "success": False,
                "error": str(e),
                "response_time": time.time() - start_time
            }
    
    return {
        "test_question": test_question,
        "results": results,
        "timestamp": time.time()
    }

async def _update_performance_stats(response_time: float, mode: str, answer_length: int):
    """Background task to update performance statistics"""
    # 실제로는 데이터베이스나 메트릭 시스템에 저장
    logger.debug(
        "Performance stats updated",
        response_time=response_time,
        mode=mode,
        answer_length=answer_length
    )

@app.exception_handler(Exception)
async def enhanced_global_exception_handler(request: Request, exc: Exception):
    """Enhanced global exception handler"""
    logger.error("Unhandled exception in enhanced mode", 
                path=request.url.path, error=str(exc))
    
    return JSONResponse(
        status_code=500,
        content={
            "answer": "서비스에 일시적인 문제가 발생했습니다. 잠시 후 다시 시도해주세요.",
            "metadata": {
                "error": True,
                "error_type": type(exc).__name__,
                "enhanced_mode": True,
                "timestamp": time.time()
            }
        }
    )

if __name__ == "__main__":
    import uvicorn
    
    # Enhanced production server configuration
    uvicorn.run(
        "main_enhanced:app",
        host="0.0.0.0",
        port=8000,
        workers=1,  # Single worker for state consistency
        log_level="info",
        access_log=True,
        reload=False  # Disable in production
    )