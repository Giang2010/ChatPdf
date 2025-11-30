import axios from "axios";

const API = axios.create({ baseURL: "http://localhost:8000" });

// Upload PDF (admin)
export const uploadPDF = (file) => {
  const formData = new FormData();
  formData.append("file", file);

  return API.post("/upload", formData, {
    headers: {
      "Content-Type": "multipart/form-data",
    },
  });
};
// Lấy danh sách file
export const listFiles = () => {
  return API.get("/files");
};

// Xóa file
export const deleteFile = (filename) => {
  return API.delete(`/files/${encodeURIComponent(filename)}`);
};

// Đổi tên file
export const renameFile = (oldName, newName) => {
  return API.put(
    `/files/${encodeURIComponent(oldName)}?new_name=${encodeURIComponent(newName)}`
  );
};

// Hỏi chatbot
export const askQuestion = async (question) => {
  if (!question.trim()) throw new Error("Câu hỏi trống!");
  return API.post("/ask", {}, { params: { question } });
};

