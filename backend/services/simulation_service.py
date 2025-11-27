import networkx as nx
import random
from typing import Dict, List, Any
import copy
from .graph_service import GraphService

class SimulationService:
    def __init__(self):
        self.graph_service = GraphService()

    def run_simulation(self, current_graph_data: Dict, params: Dict) -> Dict:
        """
        运行沙盘推演
        :param current_graph_data: 当前的前端图数据 {nodes: [], links: []}
        :param params: 推演参数 {new_funding: 50, new_developers: 3, core_leaving: false}
        :return: 推演后的结果 {graph: {}, metrics: {}, analysis: ""}
        """
        # 1. 重建图结构
        G = nx.Graph()
        node_map = {} # name -> attributes
        
        for node in current_graph_data.get('nodes', []):
            G.add_node(node['id'], **node)
            node_map[node['id']] = node

        for link in current_graph_data.get('links', []):
            G.add_edge(link['source'], link['target'], weight=link['value'])

        # 2. 应用干预措施 (Interventions)
        changes_log = []

        # 2.1 核心人员流失模拟
        if params.get('core_leaving', False):
            # 找出 PageRank 最高的节点
            pr = nx.pagerank(G, weight='weight')
            if pr:
                top_node = max(pr.items(), key=lambda x: x[1])[0]
                G.remove_node(top_node)
                changes_log.append(f"核心贡献者 {top_node} 离开了社区")

        # 2.2 资金注入 -> 转化为新增开发者
        # 假设每 10万资金吸引 1 名全职开发者，或者直接由用户指定
        new_dev_count = int(params.get('new_developers', 0))
        funding = int(params.get('new_funding', 0))
        # 资金也能提升现有活跃度
        activity_boost = 1.0 + (funding / 1000000.0) # 100万翻倍

        if new_dev_count > 0:
            existing_nodes = list(G.nodes())
            degrees = [d for n, d in G.degree(weight='weight')]
            total_degree = sum(degrees)
            probs = [d / total_degree if total_degree > 0 else 1/len(existing_nodes) for d in degrees]

            for i in range(new_dev_count):
                new_node_id = f"new_dev_{i+1}"
                G.add_node(new_node_id, role="newcomer", openrank=1.0, symbolSize=15, category=4)
                
                # 优先连接机制 (Preferential Attachment)
                # 新人倾向于连接由概率决定的现有节点 (通常是核心人物)
                # 假设每人连接 2-3 个现有节点
                if existing_nodes:
                    targets = random.choices(existing_nodes, weights=probs, k=min(3, len(existing_nodes)))
                    for target in targets:
                        G.add_edge(new_node_id, target, weight=1)
            
            changes_log.append(f"新增了 {new_dev_count} 位全职开发者，并建立了协作关系")

        # 3. 计算推演后的指标
        new_analysis = self.graph_service.analyze_network(G)
        
        # 4. 构建 AI 提示词上下文
        simulation_context = {
            "changes": changes_log,
            "old_density": current_graph_data.get('density', 0), # 前端需传入，或者这里估算
            "new_density": new_analysis['density'],
            "old_bus_factor": params.get('current_bus_factor', 0),
            "new_bus_factor": new_analysis['bus_factor'],
            "funding": funding
        }

        return {
            "graph_data": new_analysis['graph_json'],
            "metrics": {
                "density": new_analysis['density'],
                "bus_factor": new_analysis['bus_factor'],
                "total_nodes": new_analysis['total_nodes']
            },
            "context": simulation_context
        }
