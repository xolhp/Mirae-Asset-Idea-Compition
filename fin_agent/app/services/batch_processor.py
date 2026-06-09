"""
Batch Processing System for Performance Optimization
"""
import asyncio
import time
from typing import Dict, Any, List, Optional, Tuple
from dataclasses import dataclass
from concurrent.futures import ThreadPoolExecutor
import json

import structlog
from app.services.stock_data_manager import StockDataManager

logger = structlog.get_logger()

@dataclass
class BatchRequest:
    """배치 요청 아이템"""
    request_id: str
    symbol: str
    data_type: str  # 'info', 'historical', 'technical'
    priority: int = 1  # 1=high, 2=medium, 3=low
    timestamp: float = 0.0
    
    def __post_init__(self):
        if self.timestamp == 0.0:
            self.timestamp = time.time()

@dataclass
class BatchResult:
    """배치 처리 결과"""
    request_id: str
    data: Any
    success: bool
    error: Optional[str] = None
    processing_time: float = 0.0

class BatchProcessor:
    """
    배치 처리 시스템 - 여러 요청을 묶어서 효율적으로 처리
    """
    
    def __init__(self, stock_manager: StockDataManager):
        self.stock_manager = stock_manager
        
        # 배치 큐
        self.batch_queue: asyncio.Queue = asyncio.Queue()
        self.priority_queue: asyncio.Queue = asyncio.Queue()
        
        # 처리 중인 요청
        self.pending_requests: Dict[str, asyncio.Future] = {}
        
        # 배치 설정
        self.batch_size = 10  # 한 번에 처리할 요청 수
        self.batch_timeout = 0.1  # 100ms 대기
        self.max_workers = 4  # 병렬 처리 워커 수
        
        # 성능 통계
        self.stats = {
            "total_requests": 0,
            "batch_operations": 0,
            "avg_batch_size": 0.0,
            "avg_processing_time": 0.0,
            "efficiency_gain": 0.0
        }
        
        # 백그라운드 작업
        self.processor_task: Optional[asyncio.Task] = None
        self.thread_pool = ThreadPoolExecutor(max_workers=self.max_workers)
    
    async def initialize(self):
        """배치 프로세서 초기화"""
        self.processor_task = asyncio.create_task(self._batch_processor_loop())
        logger.info("✅ Batch Processor initialized")
    
    async def process_request(self, symbol: str, data_type: str, 
                            priority: int = 1, timeout: float = 5.0) -> Any:
        """배치 처리 요청"""
        request_id = f"{symbol}_{data_type}_{time.time()}"
        
        # 배치 요청 생성
        batch_request = BatchRequest(
            request_id=request_id,
            symbol=symbol,
            data_type=data_type,
            priority=priority
        )
        
        # Future 생성
        future = asyncio.Future()
        self.pending_requests[request_id] = future
        
        # 큐에 추가
        if priority == 1:
            await self.priority_queue.put(batch_request)
        else:
            await self.batch_queue.put(batch_request)
        
        try:
            # 결과 대기
            result = await asyncio.wait_for(future, timeout=timeout)
            return result
            
        except asyncio.TimeoutError:
            # 타임아웃 시 개별 처리
            logger.warning("Batch timeout, fallback to individual", 
                         symbol=symbol, data_type=data_type)
            return await self._individual_process(symbol, data_type)
        
        finally:
            # 정리
            self.pending_requests.pop(request_id, None)
    
    async def _batch_processor_loop(self):
        """배치 처리 메인 루프"""
        while True:
            try:
                # 배치 수집
                batch = await self._collect_batch()
                
                if batch:
                    # 배치 처리
                    await self._process_batch(batch)
                    
                    # 통계 업데이트
                    self.stats["batch_operations"] += 1
                    self.stats["total_requests"] += len(batch)
                    
                    # 이동 평균 업데이트
                    alpha = 0.1
                    current_batch_size = len(batch)
                    self.stats["avg_batch_size"] = (
                        alpha * current_batch_size + 
                        (1 - alpha) * self.stats["avg_batch_size"]
                    )
                
                else:
                    # 배치가 없으면 잠시 대기
                    await asyncio.sleep(0.01)
                    
            except asyncio.CancelledError:
                break
            except Exception as e:
                logger.error("Batch processor error", error=str(e))
                await asyncio.sleep(0.1)
    
    async def _collect_batch(self) -> List[BatchRequest]:
        """배치 수집"""
        batch = []
        start_time = time.time()
        
        # 우선순위 큐에서 먼저 수집
        while (len(batch) < self.batch_size and 
               not self.priority_queue.empty()):
            try:
                request = self.priority_queue.get_nowait()
                batch.append(request)
            except asyncio.QueueEmpty:
                break
        
        # 일반 큐에서 수집
        while len(batch) < self.batch_size:
            try:
                # 타임아웃으로 대기
                remaining_time = self.batch_timeout - (time.time() - start_time)
                if remaining_time <= 0:
                    break
                
                request = await asyncio.wait_for(
                    self.batch_queue.get(),
                    timeout=remaining_time
                )
                batch.append(request)
                
            except asyncio.TimeoutError:
                break
        
        return batch
    
    async def _process_batch(self, batch: List[BatchRequest]):
        """배치 처리"""
        start_time = time.time()
        
        try:
            # 종목별로 그룹화
            symbol_groups = self._group_by_symbol(batch)
            
            # 각 그룹을 병렬 처리
            tasks = []
            for symbol, requests in symbol_groups.items():
                task = asyncio.create_task(
                    self._process_symbol_group(symbol, requests)
                )
                tasks.append(task)
            
            # 모든 그룹 처리 완료 대기
            results = await asyncio.gather(*tasks, return_exceptions=True)
            
            # 결과 전달
            for result_group in results:
                if isinstance(result_group, list):
                    for result in result_group:
                        await self._deliver_result(result)
                elif isinstance(result_group, Exception):
                    logger.error("Batch group processing failed", 
                               error=str(result_group))
            
            # 성능 통계 업데이트
            processing_time = time.time() - start_time
            alpha = 0.1
            self.stats["avg_processing_time"] = (
                alpha * processing_time + 
                (1 - alpha) * self.stats["avg_processing_time"]
            )
            
            # 효율성 계산 (개별 처리 대비 시간 절약)
            estimated_individual_time = len(batch) * 0.5  # 개별 처리 시 예상 시간
            efficiency_gain = ((estimated_individual_time - processing_time) / 
                             estimated_individual_time) * 100
            self.stats["efficiency_gain"] = (
                alpha * efficiency_gain + 
                (1 - alpha) * self.stats["efficiency_gain"]
            )
            
        except Exception as e:
            logger.error("Batch processing failed", error=str(e))
            
            # 실패한 요청들을 개별 처리로 폴백
            for request in batch:
                asyncio.create_task(self._fallback_individual_process(request))
    
    def _group_by_symbol(self, batch: List[BatchRequest]) -> Dict[str, List[BatchRequest]]:
        """종목별로 요청 그룹화"""
        groups = {}
        for request in batch:
            symbol = request.symbol
            if symbol not in groups:
                groups[symbol] = []
            groups[symbol].append(request)
        return groups
    
    async def _process_symbol_group(self, symbol: str, 
                                  requests: List[BatchRequest]) -> List[BatchResult]:
        """종목별 그룹 처리"""
        results = []
        
        try:
            # 필요한 데이터 타입들 수집
            data_types = {req.data_type for req in requests}
            
            # 데이터 타입별로 한 번에 조회
            symbol_data = {}
            
            if 'info' in data_types:
                symbol_data['info'] = await self.stock_manager.get_stock_info(symbol)
            
            if 'historical' in data_types:
                symbol_data['historical'] = await self.stock_manager.get_historical_data(
                    symbol, period="1mo"
                )
            
            if 'technical' in data_types:
                # 기술적 분석 데이터
                symbol_data['technical'] = await self._get_technical_data(symbol)
            
            # 각 요청에 해당하는 결과 생성
            for request in requests:
                data = symbol_data.get(request.data_type)
                success = data is not None
                
                result = BatchResult(
                    request_id=request.request_id,
                    data=data,
                    success=success,
                    error=None if success else "Data not available"
                )
                results.append(result)
                
        except Exception as e:
            # 오류 시 모든 요청에 오류 결과 생성
            for request in requests:
                result = BatchResult(
                    request_id=request.request_id,
                    data=None,
                    success=False,
                    error=str(e)
                )
                results.append(result)
        
        return results
    
    async def _get_technical_data(self, symbol: str) -> Optional[Dict[str, Any]]:
        """기술적 분석 데이터 조회"""
        try:
            hist_data = await self.stock_manager.get_historical_data(symbol, "2mo")
            if hist_data is None:
                return None
            
            # 간단한 기술적 지표 계산
            latest_close = hist_data['Close'].iloc[-1]
            ma_20 = hist_data['Close'].rolling(20).mean().iloc[-1]
            ma_50 = hist_data['Close'].rolling(50).mean().iloc[-1]
            
            return {
                "current_price": float(latest_close),
                "ma_20": float(ma_20) if not pd.isna(ma_20) else None,
                "ma_50": float(ma_50) if not pd.isna(ma_50) else None,
                "volume_avg": float(hist_data['Volume'].tail(20).mean())
            }
            
        except Exception as e:
            logger.error("Technical data calculation failed", 
                        symbol=symbol, error=str(e))
            return None
    
    async def _deliver_result(self, result: BatchResult):
        """결과 전달"""
        future = self.pending_requests.get(result.request_id)
        if future and not future.done():
            if result.success:
                future.set_result(result.data)
            else:
                future.set_exception(Exception(result.error))
    
    async def _fallback_individual_process(self, request: BatchRequest):
        """개별 처리 폴백"""
        try:
            data = await self._individual_process(request.symbol, request.data_type)
            
            future = self.pending_requests.get(request.request_id)
            if future and not future.done():
                future.set_result(data)
                
        except Exception as e:
            future = self.pending_requests.get(request.request_id)
            if future and not future.done():
                future.set_exception(e)
    
    async def _individual_process(self, symbol: str, data_type: str) -> Any:
        """개별 처리"""
        if data_type == 'info':
            return await self.stock_manager.get_stock_info(symbol)
        elif data_type == 'historical':
            return await self.stock_manager.get_historical_data(symbol, "1mo")
        elif data_type == 'technical':
            return await self._get_technical_data(symbol)
        else:
            raise ValueError(f"Unknown data type: {data_type}")
    
    def get_stats(self) -> Dict[str, Any]:
        """통계 반환"""
        return {
            **self.stats,
            "pending_requests": len(self.pending_requests),
            "queue_size": self.batch_queue.qsize(),
            "priority_queue_size": self.priority_queue.qsize()
        }
    
    async def cleanup(self):
        """정리 작업"""
        if self.processor_task:
            self.processor_task.cancel()
            try:
                await self.processor_task
            except asyncio.CancelledError:
                pass
        
        # 남은 요청들에 취소 신호
        for future in self.pending_requests.values():
            if not future.done():
                future.cancel()
        
        self.thread_pool.shutdown(wait=False)
        logger.info("Batch Processor cleanup completed")