import json

from app.process.query.agent.main_graph import query_graph_app
from app.process.query.agent.state import create_query_default_state, QueryGraphState
from app.shared.runtime.logger import logger

# 1. 准备state数据 [session_id,original_query,history = 省略]
state: QueryGraphState = create_query_default_state(session_id="9527", original_query="它还好么?",
                                                    item_names=["驴蛋蛋"])

# 2. 动态执行(动态执行)
result = query_graph_app.invoke(state)

"""
  阳哥: 节点尽量返回增量数据  return {key:value}  暴力 return state  -> 并行节点,不知道如何更新state中相同的key
        langgraph只要判定并发节点返回了相同的key! 不管值是否相同! 也判定为合并冲突!!!

        1  state
        2  state    整合  不知道要谁的! 所以 langgraph.errors.InvalidUpdateError: At key 'session_id'
        3  state

        解决: 1. 服软只返回当前节点处理的key 
             2. 可以自定义合并的逻辑            


        git ->  代码冲突 -> 同一个文件 同一行 出现不同的内容 -> 无法自动合并

                    1  100 name = x
        util.py                              git  -> 无法自动合并 -> 修改 -> 再次提交
                    2  100 name = x


"""
logger.info(f"完成动态测试\n {json.dumps(result, ensure_ascii=False, indent=4)}")
# 3. 静态执行
query_graph_app.get_graph().print_ascii()
