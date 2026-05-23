from core import app as Silian_core_app
import uvicorn as Silian_uvicorn

app = Silian_core_app

if __name__ == "__main__":
    Silian_uvicorn.run("core:app", host="0.0.0.0", port=8000, reload=True)
