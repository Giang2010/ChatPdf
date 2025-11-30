
# import os
# from langchain.document_loaders import PyPDFLoader
# from langchain.text_splitter import CharacterTextSplitter
# from langchain.vectorstores import FAISS
# from langchain.embeddings import HuggingFaceEmbeddings
# import google.generativeai as genai
# from pathlib import Path

# INDEX_PATH = "./index"
# embeddings = HuggingFaceEmbeddings() 
# index = None

# # Embedding 
# embeddings = HuggingFaceEmbeddings(model_name="sentence-transformers/all-MiniLM-L6-v2")

# # Cấu hình Gemini API (dùng trực tiếp API key)
# GEMINI_API_KEY = "AIzaSyBldepvmY8ikMdOYZn3ut1VtVXEMutPIWI"
# genai.configure(api_key=GEMINI_API_KEY)

# def build_index(file_path):
#     loader = PyPDFLoader(file_path)
#     documents = loader.load()
#     text_splitter = CharacterTextSplitter(chunk_size=1000, chunk_overlap=200)
#     docs = text_splitter.split_documents(documents)

#     os.makedirs(INDEX_PATH, exist_ok=True)
#     index_file = os.path.join(INDEX_PATH, "index.faiss")

#     if not os.path.exists(index_file):
#         db = FAISS.from_documents(docs, embeddings)
#         db.save_local(INDEX_PATH)
#         print("✅ Created new FAISS index.")
#     else:
#         db = FAISS.load_local(INDEX_PATH, embeddings, allow_dangerous_deserialization=True)
#         db.add_documents(docs)
#         db.save_local(INDEX_PATH)
#         print("✅ Updated existing FAISS index.")
      
# def load_index():
#     """Load FAISS index từ RAM hoặc từ ổ đĩa nếu chưa có."""
#     global index
#     index_file = Path(INDEX_PATH) / "index.faiss"

#     if index is None:
#         if index_file.exists():
#             index = FAISS.load_local(INDEX_PATH, embeddings, allow_dangerous_deserialization=True)
#         else:
#             print("[INDEX] No FAISS index file found, returning None")
#             index = None
#     return index


# def ask_question(question: str):
#     """Đặt câu hỏi, lấy context từ PDF và gửi qua Gemini để trả lời."""
#     db = load_index()
#     if db is None:
#         return {"answer": "Chưa có file PDF nào để hỏi.", "source_file": None}
#     retriever = db.as_retriever(search_kwargs={"k": len(db.index_to_docstore_id)})  
#     #retriever = db.as_retriever(search_kwargs={"k": 5}) 
#     # Lấy các đoạn liên quan
#     results = retriever.get_relevant_documents(question)
#     print(f"[DEBUG] Found {len(results)} documents")
#     for r in results:
#         print(f"[DEBUG] Source: {r.metadata.get('source', 'None')}")

#     if not results:
#         return {"answer": "Không tìm thấy thông tin trong PDF.", "source_file": None}

#     # Ghép context
#     context = "\n".join([doc.page_content for doc in results])
#     source_file = results[0].metadata.get("source", "Không rõ nguồn")

#     # Prompt gửi qua Gemini
#     prompt = f"""
#     Bạn là trợ lý AI trả lời dựa trên nội dung PDF.
#     - Trả lời ngắn gọn, dễ hiểu.
#     - Nếu cần trình bày bảng thì **luôn xuất ra bảng HTML** thêm thuộc tính border="1", cellspacing="0", cellpadding="5" để dễ nhìn.
#     - Nếu không có bảng thì trả lời bằng đoạn văn HTML (<p>).
#     - Không dùng Markdown.

#     Nội dung PDF:
#     {context}

#     Câu hỏi: {question}
#     """

#     try:
#         model = genai.GenerativeModel("models/gemini-flash-latest")
#         response = model.generate_content(prompt)
#         return {
#             "answer": response.text.strip(),
#             "source_file": os.path.basename(source_file)  # chỉ lấy tên file
#         }
#     except Exception as e:
#         return {"answer": f"Lỗi khi gọi Gemini API: {e}", "source_file": None}

# def add_to_index(file_path: str):
#     """Thêm file vào FAISS index"""
#     global index
#     loader = PyPDFLoader(file_path)
#     docs = loader.load()

#     new_index = FAISS.from_documents(docs, embeddings)

#     if index is None:
#         index = new_index
#     else:
#         index.merge_from(new_index)

#     index.save_local(INDEX_PATH)
#     print(f"[INDEX] Added {file_path}")


# def remove_from_index(file_name: str):
#     rebuild_index()


# def rebuild_index():
#     global index
#     import os
#     from os import listdir

#     print("[INDEX] Rebuilding FAISS index from all PDFs...")

#     # Xóa index RAM cũ
#     index = None

#     # Xóa tất cả file trong thư mục FAISS cũ
#     if os.path.exists(INDEX_PATH):
#         for f in listdir(INDEX_PATH):
#             file_path = os.path.join(INDEX_PATH, f)
#             if os.path.isfile(file_path):
#                 os.remove(file_path)
#         print(f"[INDEX] Cleared all files in {INDEX_PATH}")
#     else:
#         os.makedirs(INDEX_PATH)
#         print(f"[INDEX] Created index folder {INDEX_PATH}")

#     #Lấy file PDF còn lại
#     pdf_files = [os.path.join("./uploads", f) for f in listdir("./uploads") if f.endswith(".pdf")]
#     if not pdf_files:
#         print("[INDEX] No PDF files found to rebuild index.")
#         index = None
#         return

#     # Nạp lại toàn bộ tài liệu
#     all_docs = []
#     for f in pdf_files:
#         docs = PyPDFLoader(f).load()
#         all_docs.extend(docs)
#         print(f"[INDEX] Loaded {f}")

#     # Tạo index mới
#     index = FAISS.from_documents(all_docs, embeddings)
#     index.save_local(INDEX_PATH)

#     print(f"[INDEX] Rebuild complete. Indexed {len(all_docs)} documents.")





import os
from pathlib import Path
from PIL import Image
import fitz  # PyMuPDF
import numpy as np
from numpy.linalg import norm
from concurrent.futures import ThreadPoolExecutor

from langchain_community.document_loaders import PyPDFLoader
from langchain_community.vectorstores import FAISS
from langchain.text_splitter import CharacterTextSplitter
from langchain.schema import Document
import faiss

from transformers import AutoProcessor, AutoModel
import torch
import google.generativeai as genai

from langchain.embeddings.base import Embeddings
from pathlib import Path
import re
import pytesseract
from PIL import Image
from transformers import CLIPProcessor, CLIPModel
from langchain_community.vectorstores import FAISS
from langchain_community.docstore import InMemoryDocstore
from pathlib import Path
from database import SessionLocal
from models import PDFFile

#wrapper để dùng hàm encode tùy ý với interface của langchain/Embeddings
class NumpyEmbedding(Embeddings):
    def __init__(self, encode_fn):
        self.encode_fn = encode_fn

    def embed_documents(self, texts):
        return [self.encode_fn(t).tolist() for t in texts]

    def embed_query(self, text):
        return self.encode_fn(text).tolist()


# ===========================
# 🔹 CẤU HÌNH
# ===========================
INDEX_PATH = "./index"
os.makedirs(INDEX_PATH, exist_ok=True)
#index = None
index_text = None
index_image = None

# Text embedding: sentence-transformers (nhanh, nhẹ ~80MB)
from sentence_transformers import SentenceTransformer
text_model = SentenceTransformer('sentence-transformers/all-MiniLM-L6-v2')

device = "cuda" if torch.cuda.is_available() else "cpu"
text_model.to(device)

# Khởi tạo sẵn ở ngoài
clip_model = CLIPModel.from_pretrained("openai/clip-vit-base-patch32").to(device)
clip_processor = CLIPProcessor.from_pretrained("openai/clip-vit-base-patch32")

# ===========================
# 🔹 GEMINI API
# ===========================
GEMINI_API_KEY = "AIzaSyBldepvmY8ikMdOYZn3ut1VtVXEMutPIWI"
genai.configure(api_key=GEMINI_API_KEY)

def sanitize_filename(filename: str) -> str:
    # Loại bỏ các ký tự không hợp lệ trên Windows
    return re.sub(r'[<>:"/\\|?*]', '_', filename)

# ===========================
# 🔹 ENCODE TEXT
# ===========================
def encode_text(texts):
    """
    Encode text(s) -> vector.
    texts: str hoặc list[str]
    """
    if isinstance(texts, str):
        texts = [texts]
    # SentenceTransformer tự động xử lý batch
    emb = text_model.encode(texts, convert_to_numpy=True, show_progress_bar=False)
    return emb if len(texts) > 1 else emb[0]

def encode_image(image_paths):
    """
    Encode list ảnh -> vector float32.
    Nếu mô hình chính (Vintern) không hỗ trợ ảnh,
    ta fallback sang CLIP (qua image_to_vector).
    """
    print("\n========== 🧩 DEBUG encode_image() ==========")
    
    if isinstance(image_paths, (str, Path)):
        image_paths = [image_paths]

    # Lọc bỏ None hoặc chuỗi rỗng
    image_paths = [p for p in image_paths if p and str(p).strip() != ""]
    print(f"[DEBUG] Tổng số ảnh đầu vào: {len(image_paths)}")

    if not image_paths:
        print("⚠️ Không có ảnh hợp lệ, trả về mảng rỗng.")
        return np.empty((0, 512), dtype=np.float32)  # CLIP embedding size = 512

    embeddings = []
    for i, path in enumerate(image_paths):
        try:
            if isinstance(path, (str, Path)):
                img = Image.open(path).convert("RGB")
            else:
                img = path

            # dùng hàm image_to_vector đã có
            vec = image_to_vector(img)
            embeddings.append(vec)

            print(f"✅ [{i+1}/{len(image_paths)}] Encode thành công ảnh: {path}")
        except Exception as e:
            print(f"⚠️ Lỗi encode ảnh {path}: {e}")

    if embeddings:
        final_emb = np.vstack(embeddings)
        print(f"✅ Embeddings shape cuối cùng: {final_emb.shape}")
        print("========== ✅ Hoàn tất encode_image() ==========")
        return final_emb
    else:
        print("⚠️ Không có embeddings nào được tạo, trả về mảng rỗng")
        print("========== ⚠️ Kết thúc encode_image() ==========")
        return np.empty((0, 512), dtype=np.float32)

def image_to_vector(image_path):
    """Chuyển ảnh sang vector embedding (1024 chiều) bằng CLIP."""
    image = Image.open(image_path).convert("RGB")
    inputs = clip_processor(images=image, return_tensors="pt")
    with torch.no_grad():
        image_features = clip_model.get_image_features(**inputs)
    vec = image_features[0].cpu().numpy()
    vec = vec / (np.linalg.norm(vec) + 1e-10)
    return vec

def text_to_vector_clip(text):
    """Chuyển text sang vector embedding cùng hệ với ảnh (CLIP)."""
    inputs = clip_processor(text=[text], return_tensors="pt", padding=True)
    with torch.no_grad():
        text_features = clip_model.get_text_features(**inputs)
    vec = text_features[0].cpu().numpy()
    vec = vec / (np.linalg.norm(vec) + 1e-10)
    return vec

# ===========================
# 🔹 TRÍCH XUẤT ẢNH TỪ PDF
# ===========================
def extract_images_from_pdf(pdf_path):
    """Trích xuất ảnh từ PDF với debug"""

    img_dir = Path("./temp_images")
    img_dir.mkdir(exist_ok=True)
    image_paths = []

    with fitz.open(pdf_path) as doc:
        print(f"📄 Mở PDF: {pdf_path}, số trang: {len(doc)}")

        base_name = sanitize_filename(Path(pdf_path).name)

        for i, page in enumerate(doc):
            for img_index, img in enumerate(page.get_images(full=True)):
                xref = img[0]
                base_img = doc.extract_image(xref)
                img_bytes = base_img["image"]
                img_path = img_dir / f"{base_name}_p{i}_{img_index}.png"
                with open(img_path, "wb") as f:
                    f.write(img_bytes)
                image_paths.append(str(img_path))  # trả về string
                print(f"✅ Lưu ảnh: {img_path}")

    print(f"🔹 Tổng số ảnh trích xuất: {len(image_paths)}")
    return image_paths

def get_top_images(query: str, top_k: int = 3):
    """
    Lấy top_k ảnh liên quan đến query text từ image index FAISS.
    - query: str, câu hỏi hoặc mô tả
    - top_k: số ảnh muốn lấy
    """
    global index_image
    _, index_image_local = load_index()
    if index_image_local is None:
        print("⚠️ Chưa có image index.")
        return []

    # 1️⃣ Encode query text thành vector giống với image embedding
    q_vec = safe_encode_image(query)  # Nếu query là text, fallback về zeros vector
    q_vec = np.array(q_vec, dtype=np.float32).reshape(1, -1)  # shape (1, dim)

    # 2️⃣ Dùng FAISS trực tiếp
    try:
        # index_image_local.index là FAISS Index chuẩn
        D, I = index_image_local.index.search(q_vec, top_k)  # D: distance, I: index
    except Exception as e:
        print(f"⚠️ Lỗi khi search FAISS: {e}")
        return []

    top_images = []
    for dist, idx in zip(D[0], I[0]):
        if idx < 0 or idx >= len(index_image_local.docstore._dict):
            continue
        doc_id = list(index_image_local.docstore._dict.keys())[idx]
        doc = index_image_local.docstore._dict[doc_id]
        img_path = doc.metadata.get("source", None)
        if img_path and Path(img_path).exists():
            top_images.append({"source": img_path, "score": float(dist)})

    return top_images


# ===========================
# 🔹 BUILD INDEX
# ===========================
def build_index(file_path):
    global index_text, index_image
    index_text = None
    index_image = None
    add_to_index(file_path)

def safe_encode_image(p):
    if p and Path(p).exists():
        vecs = encode_image([p])
        if len(vecs) > 0:
            return vecs[0]
    # fallback nếu path rỗng hoặc file không tồn tại
    return np.zeros(1024, dtype=np.float32)

def load_index():
    global index_text, index_image

    # ==========================
    # 🔹 TEXT INDEX
    # ==========================
    text_index_path = Path(INDEX_PATH) / "text_index"
    text_faiss_file = text_index_path / "index.faiss"
    
    if index_text is None and text_index_path.exists() and text_faiss_file.exists():
        try:
            print(f"🧠 Load text index từ: {text_index_path}")
            text_embedding = NumpyEmbedding(encode_text)
            index_text = FAISS.load_local(
                text_index_path,
                embeddings=text_embedding,
                allow_dangerous_deserialization=True
            )
            print(f"✅ Load thành công text index, tổng số vector: {index_text.index.ntotal}")
        except Exception as e:
            print(f"⚠️ Lỗi khi load text index: {e}")
            print(f"🔄 Sẽ tạo index mới khi upload file")
            index_text = None
    elif index_text is None and text_index_path.exists() and not text_faiss_file.exists():
        print(f"⚠️ Thiếu file index.faiss trong {text_index_path}, sẽ tạo lại khi upload")
        index_text = None

    # ==========================
    # 🖼 IMAGE INDEX
    # ==========================
    image_index_path = Path(INDEX_PATH) / "image_index"
    image_faiss_file = image_index_path / "index.faiss"
    
    if index_image is None and image_index_path.exists() and image_faiss_file.exists():
        try:
            print(f"🧠 Load image index từ: {image_index_path}")
            index_image = FAISS.load_local(
                image_index_path,
                embeddings=None,
                allow_dangerous_deserialization=True
            )
            print(f"✅ Load thành công image index, tổng số vector: {index_image.index.ntotal}")
        except Exception as e:
            print(f"⚠️ Lỗi khi load image index: {e}")
            print(f"🔄 Sẽ tạo index mới khi upload file")
            index_image = None
    elif index_image is None and image_index_path.exists() and not image_faiss_file.exists():
        print(f"⚠️ Thiếu file index.faiss trong {image_index_path}, sẽ tạo lại khi upload")
        index_image = None

    return index_text, index_image


# ===========================
# 🔹 ASK QUESTION
# ===========================
def ask_question(query):
    # Đường dẫn đến ảnh của bạn
    # image_path = r"D:\UTC\nam5\ChuyenDeCongNgheThongTin\code\pdf-qa-chatbot\backend\temp_images\testChuyenDe.pdf_p1_0.png"
    # vec = image_to_vector(image_path)
    # print("Vector length:", len(vec))
    # print("Vector sample:", vec[:10])
    """
    Trả về:
        - answer: text trả lời từ văn bản
        - text_sources: list các nguồn văn bản dùng để trả lời
        - images: list dict: {"source": path, "score": float} từ image index
    """
    text_idx, image_idx = load_index()
    if text_idx is None and image_idx is None:
        return {"answer": "⚠️ Chưa có dữ liệu để tìm kiếm.", "text_sources": [], "images": []}

    top_text = None
    text_sources = []
    top_images = []

    # ==========================
    # 1️⃣ Xử lý text query
    # ==========================
    if text_idx is not None:
        try:
            total_docs = len(text_idx.docstore._dict)
            q_vec_text = encode_text(query)
            retriever_text = text_idx.as_retriever(search_kwargs={"k": total_docs})
            results_text = retriever_text.vectorstore.similarity_search_by_vector(q_vec_text, k=total_docs)

            if results_text:
                # Chỉ lấy nguồn của text đầu tiên (có độ liên quan cao nhất)
                first_result = results_text[0]
                if hasattr(first_result, "metadata"):
                    src = first_result.metadata.get("source", "Không rõ")
                    text_sources = [src]
                else:
                    text_sources = []
                # Build richer context that includes uploaded_at for each chunk
                parts = []
                for r in results_text:
                    if not hasattr(r, "page_content"):
                        continue
                    src = r.metadata.get("source", "Không rõ")
                    uploaded = r.metadata.get("uploaded_at", "Không rõ")
                    page_no = r.metadata.get("page", "?")
                    header = f"[Source: {src} | uploaded_at: {uploaded} | page: {page_no}]"
                    parts.append(header + "\n" + r.page_content)
                context = "\n\n---\n\n".join(parts)

                prompt = f"""
     Bạn là trợ lý AI trả lời dựa trên nội dung PDF.
     - Trả lời ngắn gọn, dễ hiểu.
     - Nếu cần trình bày bảng thì **luôn xuất ra bảng HTML** thêm thuộc tính border="1", cellspacing="0", cellpadding="5" để dễ nhìn.
     - Nếu không có bảng thì trả lời bằng đoạn văn HTML (<p>).
     - Không dùng Markdown.
     - Nếu có hai nguồn có nội dung gần giống nhau (hơn 90% giống nhau), hãy chọn/trả lời dựa trên nguồn có `uploaded_at` mới hơn.

     Nội dung PDF (mỗi đoạn có header [uploaded_at]):
     {context}

     Câu hỏi: {query}
     """
                try:
                    model_gen = genai.GenerativeModel("models/gemini-flash-latest")
                    top_text = model_gen.generate_content(prompt).text.strip()
                except Exception as e:
                    top_text = f"Lỗi khi gọi Gemini: {e}"
            else:
                top_text = "❌ Không tìm thấy kết quả."
        except Exception as e:
            top_text = f"❌ Lỗi tìm kiếm text: {e}"

    # ==========================
    # 2️⃣ Xử lý image query (kết hợp CLIP và OCR text)
    # ==========================
    if image_idx is not None:
        try:
            total_imgs = len(image_idx.docstore._dict)
            print("[DEBUG] Tổng số ảnh:", total_imgs)

            # Encode query bằng CLIP text encoder
            q_vec_img = text_to_vector_clip(query).astype(np.float32).reshape(1, -1)
            print("[DEBUG] Kích thước vector query:", q_vec_img.shape)
            print("[DEBUG] FAISS dim:", image_idx.index.d)

            # Tìm top ảnh theo embedding ảnh (CLIP)
            D, I = image_idx.index.search(q_vec_img, total_imgs)

            # Nếu metadata có ocr_vec, so sánh thêm với embedding text OCR
            top_images = []
            seen = set()
            for dist, idx in zip(D[0], I[0]):
                if idx < 0 or idx >= len(image_idx.docstore._dict):
                    continue
                doc_id = list(image_idx.docstore._dict.keys())[idx]
                doc = image_idx.docstore._dict[doc_id]
                img_path = doc.metadata.get("source", None)
                ocr_vec = doc.metadata.get("ocr_vec", None)
                ocr_text = doc.metadata.get("ocr_text", "")
                # Tính score ảnh từ embedding ảnh
                score_img = float(1 / (1 + dist))
                score = score_img
                # Nếu có OCR similarity, lấy max giữa score ảnh và similarity OCR
                if ocr_vec is not None and isinstance(ocr_vec, (list, tuple)) and len(ocr_vec) > 0 and ocr_text and ocr_text.strip() != "":
                    try:
                        from numpy import dot
                        from numpy.linalg import norm
                        ocr_vec_np = np.array(ocr_vec, dtype=np.float32)
                        q_vec_text = text_to_vector_clip(query)
                        sim = float(dot(ocr_vec_np, q_vec_text) / (norm(ocr_vec_np) * norm(q_vec_text) + 1e-8))
                        # Nếu similarity OCR > score ảnh thì lấy similarity OCR làm score
                        if sim > score_img:
                            score = sim
                        else:
                            score = score_img
                    except Exception as e:
                        print(f"⚠️ Lỗi tính similarity OCR: {e}")
                if img_path and Path(img_path).exists() and img_path not in seen:
                    top_images.append({"source": img_path, "score": score, "ocr_text": ocr_text[:100]})
                    seen.add(img_path)
        except Exception as e:
            print("⚠️ Lỗi tìm kiếm image:", repr(e))
        # Sắp xếp ảnh theo score giảm dần trước khi trả về
        try:
            if top_images:
                top_images.sort(key=lambda x: x.get("score", 0), reverse=True)
        except Exception as e:
            print(f"⚠️ Lỗi khi sắp xếp ảnh theo score: {e}")

    return {
        "answer": top_text,
        "text_sources": text_sources,
        "images": top_images
    }

def add_to_index(file_path: str, uploaded_at=None):
    import time
    start_time = time.time()
    global index_text, index_image, INDEX_PATH
    print(f"🚀 [START] add_to_index: {file_path}, uploaded_at={uploaded_at}")
    index_text, index_image = load_index()
    print(f"⏱️ Load index: {time.time() - start_time:.2f}s")

    # --- Text ---
    text_start = time.time()
    text_chunks = []
    chunk_size = 1000
    chunk_overlap = 200

    # ✅ Thu thập tất cả chunks trước
    with fitz.open(file_path) as doc:
        for page_num, page in enumerate(doc):
            text = page.get_text()
            start = 0
            while start < len(text):
                end = min(start + chunk_size, len(text))
                chunk = text[start:end]
                text_chunks.append(Document(page_content=chunk, metadata={
                    "source": file_path,
                    "page": page_num,
                    "uploaded_at": uploaded_at
                }))
                start += chunk_size - chunk_overlap

    # ✅ Encode tất cả một lần (nhanh hơn nhiều lần nhỏ)
    if text_chunks:
        encode_start = time.time()
        text_embedding = NumpyEmbedding(encode_text)
        if index_text is None:
            index_text = FAISS.from_documents(text_chunks, embedding=text_embedding)
        else:
            index_text.add_documents(text_chunks, embedding=text_embedding)
        print(f"⏱️ Text indexing: {time.time() - text_start:.2f}s ({len(text_chunks)} chunks, encode: {time.time() - encode_start:.2f}s)")

    # --- Image ---
    img_start = time.time()
    image_paths = extract_images_from_pdf(file_path)
    valid_image_paths = [p for p in image_paths if p and Path(p).exists()]

    print(f"[DEBUG] Tổng số ảnh trích xuất: {len(image_paths)}")
    print(f"[DEBUG] Ảnh hợp lệ tồn tại: {len(valid_image_paths)}")

    if valid_image_paths:
        all_vecs = []
        ocr_texts = []
        ocr_vecs = []
        for i, p in enumerate(valid_image_paths):
            try:
                # ✅ Encode ảnh trước (nhanh)
                v = image_to_vector(p)
                all_vecs.append(v)
                
                # ✅ Bỏ qua OCR cho ảnh nhỏ/icon (tối ưu tốc độ)
                ocr_text = ""
                try:
                    img = Image.open(p)
                    # Chỉ OCR ảnh lớn hơn 100x100px
                    if img.width > 100 and img.height > 100:
                        ocr_text = pytesseract.image_to_string(img, lang="eng+vie")
                except Exception as e:
                    pass  # Silent fail OCR
                    
                ocr_texts.append(ocr_text)
                # embedding text OCR (nếu có)
                if ocr_text and len(ocr_text.strip()) > 10:
                    ocr_vec = text_to_vector_clip(ocr_text.strip())
                else:
                    ocr_vec = None
                ocr_vecs.append(ocr_vec)
            except Exception as e:
                print(f"    ⚠️ Lỗi encode ảnh {p}: {repr(e)}")
        print(f"⏱️ Image processing: {time.time() - img_start:.2f}s ({len(valid_image_paths)} images)")

        all_vecs = np.array(all_vecs, dtype=np.float32)
        print(f"[DEBUG] Kích thước ma trận vector ảnh: {all_vecs.shape}")

        if all_vecs.shape[0] > 0:
            metadatas = []
            for i, p in enumerate(valid_image_paths):
                meta = {
                    "type": "image", 
                    "source": p,  # đường dẫn ảnh tạm
                    "pdf_source": file_path,  # ✅ Lưu đường dẫn PDF gốc để xóa sau này
                    "uploaded_at": uploaded_at, 
                    "ocr_text": ocr_texts[i]
                }
                if ocr_vecs[i] is not None:
                    meta["ocr_vec"] = ocr_vecs[i].tolist()
                metadatas.append(meta)

            if index_image is None:
                # 🧠 Tạo FAISS index mới với kích thước vector phù hợp
                faiss_index = faiss.IndexFlatL2(all_vecs.shape[1])
                faiss_index.add(all_vecs)

                index_image = FAISS(
                    embedding_function=None,  # không cần embedding vì vector đã có sẵn
                    index=faiss_index,
                    docstore=InMemoryDocstore({
                        str(i): Document(page_content="", metadata=metadatas[i])
                        for i in range(len(valid_image_paths))
                    }),
                    index_to_docstore_id={i: str(i) for i in range(len(valid_image_paths))}
                )
            else:
                # 🧩 Nếu index đã có, thêm vector mới vào
                start_id = len(index_image.index_to_docstore_id)
                for i, (vec, meta) in enumerate(zip(all_vecs, metadatas)):
                    idx = start_id + i
                    index_image.index.add(np.expand_dims(vec, axis=0))
                    index_image.docstore._dict[str(idx)] = Document(page_content="", metadata=meta)
                    index_image.index_to_docstore_id[idx] = str(idx)



            if hasattr(index_image, "index"):
                print(f"[DEBUG] FAISS image dim sau khi tạo: {index_image.index.d}")
                print(f"[DEBUG] Số vector trong image index: {index_image.index.ntotal}")
    else:
        print("⚠️ Không có ảnh hợp lệ để thêm vào index.")
        # --- Lưu index sau khi cập nhật ---
    

    # đảm bảo thư mục index tồn tại
    INDEX_PATH = Path(INDEX_PATH)
    INDEX_PATH.mkdir(parents=True, exist_ok=True)

    save_start = time.time()
    if index_text:
        index_text.save_local(INDEX_PATH / "text_index")
        print(f"💾 Đã lưu text index vào: {INDEX_PATH / 'text_index'}")

    if index_image:
        index_image.save_local(INDEX_PATH / "image_index")
        print(f"💾 Đã lưu image index vào: {INDEX_PATH / 'image_index'}")
    print(f"⏱️ Save to disk: {time.time() - save_start:.2f}s")
    print(f"✅ [DONE] Total time: {time.time() - start_time:.2f}s")

    # Cập nhật cờ 'indexed' trong DB nếu có
    try:
        db = SessionLocal()
        pdf = db.query(PDFFile).filter(PDFFile.filepath == file_path).first()
        if pdf:
            pdf.indexed = True
            db.commit()
        db.close()
    except Exception as e:
        print(f"⚠️ Không thể cập nhật trạng thái indexed trong DB: {e}")



def remove_from_index(file_name: str):
    """
    Xóa các entry trong text index và image index liên quan đến file PDF.
    Rebuild lại index để tránh lỗi ID mismatch.
    """
    global index_text, index_image

    base_name = sanitize_filename(Path(file_name).name)
    print(f"🔹 Xóa index cho file: {base_name}")

    # ----- Text index -----
    if index_text:
        # Lọc docs còn lại (không thuộc file bị xóa)
        remaining_docs = [
            doc for doc_id, doc in index_text.docstore._dict.items()
            if not doc.metadata.get("source", "").endswith(base_name)
        ]
        
        print(f"✅ Còn {len(remaining_docs)} text chunks sau khi xóa file '{base_name}'")

        # Rebuild text index
        if remaining_docs:
            text_embedding = NumpyEmbedding(encode_text)
            index_text = FAISS.from_documents(remaining_docs, embedding=text_embedding)
            index_text.save_local(Path(INDEX_PATH) / "text_index")
            print(f"💾 Đã rebuild text index với {len(remaining_docs)} documents")
        else:
            # Xóa hoàn toàn index
            text_index_path = Path(INDEX_PATH) / "text_index"
            if text_index_path.exists():
                import shutil
                shutil.rmtree(text_index_path)
            index_text = None
            print("⚠️ Text index trống, đã xóa file index trên ổ đĩa.")

    # ----- Image index -----
    if index_image:
        # Lọc ảnh còn lại (so sánh với pdf_source thay vì source)
        remaining_imgs = [
            doc for doc_id, doc in index_image.docstore._dict.items()
            if not (doc.metadata.get("pdf_source", "").endswith(base_name) or 
                    doc.metadata.get("source", "").endswith(base_name))  # fallback cho ảnh cũ
        ]
        
        print(f"✅ Còn {len(remaining_imgs)} ảnh sau khi xóa file '{base_name}'")

        # Rebuild image index
        if remaining_imgs:
            # Lấy vectors và metadata từ docs còn lại
            all_vecs = []
            for doc in remaining_imgs:
                img_path = doc.metadata.get("source")
                if img_path and Path(img_path).exists():
                    try:
                        vec = image_to_vector(img_path)
                        all_vecs.append(vec)
                    except Exception as e:
                        print(f"⚠️ Lỗi khi encode lại ảnh {img_path}: {e}")
            
            if all_vecs:
                all_vecs = np.array(all_vecs, dtype=np.float32)
                faiss_index = faiss.IndexFlatL2(all_vecs.shape[1])
                faiss_index.add(all_vecs)

                index_image = FAISS(
                    embedding_function=None,
                    index=faiss_index,
                    docstore=InMemoryDocstore({
                        str(i): remaining_imgs[i]
                        for i in range(len(remaining_imgs))
                    }),
                    index_to_docstore_id={i: str(i) for i in range(len(remaining_imgs))}
                )
                index_image.save_local(Path(INDEX_PATH) / "image_index")
                print(f"💾 Đã rebuild image index với {len(all_vecs)} ảnh")
            else:
                # Không còn ảnh hợp lệ
                image_index_path = Path(INDEX_PATH) / "image_index"
                if image_index_path.exists():
                    import shutil
                    shutil.rmtree(image_index_path)
                index_image = None
                print("⚠️ Image index trống, đã xóa file index trên ổ đĩa.")
        else:
            # Xóa hoàn toàn index
            image_index_path = Path(INDEX_PATH) / "image_index"
            if image_index_path.exists():
                import shutil
                shutil.rmtree(image_index_path)
            index_image = None
            print("⚠️ Image index trống, đã xóa file index trên ổ đĩa.")

