import os
from fastapi import UploadFile
from datetime import datetime
from models import PDFFile
from database import SessionLocal

UPLOAD_DIR = "./uploads"

def save_pdf(file: UploadFile):
    """Lưu file lên ổ đĩa và ghi record vào DB. Không thực hiện indexing ở đây.

    Trạng thái `indexed` được giữ False; background task sẽ gọi `qa.add_to_index` và cập nhật flag.
    """
    os.makedirs(UPLOAD_DIR, exist_ok=True)
    
    # ✅ Xử lý tên file trùng lặp
    original_filename = file.filename
    base_name, ext = os.path.splitext(original_filename)
    file_path = os.path.join(UPLOAD_DIR, original_filename)
    
    counter = 1
    while os.path.exists(file_path):
        new_filename = f"{base_name} ({counter}){ext}"
        file_path = os.path.join(UPLOAD_DIR, new_filename)
        counter += 1
    
    final_filename = os.path.basename(file_path)

    # Lưu file PDF thật ra ổ đĩa
    with open(file_path, "wb") as f:
        f.write(file.file.read())

    # Lưu vào database với timestamp
    db = SessionLocal()
    now = datetime.utcnow()
    pdf = PDFFile(filename=final_filename, filepath=file_path, uploaded_at=now, indexed=False)
    db.add(pdf)
    db.commit()
    db.refresh(pdf)
    db.close()

    return pdf
