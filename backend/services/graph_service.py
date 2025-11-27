"""
图分析服务
使用 NetworkX 进行协作网络的构建与分析
"""
import networkx as nx
from typing import Dict, List, Any
import math
import community as community_louvain # python-louvain

class GraphService:
    def __init__(self):
        pass
    
    def build_collaboration_network(self, activity_data: Dict) -> nx.Graph:
        """
        根据活动数据构建协作网络图
        """
        G = nx.Graph()
        
        # 添加节点（开发者）
        contributors = activity_data.get("contributors", [])
        for c in contributors:
            G.add_node(
                c["login"],
                openrank=c.get("openrank", 0),
                role=c.get("role", "contributor")
            )
        
        # 添加边（协作关系）
        edges = activity_data.get("collaboration_edges", [])
        for e in edges:
            G.add_edge(
                e["source"],
                e["target"],
                weight=e.get("weight", 1),
                type=e.get("type", "unknown")
            )
        
        return G
    
    def analyze_network(self, G: nx.Graph) -> Dict[str, Any]:
        """
        对网络进行全面分析
        """
        results = {}
        
        # 基础统计
        results["total_nodes"] = G.number_of_nodes()
        results["total_edges"] = G.number_of_edges()
        
        # 网络密度
        n = results["total_nodes"]
        if n > 1:
            max_edges = n * (n - 1) / 2
            results["density"] = round(results["total_edges"] / max_edges, 4) if max_edges > 0 else 0
        else:
            results["density"] = 0
        
        # PageRank 计算核心贡献者
        try:
            pr_scores = nx.pagerank(G, weight='weight')
            sorted_pr = sorted(pr_scores.items(), key=lambda x: x[1], reverse=True)
            results["top_contributors"] = [
                {
                    "login": user,
                    "pagerank": round(score, 4),
                    "openrank": G.nodes[user].get("openrank", 0),
                    "role": G.nodes[user].get("role", "unknown")
                }
                for user, score in sorted_pr[:10]
            ]
        except Exception as e:
            print(f"PageRank calculation failed: {e}")
            results["top_contributors"] = []
        
        # 度中心性
        try:
            degree_centrality = nx.degree_centrality(G)
            results["degree_centrality"] = {
                k: round(v, 4) for k, v in 
                sorted(degree_centrality.items(), key=lambda x: x[1], reverse=True)[:10]
            }
        except:
            results["degree_centrality"] = {}
        
        # 介数中心性（识别桥梁节点）
        try:
            betweenness = nx.betweenness_centrality(G)
            results["betweenness_centrality"] = {
                k: round(v, 4) for k, v in 
                sorted(betweenness.items(), key=lambda x: x[1], reverse=True)[:10]
            }
        except:
            results["betweenness_centrality"] = {}
        
        # 社区发现
        try:
            # 尝试使用 Louvain 算法
            communities = self._detect_communities(G)
            results["community_count"] = len(set(communities.values())) if communities else 1
            results["communities"] = communities
        except:
            results["community_count"] = 1
            results["communities"] = {}
        
        # 计算 Bus Factor（关键人员风险）
        results["bus_factor"] = self._calculate_bus_factor(results.get("top_contributors", []))
        
        # 生成前端可视化数据
        results["graph_json"] = self._export_for_visualization(G, results)
        
        return results
    
    def _detect_communities(self, G: nx.Graph) -> Dict[str, int]:
        """社区发现"""
        try:
            # NetworkX (python-louvain)
            communities = community_louvain.best_partition(G)
            return communities
        except:
            # 如果失败，返回简单的基于角色的分组
            community_map = {}
            role_to_community = {"maintainer": 0, "core": 1, "contributor": 2, "reviewer": 3, "newcomer": 4, "bot": 5}
            for node in G.nodes:
                role = G.nodes[node].get("role", "contributor")
                community_map[node] = role_to_community.get(role, 2)
            return community_map
    
    def _calculate_bus_factor(self, top_contributors: List[Dict]) -> int:
        """
        计算 Bus Factor（项目关键人员数量）
        如果前 N 个人的贡献占比超过 50%，则 Bus Factor = N
        """
        if not top_contributors:
            return 0
        
        total_score = sum(c.get("pagerank", 0) for c in top_contributors)
        if total_score == 0:
            return len(top_contributors)
        
        cumulative = 0
        for i, c in enumerate(top_contributors):
            cumulative += c.get("pagerank", 0)
            if cumulative / total_score >= 0.5:
                return i + 1
        
        return len(top_contributors)
    
    def _export_for_visualization(self, G: nx.Graph, analysis: Dict) -> Dict:
        """
        导出适合 ECharts 力导向图的 JSON 格式
        """
        # 角色对应的颜色分类
        role_categories = {
            "maintainer": 0,
            "core": 1,
            "contributor": 2,
            "reviewer": 3,
            "newcomer": 4,
            "bot": 5,
            "occasional": 6
        }
        
        categories = [
            {"name": "Maintainer", "itemStyle": {"color": "#e74c3c"}},
            {"name": "Core Developer", "itemStyle": {"color": "#3498db"}},
            {"name": "Contributor", "itemStyle": {"color": "#2ecc71"}},
            {"name": "Reviewer", "itemStyle": {"color": "#9b59b6"}},
            {"name": "Newcomer", "itemStyle": {"color": "#f39c12"}},
            {"name": "Bot", "itemStyle": {"color": "#95a5a6"}},
            {"name": "Occasional", "itemStyle": {"color": "#bdc3c7"}}
        ]
        
        nodes = []
        for node in G.nodes:
            node_data = G.nodes[node]
            openrank = node_data.get("openrank", 1)
            role = node_data.get("role", "contributor")
            
            nodes.append({
                "id": node,
                "name": node,
                "value": openrank,
                "symbolSize": max(10, min(60, math.sqrt(openrank) * 5)),
                "category": role_categories.get(role, 2),
                "role": role,
                "openrank": openrank
            })
        
        links = []
        for u, v, data in G.edges(data=True):
            links.append({
                "source": u,
                "target": v,
                "value": data.get("weight", 1),
                "lineStyle": {
                    "width": max(1, min(5, data.get("weight", 1) / 2))
                }
            })
        
        return {
            "nodes": nodes,
            "links": links,
            "categories": categories
        }
