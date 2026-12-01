from langgraph.graph import StateGraph, END

from app.process.query.agent.nodes.node_answer_output import node_answer_output
from app.process.query.agent.nodes.node_rerank import node_rerank
from app.process.query.agent.nodes.node_rrf import node_rrf
from app.process.query.agent.nodes.node_search_embedding import node_search_embedding
from app.process.query.agent.nodes.node_search_embedding_hyde import node_search_embedding_hyde
from app.process.query.agent.nodes.node_web_search_mcp import node_web_search_mcp
from app.process.query.agent.state import QueryGraphState
from app.process.query.agent.nodes.node_item_name_confirm import node_item_name_confirm
from app.shared.runtime.logger import logger

# 创建图构建对象
query_graph_builder = StateGraph(state_schema=QueryGraphState)

# 添加节点
query_graph_builder.add_node(node_item_name_confirm)  # 节点函数  节点对象 对象 __call__
query_graph_builder.add_node(node_search_embedding)
query_graph_builder.add_node(node_search_embedding_hyde)
query_graph_builder.add_node(node_web_search_mcp)
query_graph_builder.add_node(node_rrf)
query_graph_builder.add_node(node_rerank)
query_graph_builder.add_node(node_answer_output)

# 添加边
query_graph_builder.set_entry_point("node_item_name_confirm")


# 条件边
def after_node_item_name_confirm(state: QueryGraphState):
    if not state.get("item_names"):
        logger.info(f"没有识别到明确的item_names,也无法继续,提前终止!!")
        # 不存在
        return "node_answer_output"
    else:
        # 存在
        logger.info(f"识别到明确的item_names:{state.get('item_names')},正常进行多路并行检索!")
        return "node_search_embedding", "node_search_embedding_hyde", "node_web_search_mcp"  # 元组


# 优势1: 静态测试的时候明确输出多种可能性的图结构!
# 优势2: 条件边返回的值不等于目标节点名,可以在此处进行映射!
path_map: dict = {
    "node_answer_output": "node_answer_output",
    "node_search_embedding": "node_search_embedding",
    "node_search_embedding_hyde": "node_search_embedding_hyde",
    "node_web_search_mcp": "node_web_search_mcp"
}

query_graph_builder.add_conditional_edges(
    "node_item_name_confirm",
    after_node_item_name_confirm,
    path_map,
)

# 添加静态边
query_graph_builder.add_edge("node_search_embedding","node_rrf")
query_graph_builder.add_edge("node_search_embedding_hyde","node_rrf")
query_graph_builder.add_edge("node_web_search_mcp","node_rrf")
query_graph_builder.add_edge("node_rrf","node_rerank")
query_graph_builder.add_edge("node_rerank","node_answer_output")
query_graph_builder.add_edge("node_answer_output",END)

# 编译图对象
query_graph_app  = query_graph_builder.compile()

