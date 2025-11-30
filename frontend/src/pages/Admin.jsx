import { useState, useEffect } from "react";
import { useNavigate } from "react-router-dom";
import { uploadPDF, listFiles, deleteFile, renameFile } from "../api";
import 'bootstrap/dist/css/bootstrap.min.css';

export default function Admin() {
  const [file, setFile] = useState(null);
  const [message, setMessage] = useState("");
  const [files, setFiles] = useState([]);
  const [renameFileName, setRenameFileName] = useState("");
  const [selectedFile, setSelectedFile] = useState("");
  const navigate = useNavigate();

  useEffect(() => {
    fetchFiles();
  }, []);

  const fetchFiles = async () => {
    try {
      const res = await listFiles();
      console.log("📂 API trả về:", res.data);
      setFiles(res.data.files || []);
    } catch (err) {
      console.error("❌ Lỗi fetchFiles:", err);
      setFiles([]);
    }
  };

  const handleLogout = () => {
    setFiles([]);
    setMessage("Bạn đã đăng xuất!");
    navigate("/");
  };

  const handleUpload = async () => {
    if (!file) return;
    try {
      const res = await uploadPDF(file);
      setMessage(res.data.message); // ✅ sửa dòng này
      setFile(null);
      await fetchFiles();
    } catch (err) {
      console.error("❌ Upload lỗi:", err);
      setMessage("❌ Upload lỗi");
    }
  };

  const handleDelete = async (filename) => {
    if (!window.confirm(`Xóa file "${filename}"?`)) return;
    try {
      await deleteFile(filename);
      //setMessage(`Đã xóa: ${filename}`);
      await fetchFiles();
    } catch (err) {
      console.error("❌ Lỗi xóa file:", err);
      setMessage("❌ Lỗi xóa file");
    }
  };

  const handleRename = async () => {
    if (!selectedFile || !renameFileName) return;
    try {
      await renameFile(selectedFile, renameFileName);
      //setMessage(`✏️ Đã đổi tên thành: ${renameFileName}`);
      setRenameFileName("");
      setSelectedFile("");
      await fetchFiles();
    } catch (err) {
      console.error("❌ Lỗi đổi tên:", err);
      setMessage("❌ Lỗi đổi tên");
    }
  };

  return (
    <div className="container mt-5" style={{ maxWidth: "800px" }}>
      <div className="card shadow-lg border-0">
        <div className="card-header d-flex justify-content-between align-items-center bg-primary text-white">
          <h4 className="m-0">Quản lý tài liệu PDF</h4>
          <button
            className="btn btn-danger btn-sm"
            onClick={handleLogout}
          >
            Đăng xuất
          </button>
        </div>

        <div className="card-body">
          {/* Upload */}
          <div className="mb-3 d-flex align-items-center">
            <input
              type="file"
              accept="application/pdf"
              onChange={(e) => setFile(e.target.files[0])}
              className="form-control"
            />
            <button
              className="btn btn-success ms-2"
              onClick={handleUpload}
            >
              Upload
            </button>
          </div>

          {/* Bảng hiển thị file */}
          <table className="table table-striped table-hover align-middle">
            <thead className="table-light">
              <tr>
                <th style={{ width: "60%" }}>Tên file</th>
                <th>Hành động</th>
              </tr>
            </thead>
            <tbody>
              {files.length === 0 ? (
                <tr>
                  <td colSpan="2" className="text-center text-muted">
                    Chưa có file nào
                  </td>
                </tr>
              ) : (
                files.map((f) => (
                  <tr key={f}>
                    <td>{f}</td>
                    <td>
                      <button
                        className="btn btn-outline-primary btn-sm me-2"
                        onClick={() => {
                          setSelectedFile(f);
                          setRenameFileName("");
                        }}
                      >
                        ✏️
                      </button>
                      <button
                        className="btn btn-outline-danger btn-sm"
                        onClick={() => handleDelete(f)}
                      >
                        🗑️
                      </button>
                    </td>
                  </tr>
                ))
              )}
            </tbody>
          </table>

          {/* Form đổi tên */}
          {selectedFile && (
            <div className="mt-4 p-3 border rounded bg-light">
              <h5>Đổi tên file: <span className="text-primary">{selectedFile}</span></h5>
              <div className="d-flex align-items-center">
                <input
                  type="text"
                  className="form-control"
                  value={renameFileName}
                  onChange={(e) => setRenameFileName(e.target.value)}
                  placeholder="Tên mới"
                />
                <button
                  className="btn btn-primary ms-2"
                  onClick={handleRename}
                >
                  Lưu
                </button>
                <button
                  className="btn btn-secondary ms-2"
                  onClick={() => setSelectedFile("")}
                >
                  Hủy
                </button>
              </div>
            </div>
          )}

          {/* Thông báo */}
          {message && (
            <div className="alert alert-info mt-4 text-center" role="alert">
              {message}
            </div>
          )}
        </div>
      </div>
    </div>
  );
}
