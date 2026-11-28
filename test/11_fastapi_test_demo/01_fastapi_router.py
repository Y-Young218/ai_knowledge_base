import uvicorn
from fastapi import FastAPI

app = FastAPI(description="练习")

@app.get("/user")
def user_detail(id: int | None = None):
   print(f"获取{id}的信息")
   return {
       "code":id
   }

if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=8000)