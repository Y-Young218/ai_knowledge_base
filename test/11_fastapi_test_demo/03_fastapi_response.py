# 返回json数据给前端
from mimetypes import guess_type
from pathlib import Path
from app.shared.runtime.logger import PROJECT_ROOT

import uvicorn
from fastapi import FastAPI
from pydantic import BaseModel
from fastapi.responses import  FileResponse

app = FastAPI(description="练习响应数据")


class Address(BaseModel):
    city: str
    detail: str


class User(BaseModel):
    id: int
    name: str
    age: int
    address: Address


@app.get("/user/{id}")
def user_info(id: int):
    address = Address(city="武汉", detail="江夏区")
    user = User(id=id, name="张三", age=18, address=address)
    return user

# 向前端返回文件格式
@app.get("/html")
def return_html():
    print(f"返回html文件")

    html_file_obj: Path = PROJECT_ROOT / "app" / "resources" / "html" / "import.html"

    return FileResponse(
        path=str(html_file_obj),
        filename=html_file_obj.name, # 完整的名字
        media_type=guess_type(html_file_obj.name)[0],
    )

if __name__ == "__main__":
    uvicorn.run(
        app,
        host="0.0.0.0",
        port=8000,
    )
