import { useState } from "react";
import { useNavigate } from "react-router-dom";
import { askQuestion } from "../api";
import "bootstrap/dist/css/bootstrap.min.css";

export default function Chat() {
  const [question, setQuestion] = useState("");
  const [answer, setAnswer] = useState(null);
  const [loading, setLoading] = useState(false);
  const navigate = useNavigate();

  const handleAsk = async () => {
    if (!question.trim()) return;
    setLoading(true);
    setAnswer(null);

    try {
      const res = await askQuestion(question);
      const { answer: text, text_sources, images } = res.data.answer;

      // ✅ Chuẩn hóa đường dẫn (xử lý ./ và \\)
      const normalizePath = (path) => {
        if (!path) return "";
        return path
          .replace(/\\/g, "/") // đổi \\ -> /
          .replace(/^\.\//, ""); // bỏ ./ ở đầu
      };

      const normalizedSources = (text_sources || []).map(normalizePath);
      const normalizedImages = (images || []).map((img) => ({
        ...img,
        source: normalizePath(img.source),
      }));

      setAnswer({
        text,
        text_sources: normalizedSources,
        images: normalizedImages,
      });
    } catch (err) {
      console.error("❌ Lỗi khi hỏi chatbot:", err);
      setAnswer({
        text: "❌ Đã xảy ra lỗi khi gửi câu hỏi.",
        text_sources: [],
        images: [],
      });
    } finally {
      setLoading(false);
    }
  };

  const handleLogout = () => {
    localStorage.removeItem("username");
    navigate("/");
  };

  // ✅ Hàm tạo URL xem / tải file từ backend
  const getViewUrl = (filePath) =>
    `http://localhost:8000/view/${encodeURIComponent(filePath)}`;
  const getDownloadUrl = (filePath) =>
    `http://localhost:8000/download/${encodeURIComponent(filePath)}`;

  return (
    <div className="container py-4">
      {/* Header */}
      <div className="d-flex justify-content-between align-items-center mb-4">
        <h2 className="m-0 text-primary fw-bold">Chatbot PDF</h2>
        <button className="btn btn-danger" onClick={handleLogout}>
          Đăng xuất
        </button>
      </div>

      {/* Nhập câu hỏi */}
      <div className="input-group mb-3 shadow-sm">
        <input
          type="text"
          className="form-control"
          placeholder="Nhập câu hỏi của bạn..."
          value={question}
          onChange={(e) => setQuestion(e.target.value)}
          onKeyDown={(e) => e.key === "Enter" && handleAsk()}
          disabled={loading}
        />
        <button
          className="btn btn-primary"
          onClick={handleAsk}
          disabled={loading}
        >
          {loading ? (
            <>
              <span className="spinner-border spinner-border-sm me-2" />
              Đang xử lý...
            </>
          ) : (
            "💬 Hỏi"
          )}
        </button>
      </div>

      {/* Kết quả trả lời */}
      <div className="card shadow-sm">
        <div className="card-header bg-light fw-bold">Trả lời</div>
        <div
          className="card-body"
          style={{
            maxHeight: "500px",
            overflowY: "auto",
            backgroundColor: "#fafafa",
          }}
        >
          {answer ? (
            <>
              {/* Text answer */}
              <div
                className="mb-3"
                dangerouslySetInnerHTML={{ __html: answer.text }}
              />

              {/* Nguồn văn bản */}
              {answer.text_sources?.length > 0 && (
                <div className="mb-3">
                  <strong>Nguồn văn bản:</strong>
                  <ul>
                    {answer.text_sources.map((file, idx) => {
                      const fileName = file.split("/").pop();
                      return (
                        <li key={idx}>
                          <a
                            href={getViewUrl(file)}
                            target="_blank"
                            rel="noopener noreferrer"
                            className="text-decoration-none"
                          >
                            📄 {fileName}
                          </a>
                          <a
                            href={getDownloadUrl(file)}
                            download={fileName}
                            className="ms-2 text-secondary"
                            title="Tải xuống"
                          >
                            ⬇️
                          </a>
                        </li>
                      );
                    })}
                  </ul>
                </div>
              )}

              {/* Ảnh liên quan */}
              {answer.images?.length > 0 && (
                <div className="mb-3">
                  <strong>Ảnh liên quan:</strong>
                  <div
                    className="d-flex overflow-auto py-2"
                    style={{ gap: "10px" }}
                  >
                    {answer.images.map((img, idx) => (
                      <div
                        key={idx}
                        className="card shadow-sm"
                        style={{ minWidth: "160px" }}
                      >
                        <img
                          src={getViewUrl(img.source)}
                          alt={`img-${idx}`}
                          className="card-img-top"
                          style={{
                            height: "100px",
                            objectFit: "cover",
                            cursor: "pointer",
                          }}
                          onClick={() =>
                            window.open(getViewUrl(img.source), "_blank")
                          }
                        />
                        <div className="card-body p-2 text-center">
                          <small>Score: {img.score.toFixed(2)}</small>
                          <div>
                            <a
                              href={getDownloadUrl(img.source)}
                              className="btn btn-sm btn-outline-primary mt-1"
                            >
                              📥 Tải ảnh
                            </a>
                          </div>
                        </div>
                      </div>
                    ))}
                  </div>
                </div>
              )}
            </>
          ) : (
            <p className="text-muted fst-italic">
              Nhập câu hỏi ở trên và nhấn “Hỏi” để nhận câu trả lời từ PDF.
            </p>
          )}
        </div>
      </div>

      {/* Footer */}
      <footer
        className="text-center text-muted mt-4"
        style={{ fontSize: "0.9em" }}
      >
        © 2025 Chatbot PDF
      </footer>
    </div>
  );
}
