"""
API 路由定义
"""
from fastapi import APIRouter, HTTPException, Query
from pydantic import BaseModel
from typing import List, Optional
from services.opendigger_service import OpenDiggerService
from services.graph_service import GraphService
from services.llm_service import LLMService

router = APIRouter()

class RepoRequest(BaseModel):
    owner: str
    repo: str

class AnalysisResponse(BaseModel):
    repo: str
    total_developers: int
    top_contributors: List[dict]
    network_density: float
    communities: int
    graph_data: dict
    radar_metrics: dict
    openrank: Optional[dict] = None
    activity: Optional[dict] = None

class ChatRequest(BaseModel):
    question: str
    context: Optional[dict] = None
    repo: Optional[str] = None

class ChatResponse(BaseModel):
    answer: str
    sources: List[str]
    action: Optional[dict] = None

from services.simulation_service import SimulationService

# ... (已有代码)

# 初始化服务
opendigger_service = OpenDiggerService()
graph_service = GraphService()
llm_service = LLMService()
simulation_service = SimulationService()

class SimulationRequest(BaseModel):
    graph_data: dict
    params: dict

class SimulationResponse(BaseModel):
    graph_data: dict
    metrics: dict
    ai_report: str

# ... (已有代码)

@router.post("/simulation/run", response_model=SimulationResponse)
async def run_simulation(request: SimulationRequest):
    """
    运行沙盘推演 (Digital Twin Simulation)
    """
    try:
        # 1. 运行图结构演化
        result = simulation_service.run_simulation(request.graph_data, request.params)
        
        # 2. AI 生成预测报告
        ctx = result['context']
        changes_str = "; ".join(ctx['changes'])
        
        prompt = f"""
你是一位资深的开源社区治理专家，正在对项目进行数字孪生沙盘推演分析。

【推演条件】：
- 资金注入：{ctx['funding']} 元
- 系统变更：{changes_str}

【推演结果 (6个月后预测)】：
- 网络密度：从 {ctx.get('old_density', 0):.4f} 变为 {ctx['new_density']:.4f}
- Bus Factor：从 {ctx.get('old_bus_factor', 0)} 变为 {ctx['new_bus_factor']}

请按以下格式输出分析报告（每部分50-80字）：

【深度洞察】
[分析推演后社区结构的变化趋势、协作效率的影响]

【风险预警】
[指出潜在的风险点，如人才流失、知识传承等]

【治理良方】
[提供3条具体可行的建议]
"""
        
        # 复用 LLM Service (稍微hack一下接口)
        llm_result = llm_service.analyze_community_health(
            "Project-Simulated", 
            {"trend": 0, "bus_factor": ctx['new_bus_factor'], "density": ctx['new_density'], "node_count": 0},
            prompt
        )
        
        return SimulationResponse(
            graph_data=result['graph_data'],
            metrics=result['metrics'],
            ai_report=llm_result['answer']
        )
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/repos/{owner}/{repo}/analysis", response_model=AnalysisResponse)
async def analyze_repo(owner: str, repo: str):
    """
    分析指定仓库的开发者协作网络（包含历史数据）
    """
    full_repo = f"{owner}/{repo}"
    
    try:
        # 获取开发者活动数据
        activity_data = await opendigger_service.get_developer_activity(owner, repo)
        
        # 构建协作网络并分析
        graph_data = graph_service.build_collaboration_network(activity_data)
        analysis = graph_service.analyze_network(graph_data)
        
        # 计算六维生态雷达数据 (模拟算法，实际应基于更多 OpenDigger 指标)
        # 归一化处理
        node_score = min(analysis["total_nodes"] / 50.0, 1.0)
        density_score = min(analysis["density"] * 10, 1.0)
        
        radar_metrics = {
            "activity": float(f"{node_score:.2f}"),          # 活跃度
            "influence": float(f"{density_score:.2f}"),       # 影响力 (基于连接)
            "collaboration": float(f"{analysis['density']:.2f}"), # 协作性
            "stability": 0.8 if analysis["community_count"] > 1 else 0.4, # 稳定性 (多社区更稳)
            "growth": 0.75,                                   # 成长性 (模拟)
            "responsiveness": 0.85                            # 响应力 (模拟)
        }
        
        # 尝试获取历史数据（openrank 和 activity）
        openrank_data = None
        activity_history = None
        try:
            openrank_data = await opendigger_service.get_openrank(owner, repo)
        except Exception as e:
            print(f"[Warning] Failed to fetch openrank: {e}")
        
        try:
            activity_history = await opendigger_service.get_activity(owner, repo)
        except Exception as e:
            print(f"[Warning] Failed to fetch activity: {e}")
        
        return AnalysisResponse(
            repo=full_repo,
            total_developers=analysis["total_nodes"],
            top_contributors=analysis["top_contributors"],
            network_density=analysis["density"],
            communities=analysis["community_count"],
            graph_data=analysis["graph_json"],
            radar_metrics=radar_metrics,
            openrank=openrank_data,
            activity=activity_history
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/repos/{owner}/{repo}/openrank")
async def get_openrank(owner: str, repo: str):
    """
    获取仓库的 OpenRank 数据
    """
    try:
        data = await opendigger_service.get_openrank(owner, repo)
        return {"repo": f"{owner}/{repo}", "openrank": data}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/repos/{owner}/{repo}/contributors")
async def get_contributors(owner: str, repo: str, limit: int = Query(default=20, le=100)):
    """
    获取仓库贡献者排名
    """
    try:
        data = await opendigger_service.get_contributors(owner, repo)
        return {"repo": f"{owner}/{repo}", "contributors": data[:limit]}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@router.post("/chat", response_model=ChatResponse)
async def chat(request: ChatRequest):
    """
    智能问答接口 (由 Gemini 驱动)
    """
    question = request.question
    ctx = request.context or {}
    repo = ctx.get("repo", "项目")
    
    # 调用 LLM 服务进行分析
    try:
        result = llm_service.analyze_community_health(repo, ctx, question)
        
        # 兼容性处理：防止 llm_service 返回旧格式导致 500 错误
        if isinstance(result, dict):
            answer = result.get('answer', 'AI 未返回有效内容')
            action = result.get('action')
        else:
            # 假如返回的是字符串
            answer = str(result)
            action = None
        
        if "分析" in question or "健康" in question:
             sources = ["OpenDigger Data", "Gemini 1.5 Pro Analysis"]
        else:
             sources = ["Gemini AI"]
            
    except Exception as e:
        # 降级处理：如果 LLM 挂了，返回备用文本
        print(f"Chat Error: {e}")
        answer = f"AI 服务暂时繁忙，请稍后再试。（错误信息：{str(e)}）"
        sources = ["System Fallback"]
        action = None
    
    return ChatResponse(
        answer=answer,
        sources=sources,
        action=action
    )

@router.get("/health")
async def health_check():
    return {"status": "healthy"}
