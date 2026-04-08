import request from "../utils/request";

export const tongueApi = {
  analyze(file) {
    const formData = new FormData();
    formData.append("file", file);
    return request.post("/tongue/analyze", formData, {
      headers: { "Content-Type": "multipart/form-data" },
    });
  },
};
