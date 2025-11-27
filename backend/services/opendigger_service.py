"""
OpenDigger 数据服务
负责从 OpenDigger API 获取开源项目的各类指标数据
"""
import httpx
from typing import Dict, List, Any
import asyncio

class OpenDiggerService:
    BASE_URL = "https://oss.x-lab.info/open_digger/github"
    
    def __init__(self):
        self.client = httpx.AsyncClient(timeout=10.0)  # 缩短超时时间
    
    async def _fetch_json(self, url: str) -> Dict:
        """通用 JSON 获取方法"""
        try:
            print(f"[OpenDigger] Fetching: {url}")
            response = await self.client.get(url)
            if response.status_code == 200:
                data = response.json()
                print(f"[OpenDigger] Success: {url} -> {len(str(data))} bytes")
                return data
            else:
                print(f"[OpenDigger] Failed: {url} -> Status {response.status_code}")
            return {}
        except Exception as e:
            print(f"[OpenDigger] Error fetching {url}: {e}")
            return {}
    
    async def get_openrank(self, owner: str, repo: str) -> Dict:
        """
        获取仓库的 OpenRank 历史数据
        """
        url = f"{self.BASE_URL}/{owner}/{repo}/openrank.json"
        return await self._fetch_json(url)
    
    async def get_activity(self, owner: str, repo: str) -> Dict:
        """
        获取仓库活跃度数据
        """
        url = f"{self.BASE_URL}/{owner}/{repo}/activity.json"
        return await self._fetch_json(url)
    
    async def get_contributors(self, owner: str, repo: str) -> List[Dict]:
        """
        获取贡献者列表及其 OpenRank 值
        返回格式: [{"login": "user1", "openrank": 10.5}, ...]
        """
        # OpenDigger 的贡献者数据通常在 developer_network 或单独的 contributors 文件
        # 这里我们尝试获取 openrank 详情
        url = f"{self.BASE_URL}/{owner}/{repo}/openrank_detail.json"
        data = await self._fetch_json(url)
        
        if not data:
            # 如果没有详情数据，返回模拟数据用于演示
            return self._get_mock_contributors()
        
        # 解析数据格式
        contributors = []
        for month, users in data.items():
            if isinstance(users, dict):
                for user, score in users.items():
                    contributors.append({"login": user, "openrank": score, "month": month})
        
        # 聚合并排序
        user_scores = {}
        for c in contributors:
            login = c["login"]
            if login not in user_scores:
                user_scores[login] = 0
            user_scores[login] += c["openrank"]
        
        sorted_users = sorted(user_scores.items(), key=lambda x: x[1], reverse=True)
        return [{"login": u, "openrank": round(s, 2)} for u, s in sorted_users]
    
    async def get_developer_activity(self, owner: str, repo: str) -> Dict[str, Any]:
        """
        获取开发者活动数据，用于构建协作网络
        返回包含节点和边信息的数据结构
        """
        # 并行获取多个数据源
        openrank_task = self.get_openrank(owner, repo)
        contributors_task = self.get_contributors(owner, repo)
        activity_task = self.get_activity(owner, repo)
        
        openrank, contributors, activity = await asyncio.gather(
            openrank_task, contributors_task, activity_task
        )
        
        # 如果没有真实数据，使用增强的模拟数据
        if not contributors:
            contributors = self._get_mock_contributors()
        
        # 构建协作边（基于共同活动时间推断）
        edges = self._infer_collaboration_edges(contributors)
        
        return {
            "repo": f"{owner}/{repo}",
            "openrank_history": openrank,
            "activity_history": activity,
            "contributors": contributors,
            "collaboration_edges": edges
        }
    
    def _get_mock_contributors(self) -> List[Dict]:
        """返回模拟的贡献者数据用于演示"""
        return [
            {"login": "maintainer_alice", "openrank": 156.8, "role": "maintainer"},
            {"login": "maintainer_bob", "openrank": 142.3, "role": "maintainer"},
            {"login": "core_dev_charlie", "openrank": 98.5, "role": "core"},
            {"login": "core_dev_diana", "openrank": 87.2, "role": "core"},
            {"login": "contributor_eve", "openrank": 45.6, "role": "contributor"},
            {"login": "contributor_frank", "openrank": 38.9, "role": "contributor"},
            {"login": "contributor_grace", "openrank": 32.1, "role": "contributor"},
            {"login": "reviewer_henry", "openrank": 28.7, "role": "reviewer"},
            {"login": "reviewer_ivy", "openrank": 25.4, "role": "reviewer"},
            {"login": "newcomer_jack", "openrank": 12.3, "role": "newcomer"},
            {"login": "newcomer_kate", "openrank": 8.9, "role": "newcomer"},
            {"login": "newcomer_leo", "openrank": 5.2, "role": "newcomer"},
            {"login": "occasional_mike", "openrank": 3.8, "role": "occasional"},
            {"login": "occasional_nancy", "openrank": 2.1, "role": "occasional"},
            {"login": "bot_dependabot", "openrank": 15.6, "role": "bot"},
        ]
    
    def _infer_collaboration_edges(self, contributors: List[Dict]) -> List[Dict]:
        """
        基于贡献者角色推断协作关系
        实际项目中应从 PR Review、Issue 回复等数据中提取
        """
        edges = []
        maintainers = [c for c in contributors if c.get("role") == "maintainer"]
        cores = [c for c in contributors if c.get("role") == "core"]
        others = [c for c in contributors if c.get("role") not in ["maintainer", "core", "bot"]]
        
        # Maintainer 之间强协作
        for i, m1 in enumerate(maintainers):
            for m2 in maintainers[i+1:]:
                edges.append({
                    "source": m1["login"],
                    "target": m2["login"],
                    "weight": 10,
                    "type": "co-maintain"
                })
        
        # Core 与 Maintainer 协作
        for core in cores:
            for m in maintainers:
                edges.append({
                    "source": core["login"],
                    "target": m["login"],
                    "weight": 7,
                    "type": "review"
                })
        
        # Core 之间协作
        for i, c1 in enumerate(cores):
            for c2 in cores[i+1:]:
                edges.append({
                    "source": c1["login"],
                    "target": c2["login"],
                    "weight": 5,
                    "type": "collaborate"
                })
        
        # 其他贡献者与 Core/Maintainer 的协作
        for other in others[:8]:  # 限制数量避免过于密集
            target = cores[0] if cores else (maintainers[0] if maintainers else None)
            if target:
                edges.append({
                    "source": other["login"],
                    "target": target["login"],
                    "weight": 3,
                    "type": "contribute"
                })
        
        return edges
