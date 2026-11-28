from pathlib import Path
from app.shared.runtime.logger import PROJECT_ROOT

import uvicorn
from fastapi import FastAPI, UploadFile
from pydantic import BaseModel

app = FastAPI(description="接收参数")


# 接收query参数
@app.get("/user")
def search_user_list(keyword: str, size: int = 10, page: str = 1):
    print(f"{keyword}:{size}:{page}")
    return {"keyword": keyword, "size": size, "page": page}


# 接收路径参数
@app.delete("/user/{id}")
def delete_user(id: int):
    print(f"删除{id}的用户信息")
    return {"id": id}


# 接收json数据(post/put)
# 定义接收json的类
class User(BaseModel):
    id: int
    name: str
    age: int
    sex: str


@app.post("/user")
def save_user(user: User):
    print(f"接收的对象{user}")
    return user


# 接收文件
@app.post("/upload")
async def upload_file(account: str, image: UploadFile):
    data = await image.read()
    file_name = image.filename

    # Path对象
    file_path_obj: Path = PROJECT_ROOT / "output" / "images" / file_name
    file_path_obj.write_bytes(data)

    print(account)
    print(image.filename)
    return {
        "account": account,
        "filename": image.filename,
        "file_path": str(file_path_obj)
    }


if __name__ == "__main__":
    uvicorn.run(
        app,
        host="0.0.0.0",
        port=8000,
    )
