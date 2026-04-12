import request from "../utils/request";

export const adminDrugsApi = {
  list(params) {
    return request.get("/admin/drugs", { params });
  },
  create(data) {
    return request.post("/admin/drugs", data);
  },
  update(id, data) {
    return request.put(`/admin/drugs/${id}`, data);
  },
  delete(id) {
    return request.delete(`/admin/drugs/${id}`);
  },
  importCsv(file) {
    const fd = new FormData();
    fd.append("file", file);
    return request.post("/admin/drugs/import", fd, {
      headers: { "Content-Type": "multipart/form-data" },
    });
  },
};
