from langchain_core.messages import HumanMessage
from langchain_core.output_parsers import StrOutputParser

from app.infra.llm.providers import llm_provider
from app.process.query.agent.state import QueryGraphState
from app.rag.query.embedding_search_service import validate_retrieval_state, search_chunks
from app.shared.runtime.load_prompt import load_prompt


# 先让模型围绕当前问题生成一段“假设性标准答案”。
def generate_hyde_answer(rewritten_query: str) -> str:
    """
    基于改写问题生成一段 HyDE 假设答案。

    Args:
        rewritten_query: 改写后的查询文本。

    Returns:
        str: 由模型生成的假设答案文本，用于增强检索召回。
    """
    prompt = load_prompt("hyde_prompt", rewritten_query=rewritten_query)
    messages = [HumanMessage(content=prompt)]
    return (llm_provider.chat() | StrOutputParser()).invoke(messages)


# 基于拼接查询执行混合检索
def search_chunks_with_hyde(
        *,
        rewritten_query: str,
        item_names: list[str],
        limit: int = 5,
) -> tuple[str, list[dict]]:
    """
    先生成 HyDE 假设答案，再基于拼接查询执行混合检索。

    Args:
        rewritten_query: 改写后的查询文本。
        item_names: 已确认的主体名称列表。
        limit: 最大返回文档数。

    Returns:
        tuple[str, list[dict]]: 依次返回 HyDE 文本和检索到的切块列表。
    """
    # HyDE 的核心就是先补一段假设答案，再扩展检索查询表达。
    hyde_answer = generate_hyde_answer(rewritten_query)
    hybrid_query = f"{rewritten_query},{hyde_answer}"
    chunks = search_chunks(rewritten_query=hybrid_query, item_names=item_names, limit=limit)
    return hyde_answer, chunks


def search_by_hyde(state: QueryGraphState) -> QueryGraphState:
    """
    HyDE 检索服务：
    1. 让 LLM 基于问题虚构一个"理想答案"
    2. 对这个假设性答案进行向量化
    3. 用答案向量在 Milvus 中检索真实文档
    4. 回写 hyde_embedding_chunks
    """
    # 校验参数
    item_names, rewritten_query = validate_retrieval_state(state)
    # 拼接查询条件混合检索
    _, chunks = search_chunks_with_hyde(rewritten_query=rewritten_query, item_names=item_names)
    return chunks
