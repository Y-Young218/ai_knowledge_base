from mimetypes import guess_type
from pathlib import Path

from fastapi import FastAPI, BackgroundTasks, UploadFile
from fastapi.responses import FileResponse

from app.api.schema.import_schema import UploadResponse, StatusResponse
from app.shared.runtime.logger import PROJECT_ROOT

app = FastAPI(description="导入模块的接口")

# 接口1
@app.get("/html")
def return_import_html():
    html_file_obj: Path = PROJECT_ROOT / "app" / "resources" / "html" / "import.html"
    return FileResponse(
        # filename=,
        path=str(html_file_obj),
        media_type=guess_type(str(html_file_obj))[0],
    )


# 接口2
@app.post("/upload")
def upload_file(tasks: BackgroundTasks, files: list[UploadFile]):
    return UploadResponse(
        code=200,
        messages="",
        task_ids=[]
    )


# 接口3
@app.get("/status/{task_id}")
def statsu_info(task_id: str):
    return StatusResponse(
        code=200,
        task_id=task_id,
        status="",
        running_list=[],
        done_list=[]
    )
