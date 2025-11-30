from fastapi import FastAPI, Depends, UploadFile, BackgroundTasks
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi import HTTPException, Query
from urllib.parse import unquote
import os
import time
import crud
import qa
import models
from database import engine, Base
import unicodedata

Base.metadata.create_all(bind=engine)

app = FastAPI()

# Cho phép React frontend gọi API
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # hoặc ["http://localhost:3000"]
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

from fastapi.staticfiles import StaticFiles

# Mount thư mục tĩnh
app.mount("/uploads", StaticFiles(directory="uploads"), name="uploads")
app.mount("/temp_images", StaticFiles(directory="temp_images"), name="temp_images")

UPLOAD_DIR = "./uploads"
TEMP_IMG_DIR = "./temp_images"

os.makedirs(UPLOAD_DIR, exist_ok=True)
os.makedirs(TEMP_IMG_DIR, exist_ok=True)

@app.post("/upload")
def upload_pdf(file: UploadFile, background_tasks: BackgroundTasks):
    """Upload file PDF. Indexing được chạy bất đồng bộ trong BackgroundTasks."""
    pdf = crud.save_pdf(file)          # pdf là object PDFFile (chứa uploaded_at)
    # schedule background indexing (pass uploaded_at as ISO string)
    uploaded_at = None
    try:
        uploaded_at = pdf.uploaded_at.isoformat()
    except Exception:
        uploaded_at = None
    background_tasks.add_task(qa.add_to_index, pdf.filepath, uploaded_at)
    return {"message": f"File '{file.filename}' uploaded. Indexing started in background"}

@app.post("/ask")
def ask(question: str):
    answer = qa.ask_question(question)
    return {"answer": answer}

@app.get("/files")
def list_files():
    """Liệt kê tất cả file đã upload"""
    files = os.listdir(UPLOAD_DIR)
    return {"files": files}

@app.delete("/files/{filename}")
def delete_file(filename: str):
    """Xóa file và xóa embedding tương ứng"""
    file_path = os.path.join(UPLOAD_DIR, filename)
    if not os.path.exists(file_path):
        raise HTTPException(status_code=404, detail="File not found")

    # Xóa khỏi FAISS index trước để tránh giữ reference đến file
    try:
        qa.remove_from_index(file_path)
    except Exception as e:
        print(f"[WARNING] Cannot remove from index: {e}")

    # Thử xóa file với cơ chế retry (tránh lỗi PermissionError trên Windows)
    last_error = None
    for attempt in range(5):
        try:
            os.remove(file_path)
            last_error = None
            break
        except PermissionError as e:
            last_error = e
            time.sleep(0.5)

    if last_error:
        raise HTTPException(
            status_code=423,
            detail="File đang được xử lý. Vui lòng thử lại sau giây lát."
        )

    return {"message": f"File '{filename}' deleted successfully and removed from index"}


@app.put("/files/{old_name}")
def rename_file(old_name: str, new_name: str = Query(...)):
    """Đổi tên file"""
    try:
        old_name = unquote(old_name)
        new_name = unquote(new_name)

        old_path = os.path.join(UPLOAD_DIR, unicodedata.normalize("NFC", old_name))
        new_path = os.path.join(UPLOAD_DIR, unicodedata.normalize("NFC", new_name))

        if not os.path.exists(old_path):
            raise HTTPException(status_code=404, detail=f"File not found: {old_name}")

        if os.path.exists(new_path):
            raise HTTPException(status_code=400, detail="New file already exists")

        os.rename(old_path, new_path)

        # 👉 Cập nhật lại index (xóa embedding cũ, thêm embedding mới)
        qa.remove_from_index(old_path)
        qa.add_to_index(new_path)

        return {"message": f"Renamed '{old_name}' to '{new_name}' and updated index"}

    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Rename error: {str(e)}")

# @app.get("/files/{filename}")
# def view_file(filename: str):
#     """Xem trực tiếp file PDF trên trình duyệt."""
#     file_path = os.path.join(UPLOAD_DIR, filename)
#     if not os.path.exists(file_path):
#         raise HTTPException(status_code=404, detail="File không tồn tại")
#     return FileResponse(file_path, media_type="application/pdf")


# @app.get("/download/{filename}")
# def download_file(filename: str):
#     """Tải file PDF xuống."""
#     file_path = os.path.join(UPLOAD_DIR, filename)
#     if not os.path.exists(file_path):
#         raise HTTPException(status_code=404, detail="File không tồn tại")
#     return FileResponse(
#         file_path,
#         media_type="application/octet-stream",
#         filename=filename,
#     ) 
@app.get("/view/{path:path}")
def view_file(path: str):
    """
    Xem trực tiếp PDF hoặc ảnh từ uploads/ hoặc temp_images/.
    """
    if path.startswith("uploads/"):
        file_path = path
    elif path.startswith("temp_images/"):
        file_path = path
    else:
        file_path = os.path.join(UPLOAD_DIR, path)

    if not os.path.exists(file_path):
        raise HTTPException(status_code=404, detail="File không tồn tại")

    # Tự động xác định loại file
    ext = os.path.splitext(file_path)[1].lower()
    if ext == ".pdf":
        media_type = "application/pdf"
    elif ext in [".png", ".jpg", ".jpeg"]:
        media_type = f"image/{ext[1:]}"
    else:
        media_type = "application/octet-stream"

    # ✅ Thêm header inline để hiển thị trong trình duyệt
    filename = os.path.basename(file_path)
    return FileResponse(
        file_path,
        media_type=media_type,
        headers={"Content-Disposition": f'inline; filename="{filename}"'}
    )


@app.get("/download/{path:path}")
def download_file(path: str):
    """
    Tải file PDF hoặc ảnh xuống.
    """
    if path.startswith("uploads/"):
        file_path = path
    elif path.startswith("temp_images/"):
        file_path = path
    else:
        file_path = os.path.join(UPLOAD_DIR, path)

    if not os.path.exists(file_path):
        raise HTTPException(status_code=404, detail="File không tồn tại")

    filename = os.path.basename(file_path)
    # ✅ Sử dụng attachment để force download với tên file đúng
    return FileResponse(
        file_path,
        media_type="application/octet-stream",
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
        filename=filename
    )