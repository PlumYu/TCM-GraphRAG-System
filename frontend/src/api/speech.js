import request from "../utils/request";

export const speechApi = {
  recognize(blob) {
    const formData = new FormData();
    formData.append("file", blob, "recording.webm");
    return request.post("/speech/recognize", formData, {
      headers: { "Content-Type": "multipart/form-data" },
    });
  },
};
